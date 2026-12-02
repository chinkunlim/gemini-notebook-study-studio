"""Filesystem, inventory, and step-execution helpers for legacy consolidation (Refs: SPEC-014, ADR-015)."""

from __future__ import annotations

import logging
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from notebooklm_batch_studio.config.study_layout import CategoryRole, StudyLayout
from notebooklm_batch_studio.domain.course_identity import parse_course_folder
from notebooklm_batch_studio.services.legacy_consolidation_inventory import (
    collect_inventory_rows as collect_inventory_rows,
)
from notebooklm_batch_studio.services.legacy_consolidation_inventory import (
    inventory_directory_summary as inventory_directory_summary,
)
from notebooklm_batch_studio.services.legacy_consolidation_notes_state import (
    has_running_note_state as has_running_note_state,
)
from notebooklm_batch_studio.services.legacy_consolidation_notes_state import (
    restore_notes_state_backups,
    rewrite_notes_state_folder_paths,
)

logger = logging.getLogger(__name__)

ActionType = Literal["move", "copy", "merge", "rename_code", "rename_folder", "import_notes", "inventory"]


@dataclass(frozen=True)
class ConsolidationStep:
    """One planned or executed consolidation action item."""

    action: ActionType
    source: str
    target: str
    note: str


@dataclass(frozen=True)
class ConsolidationRequest:
    """User-supplied mappings for planning legacy consolidation."""

    code_maps: dict[str, str] = field(default_factory=dict)
    folder_maps: dict[str, str] = field(default_factory=dict)
    assignments: list[tuple[str, str, CategoryRole, str]] = field(default_factory=list)
    restores: list[tuple[str, str, CategoryRole, str]] = field(default_factory=list)
    note_course_maps: dict[str, str] = field(default_factory=dict)


def unique_dest_path(dst: Path) -> Path:
    """Return `dst` if free, else append `_1`, `_2`, ... before suffix without overwriting.

    Args:
        dst: Desired destination file path.

    Returns:
        Unused `Path` safe to move/copy into.
    """
    if not dst.exists():
        return dst
    idx = 1
    while True:
        candidate = dst.with_name(f"{dst.stem}_{idx}{dst.suffix}")
        if not candidate.exists():
            return candidate
        idx += 1


def _transfer_dir_non_overwriting(
    src_dir: Path, dst_dir: Path, transfer_fn: Callable[[str, str], object]
) -> list[tuple[str, str]]:
    """Move or copy non-hidden files from `src_dir` into `dst_dir` without overwriting.

    Args:
        src_dir: Source directory path.
        dst_dir: Destination directory path.
        transfer_fn: File transfer function taking `(src_str, dst_str)` (`shutil.move` or `shutil.copy2`).

    Returns:
        List of `(old_relative_str, new_relative_str)` pairs for every transferred file.
    """
    if not src_dir.is_dir():
        return []
    transferred: list[tuple[str, str]] = []
    for src_file in sorted(src_dir.rglob("*")):
        if not src_file.is_file() or src_file.is_symlink() or src_file.name.startswith("."):
            continue
        rel = src_file.relative_to(src_dir)
        target = unique_dest_path(dst_dir / rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        transfer_fn(str(src_file), str(target))
        transferred.append((str(rel), str(target.relative_to(dst_dir))))
    return transferred


def merge_directory_non_overwriting(src_dir: Path, dst_dir: Path) -> list[tuple[str, str]]:
    """Move non-hidden files from `src_dir` into `dst_dir` without overwriting or deleting empty dirs.

    Args:
        src_dir: Source directory (e.g. legacy singular folder).
        dst_dir: Destination directory (e.g. canonical plural folder).

    Returns:
        List of `(old_relative_str, new_relative_str)` pairs for every moved file.
    """
    moved = _transfer_dir_non_overwriting(src_dir, dst_dir, shutil.move)
    logger.info("Merged %d files from %s into %s", len(moved), src_dir, dst_dir)
    return moved


def singular_aliases_for(layout: StudyLayout, role: CategoryRole) -> tuple[str, ...]:
    """Collect configured read aliases plus trailing-s singular directory names for `role`.

    Args:
        layout: Active `StudyLayout` configuration.
        role: Semantic category role.

    Returns:
        Ordered deduplicated tuple of alias names distinct from the primary name.
    """
    primary = layout.names[role]
    candidates = list(layout.aliases.get(role, ()))
    if primary.endswith("s") and len(primary) > 1:
        candidates.append(primary[:-1])
    seen: list[str] = []
    for name in candidates:
        if name != primary and name not in seen:
            seen.append(name)
    return tuple(seen)


def apply_folder_rename_step(notes_state_dir: Path, repo: Any, source: str, target: str) -> None:
    """Atomically rename a study folder, NoteStudio state `stitched_path`s, and DB rows.

    Args:
        notes_state_dir: Directory containing NoteStudio state JSON files.
        repo: Active consolidation repository supporting rewrite/commit/rollback.
        source: Existing course folder path string.
        target: Destination school-formatted folder path string.
    """
    src_dir, dst_dir = Path(source), Path(target)
    if not src_dir.is_dir():
        raise FileNotFoundError(f"找不到要改名的課程資料夾：{src_dir}")
    if dst_dir.exists():
        raise FileExistsError(f"目標課程資料夾已存在，拒絕覆寫：{dst_dir}")
    parsed = parse_course_folder(dst_dir.name)
    # Refs: ISSUE-069 — subject is the course title (e.g. 生物統計學), not the `CP__91000-…` folder name.
    meta: dict[str, str] = {"subject": parsed.name if parsed and parsed.is_course else dst_dir.name}
    if parsed and parsed.course_no:
        meta["course_no"] = parsed.course_no
    dst_dir.parent.mkdir(parents=True, exist_ok=True)
    moved, state_backups = False, []
    try:
        shutil.move(str(src_dir), str(dst_dir))
        moved = True
        state_backups = rewrite_notes_state_folder_paths(notes_state_dir, str(src_dir), str(dst_dir))
        repo.rewrite_course_folder_paths(str(src_dir), str(dst_dir), meta=meta)
        repo.commit()
    except Exception:
        repo.rollback()
        restore_notes_state_backups(state_backups)
        if moved and dst_dir.exists() and not src_dir.exists():
            shutil.move(str(dst_dir), str(src_dir))
        raise


def apply_merge_step(repo: Any, source: str, target: str) -> None:
    """Merge a singular category directory into its plural target and sync DB category names.

    Args:
        repo: Consolidation repository.
        source: Source singular directory path string.
        target: Target plural directory path string.
    """
    src_dir, dst_dir = Path(source), Path(target)
    moved = merge_directory_non_overwriting(src_dir, dst_dir)
    if not moved and not src_dir.is_dir():
        return
    course_dir = str(dst_dir.parent.resolve())
    matched_code = next(
        (
            c.code
            for c in repo.list_courses()
            if c.study_dir and str(Path(c.study_dir).resolve()) == course_dir
        ),
        None,
    )
    repo.rewrite_category_name(src_dir.name, dst_dir.name, course_code=matched_code)
    if not matched_code:
        repo.commit()
        return
    for old_rel, new_rel in moved:
        if old_rel != new_rel:
            repo.update_lecture_relative_path(
                matched_code, f"{src_dir.name}/{old_rel}", f"{dst_dir.name}/{new_rel}"
            )
    repo.commit()


def _apply_transfer_step(
    source: str, target: str, transfer_fn: Callable[[str, str], object], label: str
) -> None:
    """Move or copy a file or directory cleanly into `target` without overwriting existing files.

    Args:
        source: Source file or folder path string.
        target: Destination file or directory path string.
        transfer_fn: `shutil.move` or `shutil.copy2`.
        label: Chinese verb used in error messages (`搬移` or `複製`).

    Raises:
        FileNotFoundError: When `source` does not exist.
    """
    src, dst = Path(source), Path(target)
    if src.is_dir():
        _transfer_dir_non_overwriting(src, dst, transfer_fn)
        return
    if not src.is_file():
        raise FileNotFoundError(f"找不到要{label}的檔案：{src}")
    candidate = (dst / src.name) if dst.is_dir() else dst
    final_dst = unique_dest_path(candidate)
    final_dst.parent.mkdir(parents=True, exist_ok=True)
    transfer_fn(str(src), str(final_dst))


def apply_move_step(source: str, target: str) -> None:
    """Move a file or directory cleanly into `target` without overwriting existing files.

    Args:
        source: Source file or folder path string.
        target: Destination file or directory path string.
    """
    _apply_transfer_step(source, target, shutil.move, "搬移")


def apply_copy_step(source: str, target: str) -> None:
    """Copy a file or directory cleanly into `target` without overwriting or deleting source files.

    Args:
        source: Source file or folder path string (e.g. inside `deleted/`).
        target: Destination file or directory path string.
    """
    _apply_transfer_step(source, target, shutil.copy2, "複製")

"""Rewrite course-code references in note files, QA frontmatter, course.toml and scratch when a course code
changes, with rollback (SPEC-030 R8).
"""

from __future__ import annotations

import json
import logging
import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.domain.exceptions import ConflictError
from notebooklm_batch_studio.services.course_rename_files import (
    move_dir_pairs,
    rewrite_migrated_state_stitched_paths,
)

logger = logging.getLogger(__name__)


_FRONTMATTER_RE = re.compile(r"\A(---\r?\n)(.*?)(\r?\n---(?:\r?\n|\Z))", re.DOTALL)


def _safe_note_state_key(name: str) -> str:
    """Match NoteStateManager filename sanitization for `<key>.json` and `<key>.pause.json`.

    Args:
        name: Course code string.

    Returns:
        Filesystem-safe stem matching `services/notes/state_manager.py`.
    """
    cleaned = re.sub(r"[^\w\-.]+", "_", name.strip()).lstrip(".")
    return cleaned or "default"


def has_qa_frontmatter_code(path: Path, code: str) -> bool:
    """Check whether a Markdown file's leading YAML frontmatter references `code`.

    Args:
        path: Markdown file path.
        code: Course code to look for.

    Returns:
        True when `course:` or `course_code:` in frontmatter matches `code`.
    """
    text = path.read_text(encoding="utf-8")
    match = _FRONTMATTER_RE.match(text)
    if match is None:
        return False
    key_re = re.compile(
        rf"^(?:course|course_code)\s*:\s*([\"']?){re.escape(code)}\1\s*(?:#.*)?$", re.MULTILINE
    )
    return key_re.search(match.group(2)) is not None


def _restore_file_text(path: Path, text: str, remove_path: Path | None = None) -> Callable[[], None]:
    """Create a typed rollback callback restoring `path` text and optionally deleting `remove_path`.

    Args:
        path: Original file path to restore.
        text: Original UTF-8 file contents.
        remove_path: New destination path to unlink on rollback when distinct from `path`.

    Returns:
        Zero-argument rollback callable.
    """

    def _undo() -> None:
        """Restore original file bytes and remove migrated destination file."""
        path.write_text(text, encoding="utf-8")
        if remove_path is not None and remove_path != path:
            remove_path.unlink(missing_ok=True)

    return _undo


def _restore_moved_dir(src: Path, dst: Path) -> Callable[[], None]:
    """Create a typed rollback callback moving `dst` back to `src`.

    Args:
        src: Original directory path.
        dst: Destination directory path created by move.

    Returns:
        Zero-argument rollback callable.
    """

    def _undo() -> None:
        """Move renamed scratch directory back to original location."""
        if dst.exists():
            shutil.move(str(dst), str(src))

    return _undo


def rollback_files(undo: list[Callable[[], None]]) -> None:
    """Execute filesystem rollback callbacks in reverse order without masking prior errors.

    Args:
        undo: Stack of rollback callbacks.
    """
    for fn in reversed(undo):
        try:
            fn()
        except Exception:
            logger.exception("Failed reverting file change during course rename rollback")


def _sync_qa_notes_frontmatter(
    qa_files: list[Path], old_code: str, new_code: str, undo: list[Callable[[], None]]
) -> int:
    """Update `course:` / `course_code:` keys inside YAML frontmatter only, recording undo callbacks.

    Args:
        qa_files: Candidate QA Markdown file paths.
        old_code: Previous course code.
        new_code: Replacement course code.
        undo: Stack of rollback callbacks appended in order of modification.

    Returns:
        Number of QA Markdown files updated.
    """
    key_re = re.compile(
        rf"^((?:course|course_code)\s*:\s*)([\"']?){re.escape(old_code)}\2(\s*(?:#.*)?)$", re.MULTILINE
    )
    updated = 0
    for path in qa_files:
        original = path.read_text(encoding="utf-8")
        match = _FRONTMATTER_RE.match(original)
        if match is None:
            continue
        new_fm = key_re.sub(rf"\g<1>\g<2>{new_code}\g<2>\g<3>", match.group(2))
        if new_fm == match.group(2):
            continue
        new_text = f"{match.group(1)}{new_fm}{match.group(3)}{original[match.end() :]}"
        undo.append(_restore_file_text(path, original))
        path.write_text(new_text, encoding="utf-8")
        updated += 1
    return updated


def _sync_course_toml(
    toml_path: Path | None, old_code: str, new_code: str, undo: list[Callable[[], None]]
) -> int:
    """Update `code = "..."` in `course.toml` and push a restore callback on `undo`.

    Args:
        toml_path: Path to `course.toml` or None when absent.
        old_code: Previous course code.
        new_code: Replacement course code.
        undo: Rollback callback stack.

    Returns:
        `1` if updated, otherwise `0`.
    """
    if toml_path is None or not toml_path.is_file():
        return 0
    original = toml_path.read_text(encoding="utf-8")
    code_re = re.compile(rf'^(code\s*=\s*)(["\']){re.escape(old_code)}\2(\s*(?:#.*)?)$', re.MULTILINE)
    updated = code_re.sub(rf"\g<1>\g<2>{new_code}\g<2>\g<3>", original)
    if updated == original:
        return 0
    undo.append(_restore_file_text(toml_path, original))
    toml_path.write_text(updated, encoding="utf-8")
    return 1


def _sync_notes_state_files(
    state_files: list[tuple[Path, Path]], old_code: str, new_code: str, undo: list[Callable[[], None]]
) -> int:
    """Rename note state JSON / pause JSON files and rewrite `course_key`, recording undo callbacks.

    Args:
        state_files: List of `(src_path, dst_path)` pairs.
        old_code: Previous course code.
        new_code: Replacement course code.
        undo: Rollback callback stack.

    Returns:
        Number of state files migrated.
    """
    for src, dst in state_files:
        if dst != src and dst.exists():
            raise ConflictError(f"筆記狀態目標檔案已存在：{dst}")
        raw = src.read_text(encoding="utf-8")
        payload = json.loads(raw)
        if isinstance(payload, dict) and payload.get("course_key") == old_code:
            payload["course_key"] = new_code
        dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        if dst != src:
            src.unlink()
        undo.append(_restore_file_text(src, raw, remove_path=dst))
    return len(state_files)


def _move_scratch_dir(scratch_src: Path | None, scratch_dst: Path, undo: list[Callable[[], None]]) -> int:
    """Move `scratch/notes/<old>` to `scratch/notes/<new>` and push reverse move on `undo`.

    Args:
        scratch_src: Existing source scratch directory or None.
        scratch_dst: Destination scratch directory.
        undo: Rollback callback stack.

    Returns:
        `1` if moved, otherwise `0`.
    """
    if scratch_src is None or not scratch_src.is_dir():
        return 0
    if scratch_dst.exists():
        raise ConflictError(f"暫存草稿目標資料夾已存在：{scratch_dst}")
    scratch_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(scratch_src), str(scratch_dst))
    undo.append(_restore_moved_dir(scratch_src, scratch_dst))
    return 1


def sync_all_files(
    targets: dict[str, Any], old_code: str, new_code: str, undo: list[Callable[[], None]]
) -> dict[str, int]:
    """Synchronize all local files for a course-code rename and record undo callbacks.

    Args:
        targets: Collected filesystem target paths from `_collect_file_targets`.
        old_code: Current course code.
        new_code: Replacement course code.
        undo: Stack of rollback callbacks appended as files are modified.

    Returns:
        Dictionary of updated file counts per artifact kind.
    """
    scratch_src, scratch_dst = targets["scratch_src"], targets["scratch_dst"]
    toml_n = _sync_course_toml(targets["toml"], old_code, new_code, undo)
    state_n = _sync_notes_state_files(targets["state_files"], old_code, new_code, undo)
    rewrite_migrated_state_stitched_paths(targets["state_files"], old_code, new_code, scratch_dst.parent)
    scratch_n = _move_scratch_dir(scratch_src, scratch_dst, undo)
    out_n = move_dir_pairs(targets["output_pairs"], undo, "後備輸出")
    rev_n = move_dir_pairs(targets["review_pairs"], undo, "needs_review ")
    qa_files = [
        scratch_dst / p.relative_to(scratch_src) if scratch_src and p.is_relative_to(scratch_src) else p
        for p in targets["qa_files"]
    ]
    qa_n = _sync_qa_notes_frontmatter(qa_files, old_code, new_code, undo)
    return {
        "course_toml": toml_n,
        "notes_state": state_n,
        "scratch_notes": scratch_n,
        "course_output": out_n,
        "needs_review": rev_n,
        "qa_notes": qa_n,
    }

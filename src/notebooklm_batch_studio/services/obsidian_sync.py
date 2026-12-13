"""Manual selective sync of final 03 Notes Markdown files to Obsidian / iCloud (SPEC-041)."""

from __future__ import annotations

import logging
import shlex
import shutil
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.domain.exceptions import InvalidInputError

logger = logging.getLogger(__name__)

_NOTE_CATEGORIES = ("QA_Notes", "NoteStudio", "NotebookLM")


def _extract_category_and_course(rel_parts: tuple[str, ...]) -> tuple[str, str]:
    """Derive course label and note category from a study-relative path.

    Args:
        rel_parts: Path parts relative to `study_root`.

    Returns:
        Tuple of `(course_label, category)`.
    """
    notes_idx = rel_parts.index("03 Notes")
    course_label = "/".join(rel_parts[:notes_idx]) or "unknown"
    category = rel_parts[notes_idx + 1] if len(rel_parts) > notes_idx + 1 else "Notes"
    return course_label, category


def list_sync_candidates(study_root: Path, course_code: str | None = None) -> list[dict[str, Any]]:
    """List final `.md` notes under `03 Notes/` eligible for manual Obsidian sync.

    Args:
        study_root: Root `study/` directory.
        course_code: Optional course code or folder substring filter.

    Returns:
        Sorted list of candidate note metadata dictionaries.
    """
    if not study_root.exists():
        return []
    root_resolved = study_root.resolve()
    items: list[dict[str, Any]] = []
    filt = (course_code or "").strip().lower()
    for path in sorted(root_resolved.rglob("*.md")):
        if not path.is_file() or path.name.startswith("."):
            continue
        rel = path.relative_to(root_resolved)
        parts = rel.parts
        if "03 Notes" not in parts:
            continue
        notes_idx = parts.index("03 Notes")
        if len(parts) <= notes_idx + 2 or parts[notes_idx + 1] not in _NOTE_CATEGORIES:
            continue
        course_label, category = _extract_category_and_course(parts)
        if filt and filt not in course_label.lower() and filt not in course_label.replace("__", "").lower():
            continue
        stat = path.stat()
        items.append(
            {
                "rel_path": rel.as_posix(),
                "course": course_label,
                "category": category,
                "filename": path.name,
                "size_bytes": stat.st_size,
                "mtime": stat.st_mtime,
            }
        )
    return items


def _resolve_checked_source(study_root: Path, rel_path: str) -> Path:
    """Resolve and validate a relative `.md` note path inside `study_root`.

    Args:
        study_root: Root `study/` directory.
        rel_path: Relative POSIX path from `list_sync_candidates`.

    Returns:
        Resolved source file path.

    Raises:
        InvalidInputError: When path escapes `study_root`, is not `.md`, or is missing.
    """
    root = study_root.resolve()
    candidate = (root / rel_path).resolve()
    if (
        not candidate.is_relative_to(root)
        or candidate.suffix.lower() != ".md"
        or "03 Notes" not in candidate.parts
    ):
        raise InvalidInputError(f"不允許的同步路徑：{rel_path}")
    if not candidate.is_file():
        raise InvalidInputError(f"找不到筆記檔案：{rel_path}")
    return candidate


def _needs_copy(src: Path, dst: Path) -> bool:
    """Return True when destination is missing or differs in size/mtime.

    Args:
        src: Source file path.
        dst: Destination file path.

    Returns:
        True if the file should be copied.
    """
    if not dst.exists():
        return True
    s_stat, d_stat = src.stat(), dst.stat()
    return s_stat.st_size != d_stat.st_size or s_stat.st_mtime > d_stat.st_mtime + 1e-3


def sync_selected_notes(study_root: Path, target_dir: Path, rel_paths: list[str]) -> dict[str, Any]:
    """Incrementally copy user-selected `.md` notes into `target_dir`.

    Args:
        study_root: Root `study/` directory.
        target_dir: Destination Obsidian/iCloud folder.
        rel_paths: Selected relative paths from `list_sync_candidates`.

    Returns:
        Summary dictionary with `ok`, `copied_count`, `skipped_count`, or `permission_denied`.
    """
    if not rel_paths:
        raise InvalidInputError("請至少勾選一份要同步的筆記")
    sources = [(_resolve_checked_source(study_root, rp), rp) for rp in rel_paths]
    dest_root = target_dir.expanduser()
    copied: list[str] = []
    skipped: list[str] = []
    try:
        dest_root.mkdir(parents=True, exist_ok=True)
        for src, rp in sources:
            dst = dest_root / rp
            dst.parent.mkdir(parents=True, exist_ok=True)
            if _needs_copy(src, dst):
                shutil.copy2(src, dst)
                copied.append(rp)
            else:
                skipped.append(rp)
    except PermissionError as err:
        logger.warning("Obsidian/iCloud sync blocked by macOS permissions: %s", err)
        cmds = [
            f"mkdir -p {shlex.quote(str((dest_root / rp).parent))} && "
            f"cp -p {shlex.quote(str(src))} {shlex.quote(str(dest_root / rp))}"
            for src, rp in sources
        ]
        return {
            "ok": False,
            "permission_denied": True,
            "target_dir": str(dest_root),
            "error": str(err),
            "fallback_commands": cmds,
        }
    return {
        "ok": True,
        "permission_denied": False,
        "target_dir": str(dest_root),
        "copied": copied,
        "skipped": skipped,
        "copied_count": len(copied),
        "skipped_count": len(skipped),
    }

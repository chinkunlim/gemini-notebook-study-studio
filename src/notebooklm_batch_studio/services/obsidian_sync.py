"""Manual selective sync of final 03 Notes Markdown files to Obsidian / iCloud (SPEC-041)."""

from __future__ import annotations

import hashlib
import json
import logging
import os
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


def resolve_sync_target(configured: Path | None, override: str | None) -> Path:
    """Pick the sync destination, allowing only `OBSIDIAN_SYNC_DIR` or a folder inside it.

    Args:
        configured: `OBSIDIAN_SYNC_DIR` from config, or None when unset.
        override: Optional folder typed by the user (HTTP / MCP `target_dir`).

    Returns:
        Destination folder path.

    Raises:
        InvalidInputError: When nothing is configured, or the override resolves outside
            the configured folder (Refs: ISSUE-118, ADR-013).
    """
    if configured is None:
        raise InvalidInputError("尚未設定 OBSIDIAN_SYNC_DIR，請先在 .env 設定 Obsidian Vault 資料夾")
    base = configured.expanduser()
    raw = (override or "").strip()
    if not raw:
        return base
    candidate = Path(raw).expanduser()
    if not candidate.resolve().is_relative_to(base.resolve()):
        logger.warning("Obsidian sync target outside OBSIDIAN_SYNC_DIR rejected")
        raise InvalidInputError("同步目的地只能是 OBSIDIAN_SYNC_DIR 或其中的子資料夾")
    return candidate


def _sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file.

    Args:
        path: File to hash.

    Returns:
        Hex digest string.
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_manifest(manifest_path: Path | None) -> dict[str, str]:
    """Load the `{destination path: sha256 last written}` sync manifest.

    Args:
        manifest_path: JSON manifest file in `DATA_DIR/state/`, or None.

    Returns:
        Mapping of absolute destination paths to the hash this program last copied.
    """
    if manifest_path is None or not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("Obsidian sync manifest unreadable; changed copies become conflicts: %s", exc)
        return {}
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}


def _save_manifest(manifest_path: Path | None, manifest: dict[str, str]) -> None:
    """Write the sync manifest atomically (temp file, then replace).

    Args:
        manifest_path: JSON manifest file, or None to skip.
        manifest: Mapping to store.
    """
    if manifest_path is None:
        return
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = manifest_path.with_name(manifest_path.name + ".tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, manifest_path)


def _decide_copy(src: Path, dst: Path, last_written: str | None) -> str:
    """Decide what to do with one note: `copy`, `skip` or `conflict`.

    A vault copy whose content differs from both the source and what this program last
    wrote was edited in Obsidian, so it is a conflict and is never overwritten
    (Refs: ISSUE-118).

    Args:
        src: Source note.
        dst: Destination in the vault.
        last_written: SHA-256 this program last copied to `dst`, or None.

    Returns:
        One of `"copy"`, `"skip"`, `"conflict"`.
    """
    if not dst.exists():
        return "copy"
    dst_hash = _sha256(dst)
    if dst_hash == _sha256(src):
        return "skip"
    return "copy" if last_written == dst_hash else "conflict"


def _sync_one(src: Path, dst: Path, manifest: dict[str, str]) -> str:
    """Copy, skip or keep one note as a conflict, updating the manifest.

    Args:
        src: Source note.
        dst: Destination in the vault.
        manifest: Destination path -> SHA-256 last written; updated in place.

    Returns:
        The action taken: `"copy"`, `"skip"` or `"conflict"`.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    action = _decide_copy(src, dst, manifest.get(str(dst)))
    if action == "copy":
        shutil.copy2(src, dst)
    if action in ("copy", "skip"):
        manifest[str(dst)] = _sha256(dst)
    else:
        logger.warning("Obsidian copy edited in the vault; kept as conflict: %s", dst.name)
    return action


def _permission_denied_result(
    dest_root: Path, sources: list[tuple[Path, str]], err: OSError
) -> dict[str, Any]:
    """Build the honest result when macOS blocks writing to iCloud Drive.

    Args:
        dest_root: Destination vault folder.
        sources: `(source path, relative path)` pairs that were selected.
        err: The permission error.

    Returns:
        Result with `permission_denied` and shell commands the user can run instead.
    """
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


def sync_selected_notes(
    study_root: Path,
    target_dir: Path,
    rel_paths: list[str],
    manifest_path: Path | None = None,
) -> dict[str, Any]:
    """Incrementally copy user-selected `.md` notes into `target_dir`.

    Args:
        study_root: Root `study/` directory.
        target_dir: Destination Obsidian/iCloud folder (already checked by `resolve_sync_target`).
        rel_paths: Selected relative paths from `list_sync_candidates`.
        manifest_path: JSON file recording what was last copied, used to tell Obsidian edits
            apart from older copies; None treats every differing copy as a conflict.

    Returns:
        Summary dictionary with `ok`, `copied`, `skipped`, `conflicts` and their counts,
        or `permission_denied` details.

    Raises:
        InvalidInputError: When nothing is selected or a path is not an allowed note.
    """
    if not rel_paths:
        raise InvalidInputError("請至少勾選一份要同步的筆記")
    sources = [(_resolve_checked_source(study_root, rp), rp) for rp in rel_paths]
    dest_root = target_dir.expanduser()
    manifest = _load_manifest(manifest_path)
    done: dict[str, list[str]] = {"copy": [], "skip": [], "conflict": []}
    try:
        dest_root.mkdir(parents=True, exist_ok=True)
        for src, rp in sources:
            done[_sync_one(src, dest_root / rp, manifest)].append(rp)
        _save_manifest(manifest_path, manifest)
    except PermissionError as err:
        return _permission_denied_result(dest_root, sources, err)
    return {
        "ok": True,
        "permission_denied": False,
        "target_dir": str(dest_root),
        "copied": done["copy"],
        "skipped": done["skip"],
        "conflicts": done["conflict"],
        "copied_count": len(done["copy"]),
        "skipped_count": len(done["skip"]),
        "conflict_count": len(done["conflict"]),
    }

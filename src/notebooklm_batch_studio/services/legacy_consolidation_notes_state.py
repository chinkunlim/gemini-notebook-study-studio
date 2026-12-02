"""Rewrite, back up and restore note-studio state files when consolidation moves course folders (ADR-015,
SPEC-030 R8).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def _rewrite_prefix(raw: str, prefixes: tuple[str, ...], new_dir: str) -> str | None:
    """Replace `prefixes` in `raw` with `new_dir` when equal or subpath (handling OS symlinks).

    Args:
        raw: Original path string.
        prefixes: Matching old prefix strings (raw and resolved).
        new_dir: Replacement prefix directory string.

    Returns:
        Updated string if matched, otherwise None.
    """
    for candidate in dict.fromkeys([raw, os.path.realpath(raw)]):
        for prefix in prefixes:
            if candidate == prefix:
                return new_dir
            if candidate.startswith(prefix + os.sep):
                return f"{new_dir}{candidate[len(prefix) :]}"
    return None


def rewrite_notes_state_folder_paths(
    notes_state_dir: Path, old_dir: str, new_dir: str
) -> list[tuple[Path, str]]:
    """Rewrite NoteStudio `stitched_path` entries matching `old_dir` across state JSON files.

    Args:
        notes_state_dir: Directory storing `<course_key>.json` NoteStudio states.
        old_dir: Old course study directory string.
        new_dir: New course study directory string.

    Returns:
        List of `(file_path, original_json_text)` backups for rollback on failure.
    """
    if not notes_state_dir.is_dir():
        return []
    prefixes = tuple(dict.fromkeys([str(Path(old_dir)), str(Path(old_dir).resolve())]))
    backups: list[tuple[Path, str]] = []
    for state_file in sorted(notes_state_dir.glob("*.json")):
        if state_file.name.endswith(".pause.json"):
            continue
        raw_text = state_file.read_text(encoding="utf-8")
        payload = json.loads(raw_text)
        if _rewrite_payload_chapters(payload, prefixes, new_dir):
            backups.append((state_file, raw_text))
            state_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return backups


def _rewrite_payload_chapters(payload: object, prefixes: tuple[str, ...], new_dir: str) -> bool:
    """Mutate matching `chapters.*.stitched_path` entries inside parsed state payload.

    Args:
        payload: Parsed JSON dictionary.
        prefixes: Matching old folder prefixes.
        new_dir: Replacement folder prefix.

    Returns:
        True if at least one `stitched_path` changed.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("chapters"), dict):
        return False
    changed = False
    for chapter in payload["chapters"].values():
        if not isinstance(chapter, dict) or not isinstance(chapter.get("stitched_path"), str):
            continue
        updated = _rewrite_prefix(chapter["stitched_path"], prefixes, new_dir)
        if updated is not None and updated != chapter["stitched_path"]:
            chapter["stitched_path"] = updated
            changed = True
    return changed


def restore_notes_state_backups(backups: list[tuple[Path, str]]) -> None:
    """Restore pre-rename JSON text for NoteStudio state files during rollback.

    Args:
        backups: Sequence of `(state_file_path, original_text)` recorded before writing.
    """
    for path, raw_text in backups:
        path.write_text(raw_text, encoding="utf-8")


def has_running_note_state(notes_state_dir: Path) -> bool:
    """Return True when any NoteStudio course state JSON marks a chapter or run as `running`.

    Args:
        notes_state_dir: Directory containing NoteStudio state JSON files.

    Returns:
        True when any note generation job is active.
    """
    if not notes_state_dir.is_dir():
        return False
    for state_file in sorted(notes_state_dir.glob("*.json")):
        if state_file.name.endswith(".pause.json"):
            continue
        payload = json.loads(state_file.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            continue
        chapters = payload.get("chapters", {})
        if payload.get("status") == "running" or (
            isinstance(chapters, dict)
            and any(isinstance(ch, dict) and ch.get("status") == "running" for ch in chapters.values())
        ):
            return True
    return False

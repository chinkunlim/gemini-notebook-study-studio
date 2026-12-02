"""Inventory of legacy data folders (loose data dirs, non-standard study folders) for the consolidation
plan (ADR-015, SPEC-030 R8).
"""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from pathlib import Path

from notebooklm_batch_studio.domain.course_identity import parse_course_folder

logger = logging.getLogger(__name__)


MANAGED_DATA_DIRS = frozenset(
    {
        "db",
        "logs",
        "state",
        "input",
        "output",
        "needs_review",
        "study",
        "scratch",
        "deleted",
        "tmp",
        "diagnostics",
        "fonts",
        "prompts",
    }
)


def inventory_directory_summary(folder: Path) -> str:
    """Compute a read-only summary string (files, MB, modified date, learning artifacts).

    Args:
        folder: Directory to summarize without modifying or copying files.

    Returns:
        Compact summary string covering counts, size, date, and extension breakdown.
    """
    total_bytes, file_count = 0, 0
    ext_counts: dict[str, int] = {}
    for root, _dirs, files in os.walk(folder, followlinks=False):
        for fname in files:
            fpath = Path(root) / fname
            if fpath.is_symlink() or fname.startswith("."):
                continue
            file_count += 1
            total_bytes += fpath.stat().st_size
            ext = fpath.suffix.lower() or "(no-ext)"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1
    mtime_iso = datetime.fromtimestamp(folder.stat().st_mtime, tz=UTC).strftime("%Y-%m-%d")
    has_learning = any(k in ext_counts for k in (".json", ".md", ".pdf"))
    ext_str = ", ".join(f"{k}:{v}" for k, v in sorted(ext_counts.items())) or "empty"
    return (
        f"size={total_bytes}B ({total_bytes / (1024 * 1024):.2f}MB) | date={mtime_iso} | "
        f"files={file_count} | has_learning_data={has_learning} | ext=[{ext_str}]"
    )


def _scan_loose_data_dirs(data_dir: Path, assigned_paths: set[Path]) -> list[tuple[str, str, str]]:
    """Collect inventory rows for unexpected loose top-level directories in `DATA_DIR`.

    Args:
        data_dir: Configured `DATA_DIR`.
        assigned_paths: Paths already explicitly assigned via `--assign`.

    Returns:
        List of `(source, target, note)` inventory tuples.
    """
    if not data_dir.is_dir():
        return []
    rows: list[tuple[str, str, str]] = []
    for entry in sorted(data_dir.iterdir()):
        if not entry.is_dir() or entry.name.startswith(".") or entry.name in MANAGED_DATA_DIRS:
            continue
        if entry.resolve() in assigned_paths:
            continue
        rows.append(
            (str(entry), "(DATA_DIR 散落資料夾，待 --assign 指派)", inventory_directory_summary(entry))
        )
    return rows


def _scan_nonstandard_study(study_root: Path, mapped_folders: set[str]) -> list[tuple[str, str, str]]:
    """Collect inventory rows for `study/<term>/<folder>` dirs lacking school numbering.

    Args:
        study_root: Configured `study/` directory.
        mapped_folders: Folder paths/names already targeted by `--folder`.

    Returns:
        List of `(source, target, note)` inventory tuples.
    """
    if not study_root.is_dir():
        return []
    rows: list[tuple[str, str, str]] = []
    for term_dir in sorted(study_root.iterdir()):
        if not term_dir.is_dir() or term_dir.name.startswith("."):
            continue
        rows.extend(_scan_term_nonstandard_dirs(term_dir, mapped_folders))
    return rows


def _scan_term_nonstandard_dirs(term_dir: Path, mapped_folders: set[str]) -> list[tuple[str, str, str]]:
    """Scan one semester directory inside `study/` for non-standard course folders.

    Args:
        term_dir: Term directory path.
        mapped_folders: Folder paths/names already handled by `--folder`.

    Returns:
        List of `(source, target, note)` inventory tuples.
    """
    rows: list[tuple[str, str, str]] = []
    for cdir in sorted(term_dir.iterdir()):
        if not cdir.is_dir() or cdir.name.startswith("."):
            continue
        if str(cdir.resolve()) in mapped_folders or cdir.name in mapped_folders:
            continue
        parsed = parse_course_folder(cdir.name)
        if parsed is None or not parsed.course_no:
            rows.append(
                (str(cdir), "(非校方命名資料夾，可用 --folder 改名)", inventory_directory_summary(cdir))
            )
    return rows


def collect_inventory_rows(
    data_dir: Path,
    study_root: Path,
    deleted_dir: Path,
    skip_sets: tuple[set[Path], set[str]],
) -> list[tuple[str, str, str]]:
    """Collect read-only `(source, target, note)` inventory rows across data, study, and deleted dirs.

    Args:
        data_dir: Configured `DATA_DIR`.
        study_root: Configured `study/` root.
        deleted_dir: Configured `deleted/` root.
        skip_sets: Tuple of `(assigned_paths, mapped_folder_keys)` already covered by actions.

    Returns:
        List of `(source, target, note)` inventory tuples.
    """
    assigned_paths, mapped_folders = skip_sets
    rows = _scan_loose_data_dirs(data_dir, assigned_paths)
    rows.extend(_scan_nonstandard_study(study_root, mapped_folders))
    if not deleted_dir.is_dir():
        return rows
    for entry in sorted(deleted_dir.iterdir()):
        if entry.is_dir() and not entry.name.startswith("."):
            rows.append((str(entry), "(deleted 只清點不搬不刪)", inventory_directory_summary(entry)))
    return rows

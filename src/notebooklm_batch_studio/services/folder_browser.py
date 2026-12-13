"""Read-only folder browser so the web app can pick course folders by clicking instead of typing.

A browser cannot hand a web page the absolute path of a local folder, so the local server lists
folders for it. Browsing is limited to the user's home directory and never reads file contents;
it only counts PDFs so the user can see which folder is a course.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.domain.study_layout import DEFAULT_LAYOUT, CategoryRole
from notebooklm_batch_studio.services.course_parser import count_lecture_pdfs

logger = logging.getLogger(__name__)

SHORTCUT_NAMES = ("Desktop", "Documents", "Downloads")


def _pdf_count(folder: Path) -> int:
    """Count the lecture PDFs (or unsplit 01 Materials textbook PDFs) a folder offers.

    A plain folder counts the PDFs directly inside it; a folder in the study layout counts
    `02 Handouts` / split chapters first, and falls back to top-level PDFs inside `01 Materials`
    so a newly prepared textbook course folder can still be picked (SPEC-033 S6).

    Args:
        folder: Folder to inspect.

    Returns:
        Number of `.pdf` files (0 when the folder cannot be read).
    """
    count = count_lecture_pdfs(folder)
    if count > 0:
        return count
    try:
        return sum(
            1
            for mat_dir in DEFAULT_LAYOUT.category_dirs(folder, CategoryRole.MATERIALS)
            for p in mat_dir.iterdir()
            if p.is_file() and p.suffix.lower() == ".pdf" and not p.name.startswith(".")
        )
    except OSError:
        return 0


def _entry(folder: Path, label: str | None = None, count: bool = True) -> dict[str, Any]:
    """Describe one folder for the picker.

    Args:
        folder: Folder path.
        label: Display name (defaults to the folder name).
        count: Count the PDFs inside. False for ~/Desktop, ~/Documents and ~/Downloads on the start
            screen: macOS asks the user before a program lists them, which froze the picker (ISSUE-079).

    Returns:
        Dictionary with name, absolute path and PDF count (None when not counted).
    """
    pdf_count = _pdf_count(folder) if count else None
    return {"name": label or folder.name, "path": str(folder), "pdf_count": pdf_count}


def _shortcut_response(config: AppConfig, root: Path) -> dict[str, Any]:
    """Return top-level folder picker shortcuts.

    Args:
        config: Application configuration providing `study_root_dir`, `scratch_dir`, and legacy path.
        root: Allowed home root directory.

    Returns:
        Shortcut listing dictionary.
    """
    candidates = [
        (config.study_root_dir, "學習資料庫 (study)"),
        (config.scratch_dir, "未歸檔暫存 (scratch)"),
        (config.courses_input_dir, "舊課程資料夾（待整併）"),
    ]
    shortcuts = [_entry(folder.resolve(), label) for folder, label in candidates if folder.is_dir()]
    # Not opened until the user clicks one (macOS privacy prompt, ISSUE-079)
    shortcuts += [_entry(root / name, count=False) for name in SHORTCUT_NAMES if (root / name).is_dir()]
    return {"path": None, "parent": None, "pdf_count": 0, "folders": shortcuts}


def _allowed_root(folder: Path, config: AppConfig, home: Path) -> Path | None:
    """Return the closest allowed root containing `folder` (home, study or scratch), or None.

    The study/scratch shortcuts must open even when DATA_DIR lives outside home (ISSUE-078);
    "up" navigation stops at the returned root.

    Args:
        folder: Resolved folder to open.
        config: Application configuration.
        home: Resolved home (or test) root.

    Returns:
        The deepest allowed root that contains `folder`, or None when none does.
    """
    roots = [home, config.study_root_dir.resolve(), config.scratch_dir.resolve()]
    allowed = [r for r in roots if folder.is_relative_to(r)]
    return max(allowed, key=lambda r: len(r.parts)) if allowed else None


def browse_folders(path: str | None, config: AppConfig, home: Path | None = None) -> dict[str, Any]:
    """List the sub-folders of a folder, or the starting shortcuts when no path is given.

    Args:
        path: Absolute folder path to open, or None for the shortcuts.
        config: Application configuration (first shortcuts are `study_root_dir` and `scratch_dir`).
        home: Allowed root (defaults to the user's home directory; tests pass a temp folder). The
            configured study and scratch folders are always allowed too.

    Returns:
        Dictionary with `path` (None for shortcuts), `parent` (None at the top), `pdf_count`
        and `folders` (name, path, pdf_count for each visible sub-folder, sorted by name).

    Raises:
        ValueError: When the path is outside the allowed roots or is not a folder.
    """
    root = (home or Path.home()).resolve()
    if not path:
        return _shortcut_response(config, root)

    folder = Path(path).expanduser().resolve()
    allowed = _allowed_root(folder, config, root)
    if allowed is None or not folder.is_dir():
        raise InvalidInputError(f"無法使用這個資料夾：{path}")
    root = allowed
    try:
        children = sorted(
            (c for c in folder.iterdir() if c.is_dir() and not c.name.startswith(".")),
            key=lambda c: c.name.lower(),
        )
    except OSError as err:
        raise InvalidInputError(f"無法讀取資料夾：{path}") from err
    parent = str(folder.parent) if folder != root and folder.parent.is_relative_to(root) else None
    logger.info("Browsing folder %s (%d sub-folders)", folder, len(children))
    return {
        "path": str(folder),
        "parent": parent,
        "pdf_count": _pdf_count(folder),
        "folders": [_entry(c) for c in children],
    }

"""Create browser-profile folders that only the current user can read (Refs: ADR-013).

Chrome / Playwright profiles hold signed-in Google and library session cookies, so they are
created (or tightened) with mode 700 instead of the default umask (usually 755).
"""

from __future__ import annotations

import logging
import os
import stat
from pathlib import Path

logger = logging.getLogger(__name__)

# Owner read / write / execute only.
PRIVATE_DIR_MODE = 0o700
PRIVATE_FILE_MODE = 0o600


def ensure_private_dir(path: Path) -> Path:
    """Create `path` if needed and restrict it to the current user (mode 700).

    Args:
        path: Folder holding browser profile data.

    Returns:
        The same path, now existing with private permissions.
    """
    path.mkdir(parents=True, exist_ok=True, mode=PRIVATE_DIR_MODE)
    current = stat.S_IMODE(path.stat().st_mode)
    if current != PRIVATE_DIR_MODE:
        try:
            os.chmod(path, PRIVATE_DIR_MODE)
            logger.info("Restricted browser profile folder permissions to 700: %s", path)
        except OSError as exc:
            logger.warning("Could not restrict permissions of %s: %s", path, exc)
    return path


def _tighten(path: Path, mode: int) -> bool:
    """Set `mode` on one path when it differs.

    Args:
        path: File or folder (not a symlink).
        mode: Wanted permission bits.

    Returns:
        True when the mode was changed.
    """
    if stat.S_IMODE(path.lstat().st_mode) == mode:
        return False
    os.chmod(path, mode)
    return True


def _secure_folder(base: Path, files: list[str]) -> int:
    """Tighten one folder and the regular files directly in it.

    Args:
        base: Folder.
        files: File names in it.

    Returns:
        Number of paths changed.
    """
    changed = 0
    try:
        changed += _tighten(base, PRIVATE_DIR_MODE)
        targets = [base / n for n in files if not (base / n).is_symlink()]
        changed += sum(_tighten(f, PRIVATE_FILE_MODE) for f in targets)
    except OSError as exc:
        logger.warning("Could not restrict permissions under %s: %s", base, exc)
    return changed


def secure_tree(root: Path) -> int:
    """Make every folder under `root` 700 and every file 600 (SPEC-035 R5); symlinks are left alone.

    The sign-in folder holds Google session cookies and browser profiles, so nobody but the owner should
    read or list it (project rule 5).

    Args:
        root: Sign-in folder (`NOTEBOOKLM_HOME`); missing folders are ignored.

    Returns:
        Number of paths whose permissions were tightened.
    """
    if not root.is_dir():
        return 0
    changed = 0
    for current, dirs, files in os.walk(root):
        base = Path(current)
        changed += _secure_folder(base, files)
        dirs[:] = [d for d in dirs if not (base / d).is_symlink()]
    if changed:
        logger.info("Restricted %d paths in the sign-in folder to 700/600: %s", changed, root)
    return changed


def secure_private_files(data_dir: Path, files: list[Path]) -> int:
    """Owner-only access for the data folder (700) and secret or personal files (600), SPEC-036 review.

    Args:
        data_dir: DATA_DIR (only the folder itself; its contents keep their modes).
        files: Files such as `.env`, `app.db` and its `-wal` / `-shm` companions (missing ones skipped).

    Returns:
        Number of paths tightened.
    """
    changed = 0
    try:
        if data_dir.is_dir():
            changed += _tighten(data_dir, PRIVATE_DIR_MODE)
        for path in files:
            if path.is_file() and not path.is_symlink():
                changed += _tighten(path, PRIVATE_FILE_MODE)
    except OSError as exc:
        logger.warning("Could not restrict permissions: %s", exc)
    if changed:
        logger.info("Restricted %d private paths to owner-only access", changed)
    return changed

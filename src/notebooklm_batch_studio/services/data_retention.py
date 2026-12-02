"""Retention for `DATA_DIR/deleted/`: list entries older than 90 days; delete only on confirmation
(SPEC-031 R23). Nothing is removed automatically, and only top-level entries of deleted/ that are
already past the age limit can be removed (names with path separators are refused).
"""

from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

RETENTION_DAYS = 90


def _size(path: Path) -> int:
    """Total bytes of a file or folder.

    Args:
        path: File or folder.

    Returns:
        Size in bytes.
    """
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def _age_days(path: Path) -> float:
    """Days since the newest modification inside an entry.

    Args:
        path: File or folder.

    Returns:
        Age in days.
    """
    stamps = [path.stat().st_mtime] + ([f.stat().st_mtime for f in path.rglob("*")] if path.is_dir() else [])
    return (time.time() - max(stamps)) / 86400


def list_expired(deleted_dir: Path, days: int = RETENTION_DAYS) -> list[dict[str, Any]]:
    """Entries of deleted/ whose newest file is older than `days`.

    Args:
        deleted_dir: The deleted/ folder.
        days: Age limit.

    Returns:
        `[{"name", "bytes", "age_days"}]`, oldest first.
    """
    if not deleted_dir.is_dir():
        return []
    rows = []
    for entry in deleted_dir.iterdir():
        if entry.name.startswith("."):
            continue
        age = _age_days(entry)
        if age >= days:
            rows.append({"name": entry.name, "bytes": _size(entry), "age_days": int(age)})
    return sorted(rows, key=lambda r: -int(r["age_days"]))


def purge_expired(
    deleted_dir: Path, names: list[str], confirm: bool, days: int = RETENTION_DAYS
) -> dict[str, Any]:
    """Permanently delete the named expired entries of deleted/.

    Args:
        deleted_dir: The deleted/ folder.
        names: Entry names chosen by the user.
        confirm: Must be True; otherwise nothing happens.
        days: Age limit (entries younger than this are refused).

    Returns:
        `{"removed": [...], "refused": [...], "freed_bytes": n}`.
    """
    if not confirm:
        return {"removed": [], "refused": [], "freed_bytes": 0, "message": "未確認，沒有刪除任何東西"}
    expired = {r["name"]: r for r in list_expired(deleted_dir, days)}
    removed, refused, freed = [], [], 0
    for name in names:
        if name not in expired or "/" in name or name in ("", ".", ".."):
            refused.append(name)
            continue
        target = deleted_dir / name
        freed += int(expired[name]["bytes"])
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        removed.append(name)
    logger.info("Deleted-folder purge removed=%s refused=%s freed=%d", removed, refused, freed)
    return {"removed": removed, "refused": refused, "freed_bytes": freed}

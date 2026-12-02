"""Weekly database health check: SQLite integrity check plus a WAL-safe backup (SPEC-031 R13).

The backup uses SQLite's online backup API, so rows still in the `-wal` file are included (a plain
file copy of `app.db` could miss them now that the database runs in WAL mode, SPEC-031 R5). Backups
land in `DATA_DIR/backups/db-<time>-weekly/app.db`, next to the ones `update.sh` makes, and are
listed and pruned by `services/backups.py`.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.services.backups import rotate_weekly

logger = logging.getLogger(__name__)


def _sqlite_path(config: AppConfig) -> Path | None:
    """Return the SQLite file of the configured database, or None for other databases.

    Args:
        config: Application configuration.

    Returns:
        Database file path, or None.
    """
    url = config.database_url
    if not url.startswith("sqlite:///") or url.endswith(":memory:"):
        return None
    return Path(url.removeprefix("sqlite:///"))


def check_database(config: AppConfig, backup: bool = True) -> dict[str, Any]:
    """Run `PRAGMA integrity_check` and, when it passes, back the database up.

    Args:
        config: Application configuration.
        backup: Also write a backup copy.

    Returns:
        `{"status": "ok" | "corrupt" | "missing" | "skipped", "ok": bool, "detail": str,
        "backup": path or None}`.
    """
    path = _sqlite_path(config)
    if path is None:
        return {"status": "skipped", "ok": True, "detail": "not a SQLite file database", "backup": None}
    if not path.is_file():
        return {"status": "missing", "ok": False, "detail": f"database not found: {path}", "backup": None}
    logger.info("Database health check started path=%s", path)
    with sqlite3.connect(path, timeout=30) as source:
        rows = [r[0] for r in source.execute("PRAGMA integrity_check").fetchall()]
        if rows != ["ok"]:
            logger.error("Database integrity check failed: %s", rows[:5])
            return {"status": "corrupt", "ok": False, "detail": "; ".join(map(str, rows[:5])), "backup": None}
        dest = None
        if backup:
            dest = config.backups_dir / f"db-{datetime.now():%Y%m%d-%H%M%S}-weekly" / path.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(dest) as target:
                source.backup(target)
    rotate_weekly(config)  # keep the newest 8 weekly backups (SPEC-032 R23)
    logger.info("Database health check ok backup=%s", dest)
    return {"status": "ok", "ok": True, "detail": "integrity_check ok", "backup": str(dest) if dest else None}

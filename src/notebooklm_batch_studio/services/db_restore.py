"""Put a database backup back in place safely (SPEC-034 R6, ISSUE found by the rollback drill).

The database runs in WAL mode, so copying a backup file over `app.db` is not enough: SQLite replays the
`app.db-wal` left next to it on top of the copy, and the restore silently keeps the newer data. This
module restores through SQLite's backup API instead (it writes through a connection, so WAL is handled),
after keeping a copy of the current database in `DATA_DIR/backups/db-<time>-before-restore/`.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from notebooklm_batch_studio.domain.exceptions import InvalidInputError

logger = logging.getLogger(__name__)


def _integrity_ok(path: Path) -> bool:
    """Whether a file is a readable, intact SQLite database.

    Args:
        path: File to check.

    Returns:
        True when `PRAGMA integrity_check` says ok.
    """
    try:
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as con:
            return bool(con.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    except sqlite3.DatabaseError:
        return False


def restore_database(db: Path, source: Path, backups_dir: Path) -> Path | None:
    """Replace the contents of `db` with `source`, keeping a copy of the current database first.

    Stop the web server and MCP before calling this.

    Args:
        db: Live database file.
        source: Backup file to restore (e.g. `DATA_DIR/backups/db-<time>/app.db`).
        backups_dir: Where the safety copy goes.

    Returns:
        Path of the safety copy of the old database (None when there was no database yet).

    Raises:
        InvalidInputError: When the backup is missing, damaged, or the same file as the database.
    """
    if not source.is_file() or not _integrity_ok(source):
        raise InvalidInputError(f"備份檔不存在或已損壞：{source}")
    if db.exists() and source.resolve() == db.resolve():
        raise InvalidInputError("備份檔就是目前的資料庫")
    safety = None
    if db.is_file():
        safety = backups_dir / f"db-{datetime.now():%Y%m%d-%H%M%S}-before-restore" / db.name
        safety.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db) as live, sqlite3.connect(safety) as copy:
            live.backup(copy)
    db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source) as src, sqlite3.connect(db) as dst:
        src.backup(dst)
    logger.info("Database restored from %s (previous copy: %s)", source, safety)
    return safety

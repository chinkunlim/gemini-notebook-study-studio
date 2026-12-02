#!/usr/bin/env python3
"""Rehearse "the update went wrong, go back" on throw-away data (SPEC-034 R6).

Steps, all in a temporary folder (the real database is never opened):
1. a database at the previous migration with one course in it (the "old version");
2. the pre-update backup, made the same way as `scripts/update.sh` (SQLite backup API);
3. the update: `alembic upgrade head`, then a bad change to the data;
4. the rollback: `db-restore` puts the backup back through SQLite's backup API (a plain file copy
   would be undone by the leftover `-wal` file — the drill found this);
5. check: the migration version and the data equal the old version's.

Usage:
    uv run python scripts/rollback_drill.py
"""

from __future__ import annotations

import logging
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


def alembic(args: list[str], db: Path) -> str:
    """Run alembic against a database file.

    Args:
        args: Alembic arguments.
        db: SQLite file.

    Returns:
        Standard output.
    """
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db}"}
    done = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout


def snapshot(db: Path) -> tuple[str, list[tuple[str, str]]]:
    """Migration version and course rows.

    Args:
        db: SQLite file.

    Returns:
        (alembic version, [(code, name)]).
    """
    with sqlite3.connect(db) as con:
        version = con.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        rows = con.execute("SELECT code, name FROM courses ORDER BY code").fetchall()
    return str(version), [(str(c), str(n)) for c, n in rows]


def _placeholder(sql_type: str) -> object:
    """A value that fits a column type.

    Args:
        sql_type: Declared SQLite type.

    Returns:
        Placeholder value.
    """
    kind = sql_type.upper()
    if "INT" in kind or "BOOL" in kind:
        return 0
    if "DATE" in kind or "TIME" in kind:
        return "2026-12-01 00:00:00"
    return "x"


def _insert_course(con: sqlite3.Connection) -> None:
    """Insert one course, filling every required column that has no default.

    Args:
        con: Open connection.
    """
    values: dict[str, object] = {"code": "115-1_CP90000", "name": "細胞生物學", "source_dir": "/tmp/x"}
    for _cid, name, sql_type, notnull, default, _pk in con.execute("PRAGMA table_info(courses)"):
        if notnull and default is None and name not in values:
            values[name] = _placeholder(str(sql_type))
    names = list(values)
    con.execute(
        f"INSERT INTO courses ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})",
        [values[n] for n in names],
    )


def previous_revision() -> str:
    """The revision just before head.

    Returns:
        Revision id.
    """
    sys.path.insert(0, str(ROOT))
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(Config(str(ROOT / "alembic.ini")))
    head = script.get_current_head()
    down = script.get_revision(head).down_revision
    return str(down if isinstance(down, str) else down[0])


def main() -> int:
    """Run the drill.

    Returns:
        0 when the rollback restored the old state, 1 otherwise.
    """
    with tempfile.TemporaryDirectory() as tmp:
        db, backup = Path(tmp) / "app.db", Path(tmp) / "backups" / "app.db"
        prev = previous_revision()
        alembic(["upgrade", prev], db)
        with sqlite3.connect(db) as con:
            _insert_course(con)
        before = snapshot(db)
        print(f"1. 舊版本：migration {before[0]}，課程 {len(before[1])} 門")
        backup.parent.mkdir()
        with sqlite3.connect(db) as src, sqlite3.connect(backup) as dst:
            src.backup(dst)
        print("2. 更新前備份完成")
        alembic(["upgrade", "head"], db)
        with sqlite3.connect(db) as con:
            con.execute("DELETE FROM courses")
        print(f"3. 更新到 {snapshot(db)[0]}，並模擬資料出錯（課程 {len(snapshot(db)[1])} 門）")
        sys.path.insert(0, str(ROOT / "src"))
        from notebooklm_batch_studio.services.db_restore import restore_database

        restore_database(db, backup, Path(tmp) / "backups")
        after = snapshot(db)
        print(f"4. 用備份回復：migration {after[0]}，課程 {len(after[1])} 門")
        ok = after == before
        print("✅ 回復後與更新前相同" if ok else f"❌ 回復後不同：{after} != {before}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

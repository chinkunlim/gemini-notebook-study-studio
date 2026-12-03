#!/usr/bin/env python3
"""Check database migrations without touching the real database (SPEC-032 R4).

Two runs, each on a throw-away SQLite file in a temporary folder:
1. an empty database upgraded from scratch to `head`, then `alembic check` (models match migrations);
2. a copy of the configured database (SQLite backup API, WAL-safe) upgraded to `head`, proving the
   pending migrations apply to real data.
The configured database is only read. Real upgrades go through `scripts/update.sh`, which backs up first.

Usage:
    uv run python scripts/db_migration_check.py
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


def _alembic(args: list[str], url: str) -> subprocess.CompletedProcess[str]:
    """Run an alembic command against `url`.

    Args:
        args: Alembic arguments.
        url: SQLAlchemy URL of the throw-away database.

    Returns:
        Finished process.
    """
    env = {**os.environ, "DATABASE_URL": url}
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args], cwd=ROOT, env=env, capture_output=True, text=True
    )


def _configured_sqlite() -> Path | None:
    """The configured SQLite file, read through the app config.

    Returns:
        Its path, or None for non-SQLite or missing databases.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from notebooklm_batch_studio.config.settings import load_config

    url = load_config().database_url
    path = Path(url.removeprefix("sqlite:///")) if url.startswith("sqlite:///") else None
    return path if path and path.is_file() else None


def main() -> int:
    """Run both checks.

    Returns:
        Exit code (0 when both pass).
    """
    with tempfile.TemporaryDirectory() as tmp:
        fresh = f"sqlite:///{Path(tmp) / 'fresh.db'}"
        for step in (["upgrade", "head"], ["check"]):
            done = _alembic(step, fresh)
            if done.returncode:
                print(f"❌ alembic {' '.join(step)} on an empty database failed:\n{done.stdout}{done.stderr}")
                return 1
        print("✅ migrations build the current schema from scratch (alembic check passed)")
        real = _configured_sqlite()
        if real is None:
            print("⚪ no configured SQLite database to try the migrations on")
            return 0
        copy = Path(tmp) / "copy.db"
        with sqlite3.connect(f"file:{real}?mode=ro", uri=True) as src, sqlite3.connect(copy) as dst:
            src.backup(dst)
        done = _alembic(["upgrade", "head"], f"sqlite:///{copy}")
        if done.returncode:
            print(f"❌ migrations failed on a copy of the configured database:\n{done.stdout}{done.stderr}")
            return 1
        print(
            f"✅ migrations apply to a copy of the configured database ({real.name}); the original was not changed"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

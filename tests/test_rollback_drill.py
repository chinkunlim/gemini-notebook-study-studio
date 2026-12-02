"""SPEC-034 R6 / S6: going back after a bad update works, and a plain file copy would not (WAL)."""

from __future__ import annotations

import logging
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.services.db_restore import restore_database

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


def _db(path: Path, rows: list[str]) -> None:
    """A WAL-mode database with one table.

    Args:
        path: File.
        rows: Values to insert.
    """
    with sqlite3.connect(path) as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE IF NOT EXISTS t (v TEXT)")
        con.executemany("INSERT INTO t VALUES (?)", [(r,) for r in rows])


class RollbackTest(unittest.TestCase):
    """SPEC-034 S6."""

    def test_restore_through_backup_api_survives_wal_and_keeps_a_copy(self) -> None:
        """With a -wal file next to the database, restore_database still gives the backup's data."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            live, backup = root / "app.db", root / "old.db"
            _db(backup, ["before"])
            _db(live, ["after", "more"])
            keep_open = sqlite3.connect(live)  # leaves app.db-wal in place, like a crashed server
            keep_open.execute("INSERT INTO t VALUES ('uncheckpointed')")
            keep_open.commit()
            safety = restore_database(live, backup, root / "backups")
            keep_open.close()
            with sqlite3.connect(live) as con:
                self.assertEqual([r[0] for r in con.execute("SELECT v FROM t")], ["before"])
            assert safety is not None
            with sqlite3.connect(safety) as con:
                self.assertEqual(con.execute("SELECT COUNT(*) FROM t").fetchone()[0], 3)
            with self.assertRaises(InvalidInputError):
                restore_database(live, root / "missing.db", root / "backups")

    def test_drill_script_passes(self) -> None:
        """scripts/rollback_drill.py: old version → backup → upgrade → bad change → restore → same."""
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "rollback_drill.py")],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=ROOT,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr[-1500:])
        self.assertIn("回復後與更新前相同", done.stdout)


if __name__ == "__main__":
    unittest.main()

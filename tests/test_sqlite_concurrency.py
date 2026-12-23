"""SPEC-031 R5 / S2: file databases use WAL and a busy timeout, so a second process waits for a writer."""

from __future__ import annotations

import logging
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path

from sqlalchemy import text

from notebooklm_batch_studio.adapters.db.session import create_db_engine

logger = logging.getLogger(__name__)


class SqliteConcurrencyTest(unittest.TestCase):
    """SPEC-031 S2."""

    def setUp(self) -> None:
        """Temporary database file."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "db" / "app.db"
        self.engine = create_db_engine(f"sqlite:///{self.path}")
        self.addCleanup(self.engine.dispose)

    def test_wal_and_busy_timeout_on_every_connection(self) -> None:
        """journal_mode is wal and busy_timeout is 5000 ms."""
        with self.engine.connect() as conn:
            self.assertEqual(conn.execute(text("PRAGMA journal_mode")).scalar(), "wal")
            self.assertEqual(conn.execute(text("PRAGMA busy_timeout")).scalar(), 5000)

    def test_writer_in_another_process_is_waited_for(self) -> None:
        """@spec SPEC-031 S2: a write blocked by another connection's lock succeeds once it is released."""
        with self.engine.begin() as conn:
            conn.execute(text("CREATE TABLE t (x INTEGER)"))
        other = sqlite3.connect(self.path, timeout=0, check_same_thread=False)
        other.execute("BEGIN IMMEDIATE")
        other.execute("INSERT INTO t VALUES (1)")
        threading.Timer(0.5, other.commit).start()
        started = time.monotonic()
        with self.engine.begin() as conn:
            conn.execute(text("INSERT INTO t VALUES (2)"))
        self.assertGreaterEqual(time.monotonic() - started, 0.4)
        with self.engine.connect() as conn:
            self.assertEqual(conn.execute(text("SELECT count(*) FROM t")).scalar(), 2)
        other.close()


if __name__ == "__main__":
    unittest.main()

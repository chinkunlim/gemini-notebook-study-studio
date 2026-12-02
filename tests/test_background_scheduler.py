"""SPEC-031 R25 / R13 / S12: one background scheduler runs periodic jobs; the weekly database
check runs once per 7 days even across restarts, checks integrity and makes a WAL-safe backup."""

from __future__ import annotations

import json
import logging
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.services.background_scheduler import BackgroundScheduler
from notebooklm_batch_studio.services.db_health import check_database

logger = logging.getLogger(__name__)

DAY = 86400.0


class SchedulerTest(unittest.TestCase):
    """SPEC-031 S12 (scheduler part)."""

    def setUp(self) -> None:
        """A state file in a temp folder and a fake clock."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / "scheduler.json"
        self.now = 1_000_000.0
        self.calls: list[str] = []

    def _scheduler(self) -> BackgroundScheduler:
        """Build a scheduler on the fake clock with two jobs.

        Returns:
            The scheduler.
        """
        sched = BackgroundScheduler(self.state, clock=lambda: self.now)
        sched.add("folder-sync", 60, lambda: self.calls.append("sync"))
        sched.add("db-health", 7 * DAY, lambda: self.calls.append("db"), persist=True)
        return sched

    def test_jobs_run_when_due(self) -> None:
        """Both run first; then only the job whose interval passed."""
        sched = self._scheduler()
        sched.run_due()
        self.assertEqual(self.calls, ["sync", "db"])
        self.now += 61
        sched.run_due()
        self.assertEqual(self.calls, ["sync", "db", "sync"])

    def test_weekly_job_survives_restart(self) -> None:
        """A restart a day later does not rerun the weekly job; eight days later it does."""
        self._scheduler().run_due()
        self.now += DAY
        self._scheduler().run_due()
        self.assertEqual(self.calls.count("db"), 1)
        self.now += 7 * DAY
        self._scheduler().run_due()
        self.assertEqual(self.calls.count("db"), 2)
        self.assertIn("db-health", json.loads(self.state.read_text(encoding="utf-8")))

    def test_failing_job_does_not_stop_others(self) -> None:
        """An exception is logged; the other job still runs."""
        sched = BackgroundScheduler(self.state, clock=lambda: self.now)
        sched.add("bad", 60, lambda: 1 / 0)
        sched.add("good", 60, lambda: self.calls.append("good"))
        sched.run_due()
        self.assertEqual(self.calls, ["good"])

    def test_thread_starts_and_stops(self) -> None:
        """start() runs jobs in a daemon thread; stop() ends it."""
        sched = BackgroundScheduler(self.state, tick=0.05)
        sched.add("sync", 0.05, lambda: self.calls.append("sync"))
        sched.start()
        time.sleep(0.3)
        sched.stop()
        self.assertGreaterEqual(len(self.calls), 2)


class DbHealthTest(unittest.TestCase):
    """SPEC-031 R13."""

    def test_integrity_ok_and_backup_includes_wal_writes(self) -> None:
        """integrity_check passes and the backup holds a row still sitting in the WAL file."""
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            cfg = AppConfig(data_dir=data, database_url=f"sqlite:///{data / 'db' / 'app.db'}")
            cfg.db_dir.mkdir(parents=True)
            con = sqlite3.connect(cfg.db_dir / "app.db")
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA wal_autocheckpoint=0")
            con.execute("CREATE TABLE t (x INTEGER)")
            con.execute("INSERT INTO t VALUES (42)")
            con.commit()
            result = check_database(cfg)
            con.close()
            self.assertTrue(result["ok"], result)
            backup = Path(result["backup"])
            self.assertTrue(backup.is_file())
            self.assertEqual(sqlite3.connect(backup).execute("SELECT x FROM t").fetchone()[0], 42)

    def test_non_sqlite_database_is_skipped(self) -> None:
        """Other databases report skipped instead of failing."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = AppConfig(data_dir=Path(tmp), database_url="postgresql+psycopg://u@127.0.0.1/db")
            self.assertEqual(check_database(cfg)["status"], "skipped")


if __name__ == "__main__":
    unittest.main()

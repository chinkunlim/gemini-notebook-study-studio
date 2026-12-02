"""SPEC-032 S14 / S15 / S16 / S25: UTC timestamps, weekly backup retention, encrypted backup export,
and disk usage of the data folder."""

from __future__ import annotations

import logging
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine, session_scope
from notebooklm_batch_studio.adapters.db.usage_models import FeatureUsageRecord
from notebooklm_batch_studio.config.settings import AppConfig

logger = logging.getLogger(__name__)


class UtcTest(unittest.TestCase):
    """SPEC-032 S14."""

    def test_naive_and_other_zones_come_back_as_utc(self) -> None:
        """A naive value is UTC; a +08:00 value is converted; both read back timezone-aware UTC."""
        with tempfile.TemporaryDirectory() as tmp:
            engine = create_db_engine(f"sqlite:///{Path(tmp) / 'a.db'}")
            Base.metadata.create_all(engine)
            taipei = datetime(2026, 12, 2, 20, 0, tzinfo=timezone(timedelta(hours=8)))
            with session_scope(engine) as s:
                s.add(
                    FeatureUsageRecord(
                        name="a", count=1, first_used_at=datetime(2026, 12, 2, 12, 0), last_used_at=taipei
                    )
                )
            with session_scope(engine) as s:
                row = s.scalars(select(FeatureUsageRecord)).one()
                self.assertEqual(row.first_used_at.tzinfo, timezone.utc)
                self.assertEqual(row.last_used_at, datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc))
            engine.dispose()


class BackupsTest(unittest.TestCase):
    """SPEC-032 S15 / S16 / R25."""

    def setUp(self) -> None:
        """Temp data folder with a small SQLite database."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data = Path(self.tmp.name) / "data"
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
        )
        self.cfg.db_dir.mkdir(parents=True)
        con = sqlite3.connect(self.cfg.db_dir / "app.db")
        con.execute("CREATE TABLE t (x INTEGER)")
        con.execute("INSERT INTO t VALUES (7)")
        con.commit()
        con.close()

    def test_ninth_weekly_backup_moves_the_oldest(self) -> None:
        """S15: with 9 weekly backups the oldest moves to deleted/backups/; other backups are untouched."""
        from notebooklm_batch_studio.services.backups import rotate_weekly

        root = self.cfg.backups_dir
        for day in range(1, 10):
            (root / f"db-202612{day:02d}-030000-weekly").mkdir(parents=True)
        (root / "db-20261101-000000").mkdir()
        moved = rotate_weekly(self.cfg)
        self.assertEqual(moved, ["db-20261201-030000-weekly"])
        self.assertTrue((self.cfg.deleted_dir / "backups" / "db-20261201-030000-weekly").is_dir())
        self.assertTrue((root / "db-20261101-000000").is_dir())

    def test_encrypted_export_needs_the_password(self) -> None:
        """S16: the file is not readable without the password; restore needs an empty folder."""
        from notebooklm_batch_studio.domain.exceptions import InvalidInputError
        from notebooklm_batch_studio.services.backup_export import export_backup, restore_backup

        out = export_backup(self.cfg, Path(self.tmp.name) / "export", "correct horse")
        self.assertNotIn(b"SQLite format", out.read_bytes())
        with self.assertRaises(InvalidInputError):
            restore_backup(out, "wrong password", Path(self.tmp.name) / "r1")
        names = restore_backup(out, "correct horse", Path(self.tmp.name) / "r2")
        self.assertIn("db/app.db", names)
        db = sqlite3.connect(Path(self.tmp.name) / "r2" / "db" / "app.db")
        self.assertEqual(db.execute("SELECT x FROM t").fetchone()[0], 7)
        db.close()
        with self.assertRaises(InvalidInputError):
            restore_backup(out, "correct horse", Path(self.tmp.name) / "r2")

    def test_export_refuses_icloud_and_short_passwords(self) -> None:
        """No writing into iCloud Drive (user rule); passwords need 8+ characters."""
        from notebooklm_batch_studio.domain.exceptions import InvalidInputError
        from notebooklm_batch_studio.services.backup_export import export_backup

        icloud = Path(self.tmp.name) / "Library" / "Mobile Documents" / "com~apple~CloudDocs"
        with self.assertRaises(InvalidInputError):
            export_backup(self.cfg, icloud, "long enough pw")
        with self.assertRaises(InvalidInputError):
            export_backup(self.cfg, Path(self.tmp.name) / "x", "short")

    def test_disk_usage_per_folder(self) -> None:
        """R25: the data care payload reports bytes per DATA_DIR folder."""
        from notebooklm_batch_studio.services.learning_data_actions import disk_usage

        usage = disk_usage(self.cfg)
        self.assertGreater(usage["db"], 0)
        self.assertEqual(usage["study"], 0)


if __name__ == "__main__":
    unittest.main()

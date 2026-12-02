"""SPEC-033 R8 / S7: a full restore drill — export with notes, restore into an empty folder, verify the
database, open the app on the restored database, and compare the notes."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.models import CourseRecord
from notebooklm_batch_studio.adapters.db.session import create_db_engine, make_session_factory
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.services.backup_export import (
    ExportOptions,
    export_backup,
    notes_folders,
    restore_backup,
    restore_steps,
    verify_restored,
)

logger = logging.getLogger(__name__)

PASSWORD = "correct horse battery"


def _config(root: Path) -> AppConfig:
    """Configuration on a temp folder.

    Args:
        root: Temp folder.

    Returns:
        AppConfig.
    """
    data = root / "data"
    cfg = AppConfig(
        app_env="test",
        log_to_file=False,
        data_dir=data,
        database_url=f"sqlite:///{data / 'db' / 'app.db'}",
        http_allowed_hosts=("testserver",),
    )
    cfg.ensure_data_dirs()
    return cfg


class RestoreDrillTest(unittest.TestCase):
    """SPEC-033 S7."""

    def setUp(self) -> None:
        """A database with one course and a notes folder with one note and one lecture PDF."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = _config(self.root)
        engine = create_db_engine(self.cfg.database_url)
        Base.metadata.create_all(engine)
        course = self.cfg.study_root_dir / "115-1" / "CP__90000-細胞生物學"
        (course / "02 Handouts").mkdir(parents=True)
        (course / "02 Handouts" / "Ch01.pdf").write_bytes(b"%PDF-1.4 lecture")
        self.note = course / "03 Notes" / "NotebookLM" / "01_膜" / "quiz.md"
        self.note.parent.mkdir(parents=True)
        self.note.write_text("# 測驗\n1. 細胞膜？", encoding="utf-8")
        with make_session_factory(engine)() as session:
            session.add(CourseRecord(code="115-1_CP90000", name="細胞生物學", source_dir=str(course)))
            session.commit()

    def test_export_restore_verify_and_open(self) -> None:
        """The restored database opens in the app with the course; the note is identical; no PDF."""
        backup = export_backup(self.cfg, self.root / "out", PASSWORD, ExportOptions(include_notes=True))
        target = self.root / "restored"
        names = restore_backup(backup, PASSWORD, target)
        self.assertFalse(any(n.endswith(".pdf") for n in names))
        info = verify_restored(target)
        self.assertEqual((info["integrity"], info["courses"], info["notes"]), ("ok", 1, 1))
        restored_note = target / "notes" / self.note.relative_to(self.cfg.study_root_dir)
        self.assertEqual(restored_note.read_text(encoding="utf-8"), self.note.read_text(encoding="utf-8"))
        moved = _config(self.root / "second-machine")
        moved = AppConfig(**{**moved.__dict__, "database_url": f"sqlite:///{target / 'db' / 'app.db'}"})
        client = TestClient(create_app(config=moved))
        codes = [c["code"] for c in client.get("/api/courses").json()]
        self.assertIn("115-1_CP90000", codes)
        steps = restore_steps(target, self.cfg)
        self.assertTrue(any("db-restore --from" in s for s in steps) and any("db-check" in s for s in steps))

    def test_without_notes_flag_only_database(self) -> None:
        """Notes are only packed when asked for; a restore without db/app.db fails verification."""
        self.assertEqual(len(notes_folders(self.cfg)), 1)
        backup = export_backup(self.cfg, self.root / "out", PASSWORD)
        target = self.root / "restored"
        self.assertEqual(restore_backup(backup, PASSWORD, target), ["db/app.db"])
        with self.assertRaises(InvalidInputError):
            verify_restored(self.root / "empty")


if __name__ == "__main__":
    unittest.main()

"""SPEC-041: manual selective sync of final 03 Notes .md files to Obsidian / iCloud."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine, make_session_factory
from notebooklm_batch_studio.adapters.db.study_repository import StudyRepository
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.study_service import StudyTrackerService
from tests.dummy_client import DummyStudioClient


class ObsidianSyncTest(unittest.IsolatedAsyncioTestCase):
    """Verify SPEC-041 S1–S4."""

    def setUp(self) -> None:
        """Create temp DATA_DIR, sample notes + PDF, target Obsidian dir, HTTP & MCP clients."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        data = root / "data"
        self.vault = root / "obsidian_vault"
        self.vault.mkdir(parents=True, exist_ok=True)
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
            obsidian_sync_dir=self.vault,
        )
        self.cfg.ensure_data_dirs()
        course_root = self.cfg.study_root_dir / "115-1" / "CP__91001-範例研究法"
        qa_dir = course_root / "03 Notes" / "QA_Notes"
        ns_dir = course_root / "03 Notes" / "NoteStudio"
        mat_dir = course_root / "01 Materials"
        qa_dir.mkdir(parents=True, exist_ok=True)
        ns_dir.mkdir(parents=True, exist_ok=True)
        mat_dir.mkdir(parents=True, exist_ok=True)
        (qa_dir / "note-1.md").write_text("# QA Note\nContent", encoding="utf-8")
        (ns_dir / "ch01.md").write_text("# Chapter 1", encoding="utf-8")
        (mat_dir / "raw.pdf").write_bytes(b"%PDF-1.4")

        engine = create_db_engine(self.cfg.database_url)
        Base.metadata.create_all(engine)
        self.session = make_session_factory(engine)()
        self.addCleanup(self.session.close)
        c_repo = CourseRepository(self.session)
        q_repo = QueueRepository(self.session)
        s_repo = StudyRepository(self.session)
        self.dummy = DummyStudioClient()
        svc = BatchStudioService(c_repo, q_repo, self.dummy, self.cfg)
        study = StudyTrackerService(s_repo, config=self.cfg)
        self.client = TestClient(create_app(config=self.cfg, service=svc, study_service=study))
        self.mcp = build_mcp_server(config=self.cfg, service=svc, study_service=study)

    def test_candidates_only_include_final_md_notes(self) -> None:
        """@spec SPEC-041 S1: candidates list only 03 Notes/*.md, never PDFs or DBs."""
        res = self.client.get("/api/obsidian/candidates")
        self.assertEqual(res.status_code, 200)
        items = res.json()["items"]
        rels = {item["rel_path"] for item in items}
        self.assertEqual(
            rels,
            {
                "115-1/CP__91001-範例研究法/03 Notes/QA_Notes/note-1.md",
                "115-1/CP__91001-範例研究法/03 Notes/NoteStudio/ch01.md",
            },
        )

    def test_selective_sync_path_safety_and_incremental_skip(self) -> None:
        """@spec SPEC-041 S2: only selected .md files copy, ../ is rejected, unchanged skips."""
        picked = "115-1/CP__91001-範例研究法/03 Notes/QA_Notes/note-1.md"
        res1 = self.client.post("/api/obsidian/sync", json={"rel_paths": [picked]})
        self.assertEqual(res1.status_code, 200)
        body1 = res1.json()
        self.assertTrue(body1["ok"])
        self.assertEqual(body1["copied_count"], 1)
        self.assertTrue((self.vault / picked).is_file())
        self.assertFalse((self.vault / "115-1/CP__91001-範例研究法/03 Notes/NoteStudio/ch01.md").exists())

        res2 = self.client.post("/api/obsidian/sync", json={"rel_paths": [picked]})
        self.assertEqual(res2.json()["skipped_count"], 1)

        bad = self.client.post("/api/obsidian/sync", json={"rel_paths": ["../../etc/passwd"]})
        self.assertEqual(bad.status_code, 400)

    async def test_permission_denied_reports_honestly_and_mcp_requires_confirm(self) -> None:
        """@spec SPEC-041 S3: PermissionError returns fallback_commands; MCP guards confirm."""
        picked = "115-1/CP__91001-範例研究法/03 Notes/QA_Notes/note-1.md"
        blocked = await self.mcp.call_tool(
            "sync_notes_to_obsidian", {"rel_paths": [picked], "confirm": False}
        )
        blocked_text = blocked.content[0].text if hasattr(blocked, "content") else blocked[0].text  # type: ignore[union-attr]
        self.assertIn("confirm=True", blocked_text)

        with mock.patch("shutil.copy2", side_effect=PermissionError("Operation not permitted")):
            res = self.client.post("/api/obsidian/sync", json={"rel_paths": [picked]})
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertFalse(body["ok"])
        self.assertTrue(body["permission_denied"])
        self.assertTrue(body["fallback_commands"])

    def test_obsidian_sync_ui_wired(self) -> None:
        """@spec SPEC-041 S4: static JS and HTML wire the Obsidian sync checklist."""
        static = (
            Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"
        )
        self.assertTrue((static / "studio-obsidian-sync.js").is_file())
        html_text = (static / "index.html").read_text(encoding="utf-8")
        self.assertIn("studio-obsidian-sync.js", html_text)
        self.assertIn("loadObsidianCandidates", html_text)


class ObsidianSyncSafetyTest(ObsidianSyncTest):
    """ISSUE-118: target folder allowlist and no overwrite of notes edited in Obsidian."""

    PICKED = "115-1/CP__91001-範例研究法/03 Notes/QA_Notes/note-1.md"

    def _source(self) -> Path:
        """Return the absolute source path of the picked note.

        Returns:
            Path of the picked note under `study_root_dir`.
        """
        return self.cfg.study_root_dir / self.PICKED

    def test_target_outside_configured_vault_is_rejected(self) -> None:
        """ISSUE-118: HTTP refuses a target_dir outside OBSIDIAN_SYNC_DIR; a sub-folder is allowed."""
        outside = Path(self.tmp.name) / "elsewhere"
        body = {"rel_paths": [self.PICKED], "target_dir": str(outside)}
        res = self.client.post("/api/obsidian/sync", json=body)
        self.assertEqual(res.status_code, 400)
        self.assertFalse(outside.exists())

        sub = self.vault / "Study"
        ok = self.client.post("/api/obsidian/sync", json={"rel_paths": [self.PICKED], "target_dir": str(sub)})
        self.assertEqual(ok.status_code, 200)
        self.assertTrue((sub / self.PICKED).is_file())

    async def test_mcp_target_outside_vault_is_rejected(self) -> None:
        """ISSUE-118: MCP refuses a target_dir outside OBSIDIAN_SYNC_DIR."""
        outside = Path(self.tmp.name) / "elsewhere"
        res = await self.mcp.call_tool(
            "sync_notes_to_obsidian",
            {"rel_paths": [self.PICKED], "target_dir": str(outside), "confirm": True},
        )
        text = res.content[0].text if hasattr(res, "content") else res[0].text  # type: ignore[union-attr]
        self.assertIn("error", text)
        self.assertFalse(outside.exists())

    def test_note_edited_in_obsidian_is_reported_not_overwritten(self) -> None:
        """ISSUE-118: a vault copy edited after the last sync is a conflict and is kept."""
        first = self.client.post("/api/obsidian/sync", json={"rel_paths": [self.PICKED]}).json()
        self.assertEqual(first["copied_count"], 1)
        vault_copy = self.vault / self.PICKED
        vault_copy.write_text("# QA Note\nMy own Obsidian edits, longer than before", encoding="utf-8")
        self._source().write_text("# QA Note\nRegenerated", encoding="utf-8")

        body = self.client.post("/api/obsidian/sync", json={"rel_paths": [self.PICKED]}).json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["copied_count"], 0)
        self.assertEqual(body["conflicts"], [self.PICKED])
        self.assertIn("My own Obsidian edits", vault_copy.read_text(encoding="utf-8"))

    def test_untouched_vault_copy_follows_source_update(self) -> None:
        """ISSUE-118: when only the source changed, the vault copy is updated."""
        self.client.post("/api/obsidian/sync", json={"rel_paths": [self.PICKED]})
        self._source().write_text("# QA Note\nRegenerated with more content", encoding="utf-8")
        body = self.client.post("/api/obsidian/sync", json={"rel_paths": [self.PICKED]}).json()
        self.assertEqual(body["copied_count"], 1)
        self.assertEqual(body["conflicts"], [])
        self.assertIn("Regenerated", (self.vault / self.PICKED).read_text(encoding="utf-8"))

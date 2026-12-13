"""SPEC-040: match and rank similar remote notebooks before creating a new one (HTTP, MCP, UI)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine, make_session_factory
from notebooklm_batch_studio.adapters.db.study_repository import StudyRepository
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.models import Course, Lecture
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from notebooklm_batch_studio.services.study_service import StudyTrackerService
from tests.dummy_client import DummyStudioClient


class _MatchDummyClient(DummyStudioClient):
    """Dummy client returning candidate remote notebooks and empty artifacts."""

    async def list_notebooks(self) -> list[dict[str, Any]]:
        """Return sample remote notebooks with varying similarity."""
        return [
            {"id": "nb-other", "title": "Unrelated Cooking Notes", "sources_count": 3},
            {"id": "nb-match", "title": "心理學研究法 CP30210", "sources_count": 5},
            {"id": "nb-partial", "title": "研究法筆記", "sources_count": 1},
        ]

    async def list_artifacts(self, notebook_id: str) -> list[dict[str, Any]]:
        """Return empty remote artifact list for sync check."""
        return []

    async def rename_notebook(self, notebook_id: str, title: str) -> None:
        """Record notebook rename calls."""
        self.renamed_calls = getattr(self, "renamed_calls", [])
        self.renamed_calls.append((notebook_id, title))


class RemoteNotebookMatchTest(unittest.IsolatedAsyncioTestCase):
    """Verify SPEC-040 S1, S2, and S3."""

    def setUp(self) -> None:
        """Create temporary DB, course without notebook_id, TestClient, and MCP server."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data = Path(self.tmp.name) / "data"
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
        )
        self.cfg.ensure_data_dirs()
        self.engine = create_db_engine(self.cfg.database_url)
        Base.metadata.create_all(self.engine)
        self.session = make_session_factory(self.engine)()
        self.addCleanup(self.session.close)
        c_repo = CourseRepository(self.session)
        q_repo = QueueRepository(self.session)
        s_repo = StudyRepository(self.session)
        c_repo.save_course(
            Course(
                code="115-1_CP30210",
                name="心理學研究法",
                source_dir=str(self.cfg.study_root_dir / "115-1" / "CP__30210-心理學研究法"),
                study_dir=str(self.cfg.study_root_dir / "115-1" / "CP__30210-心理學研究法"),
                term="115-1",
                course_no="CP30210",
                subject="心理學研究法",
                lectures=[Lecture(no=1, topic="Ch01", filename="Ch01.pdf", sha256="abc123")],
            )
        )
        self.dummy = _MatchDummyClient()
        self.service = BatchStudioService(c_repo, q_repo, self.dummy, self.cfg)
        self.study = StudyTrackerService(s_repo, config=self.cfg)
        self.app = create_app(config=self.cfg, service=self.service, study_service=self.study)
        self.client = TestClient(self.app)
        self.mcp = build_mcp_server(config=self.cfg, service=self.service, study_service=self.study)

    def test_rank_similar_notebooks_via_http(self) -> None:
        """@spec SPEC-040 S1: similar remote notebooks are ranked first with matched=True."""
        res = self.client.get("/api/courses/115-1_CP30210/remote-notebooks")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["course_code"], "115-1_CP30210")
        nbs = body["notebooks"]
        self.assertEqual(nbs[0]["id"], "nb-match")
        self.assertTrue(nbs[0]["matched"])
        self.assertFalse(nbs[-1]["matched"])

    async def test_link_notebook_and_sync_via_http_and_mcp(self) -> None:
        """@spec SPEC-040 S2: link_course_notebook updates notebook_id, syncs, and guards MCP."""
        # MCP read tool
        listed = await self.mcp.call_tool("find_similar_notebooks", {"course_code": "115-1_CP30210"})
        listed_text = listed.content[0].text if hasattr(listed, "content") else listed[0].text  # type: ignore[union-attr]
        parsed = json.loads(listed_text)
        self.assertEqual(parsed["notebooks"][0]["id"], "nb-match")

        # MCP write tool requires confirm=True
        blocked = await self.mcp.call_tool(
            "link_course_notebook",
            {"course_code": "115-1_CP30210", "notebook_id": "nb-match", "confirm": False},
        )
        blocked_text = blocked.content[0].text if hasattr(blocked, "content") else blocked[0].text  # type: ignore[union-attr]
        self.assertIn("confirm=True", blocked_text)

        # HTTP link + sync
        res = self.client.post(
            "/api/courses/115-1_CP30210/link-notebook",
            json={"notebook_id": "nb-match", "sync_artifacts": True},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["notebook_id"], "nb-match")
        self.assertEqual(data["renamed_to"], "[115-1_CP30210] 心理學研究法")
        self.assertEqual(self.dummy.renamed_calls, [("nb-match", "[115-1_CP30210] 心理學研究法")])
        self.assertIn("sync", data)
        course_res = self.client.get("/api/courses/115-1_CP30210").json()
        self.assertEqual(course_res["notebook_id"], "nb-match")

    def test_course_detail_ui_wires_remote_notebook_picker(self) -> None:
        """@spec SPEC-040 S3: course detail JS wires search & link remote notebook UI."""
        js_text = (
            Path(__file__).resolve().parents[1]
            / "src"
            / "notebooklm_batch_studio"
            / "entrypoints"
            / "static"
            / "studio-course-detail.js"
        ).read_text(encoding="utf-8")
        self.assertIn("loadCourseRemoteNotebooks", js_text)
        self.assertIn("linkCourseRemoteNotebook", js_text)

    def test_cjk_bigrams_match_shortened_notebook_title(self) -> None:
        """@spec SPEC-040 S1: shortened CJK notebook titles (e.g. '[115-1] 生涯諮商') rank first."""
        from notebooklm_batch_studio.services.remote_notebook_match import rank_similar_notebooks

        course = Course(
            code="115-1_CP31000",
            name="生涯諮商與實務",
            source_dir=".",
            term="115-1",
            course_no="CP31000",
            subject="生涯諮商與實務",
        )
        ranked = rank_similar_notebooks(
            [
                {"id": "a", "title": "114-1 認知心理學"},
                {"id": "b", "title": "[115-1] 生涯諮商"},
            ],
            course,
        )
        self.assertEqual(ranked[0]["id"], "b")
        self.assertTrue(ranked[0]["matched"])

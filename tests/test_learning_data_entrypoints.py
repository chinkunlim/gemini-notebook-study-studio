"""SPEC-031 S11: insights, usage, export, deleted/ retention and the database check have HTTP, MCP
and web entry points; permanent deletion needs confirmation."""

from __future__ import annotations

import io
import json
import logging
import tempfile
import unittest
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server

logger = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"


class LearningDataEntrypointsTest(unittest.TestCase):
    """SPEC-031 S11."""

    def setUp(self) -> None:
        """App and MCP server on a temp database."""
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
        self.cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(self.cfg.database_url))
        self.http = TestClient(create_app(config=self.cfg))
        self.tools = build_mcp_server(config=self.cfg)._tool_manager._tools  # type: ignore[attr-defined]

    def test_http_insights_usage_export(self) -> None:
        """Insights answer; usage is recorded (bad names dropped); the export is a zip of CSVs."""
        self.assertIn("streak_days", self.http.get("/api/insights").json())
        res = self.http.post("/api/usage", json={"counts": {"go": 2, "bad name!": 1, "view:studio": 1}})
        self.assertEqual(res.json(), {"recorded": 2})
        names = {f["name"] for f in self.http.get("/api/usage").json()["features"]}
        self.assertEqual(names, {"go", "view:studio"})
        export = self.http.get("/api/study/export.zip")
        with zipfile.ZipFile(io.BytesIO(export.content)) as zf:
            self.assertIn("quiz_attempts.csv", zf.namelist())

    def test_retention_and_db_check(self) -> None:
        """Retention lists nothing on a fresh folder; unconfirmed purge removes nothing; db check passes."""
        self.assertEqual(self.http.get("/api/data/deleted").json()["expired"], [])
        purge = self.http.post("/api/data/deleted/purge", json={"names": ["x"]}).json()
        self.assertEqual(purge["removed"], [])
        check = self.http.post("/api/system/db-check").json()
        self.assertTrue(check["ok"], check)
        self.assertTrue(Path(check["backup"]).is_file())

    def test_mcp_tools(self) -> None:
        """MCP has the same six tools; purge without confirm only warns."""
        for name in (
            "get_insights",
            "get_feature_usage",
            "export_learning_data",
            "list_expired_deleted",
            "purge_expired_deleted",
            "check_database",
        ):
            self.assertIn(name, self.tools)
        out = json.loads(self.tools["purge_expired_deleted"].fn(names=["x"]))
        self.assertFalse(out["confirmed"])
        self.assertIn("streak_days", json.loads(self.tools["get_insights"].fn()))

    def test_web_page_wires_the_same_routes(self) -> None:
        """學習紀錄 page calls the routes; the action dispatcher reports usage."""
        js = (STATIC / "studio-insights.js").read_text(encoding="utf-8")
        for route in (
            "/api/insights",
            "/api/usage",
            "/api/study/export.zip",
            "/api/data/deleted",
            "/api/system/db-check",
        ):
            self.assertIn(route, js)
        self.assertIn("/api/usage", (STATIC / "studio-usage.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()


class LearningGoalsTest(LearningDataEntrypointsTest):
    """SPEC-032 S17: goals are saved and progress is reported in API, MCP and the page."""

    def test_goals_and_progress(self) -> None:
        """Defaults 5 lectures / +15; saving changes them; bad values are refused."""
        self.assertEqual(
            self.http.get("/api/insights").json()["goals"], {"weekly_lectures": 5.0, "gain": 15.0}
        )
        res = self.http.put("/api/insights/goals", json={"weekly_lectures": 3})
        self.assertEqual(res.json()["goals"]["weekly_lectures"], 3.0)
        self.assertEqual(res.json()["progress"]["weekly_lectures"], 0)
        self.assertEqual(self.http.put("/api/insights/goals", json={"gain": 500}).status_code, 422)
        preview = json.loads(self.tools["set_learning_goals"].fn(gain=20))
        self.assertFalse(preview["confirmed"])  # MCP writes need confirm=True (RULE-CORE-013)
        out = json.loads(self.tools["set_learning_goals"].fn(gain=20, confirm=True))
        self.assertEqual(out["goals"]["gain"], 20.0)
        self.assertIn("saveLearningGoals", (STATIC / "studio-insights.js").read_text(encoding="utf-8"))

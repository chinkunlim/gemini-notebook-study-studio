"""SPEC-036 S5: the HTTP and MCP entry points export, list, preview and import — never without confirm,
and only files from the offered list."""

from __future__ import annotations

import json
import logging
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.migrate import upgrade_to_head
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server

logger = logging.getLogger(__name__)


class DataTransferApiTest(unittest.TestCase):
    """SPEC-036 S5."""

    def setUp(self) -> None:
        """A migrated, empty installation behind the web app."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name) / "data"
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("testserver",),
        )
        self.cfg.ensure_data_dirs()
        upgrade_to_head(self.cfg.database_url)
        self.client = TestClient(create_app(config=self.cfg))

    def test_http_export_list_download_preview_and_confirm(self) -> None:
        """Export lands in the list, downloads, previews as importable, and import needs confirm."""
        made = self.client.post("/api/data/export", json={}).json()
        listed = self.client.get("/api/data/exports").json()["exports"]
        self.assertEqual([e["path"] for e in listed], [str(Path(made["path"]).resolve())])
        name = Path(made["path"]).name
        self.assertEqual(self.client.get(f"/api/data/exports/{name}/download").status_code, 200)
        self.assertEqual(self.client.get("/api/data/exports/..%2Fdb%2Fapp.db/download").status_code, 404)
        preview = self.client.get("/api/data/import/preview", params={"path": made["path"]}).json()
        self.assertTrue(preview["compatible"])
        self.assertEqual((preview["courses"], preview["target_courses"]), (0, 0))
        res = self.client.post("/api/data/import", json={"path": made["path"]})
        self.assertEqual(res.status_code, 400)
        outside = self.client.get("/api/data/import/preview", params={"path": "/etc/hosts"})
        self.assertEqual(outside.status_code, 400)
        done = self.client.post("/api/data/import", json={"path": made["path"], "confirm": True})
        self.assertEqual(done.status_code, 200, done.text)
        self.assertEqual(done.json()["check"]["integrity"], "ok")

    def test_mcp_tools_need_confirm(self) -> None:
        """The MCP export and import tools only act with confirm=True."""
        mcp = build_mcp_server(config=self.cfg)
        tools = {t.name: t for t in mcp._tool_manager.list_tools()}
        for name in ("list_data_exports", "export_all_data", "preview_data_import", "import_all_data"):
            self.assertIn(name, tools)
        warn = json.loads(tools["export_all_data"].fn())
        self.assertFalse(warn.get("confirmed", False))
        made = json.loads(tools["export_all_data"].fn(confirm=True))
        self.assertTrue(made["confirmed"])
        self.assertEqual(len(json.loads(tools["list_data_exports"].fn())["exports"]), 1)
        self.assertFalse(json.loads(tools["import_all_data"].fn(path=made["path"])).get("confirmed", False))
        self.assertIn("error", json.loads(tools["preview_data_import"].fn(path="/etc/hosts")))


if __name__ == "__main__":
    unittest.main()

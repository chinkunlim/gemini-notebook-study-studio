"""SPEC-033 R6 / S5: literature HTTP routes (list, add, process, retry, refresh, reidentify, import,
unarchive, delete) on a temporary database with a fake job runner."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.literature.tracker import AlreadyRunningError
from notebooklm_batch_studio.entrypoints.api import create_app

logger = logging.getLogger(__name__)


class FakeJob:
    """Job record with a __dict__ like the real one."""

    def __init__(self, kind: str, keys: Any) -> None:
        """Keep fields.

        Args:
            kind: Job kind.
            keys: Keys asked for.
        """
        self.id, self.kind, self.keys = 1, kind, keys


class FakeRunner:
    """Records start() calls; `busy` makes it refuse like a running job."""

    def __init__(self) -> None:
        """Start idle."""
        self.started: list[tuple[str, Any]] = []
        self.busy = False

    def start(self, kind: str, opts: Any = None) -> FakeJob:
        """Record a start.

        Args:
            kind: Job kind.
            opts: Job options.

        Returns:
            Fake job.

        Raises:
            AlreadyRunningError: When busy.
        """
        if self.busy:
            raise AlreadyRunningError("另一個文獻工作正在執行")
        self.started.append((kind, opts))
        return FakeJob(kind, getattr(opts, "keys", None))

    def is_running(self) -> bool:
        """Never running.

        Returns:
            False.
        """
        return False

    def live_stage(self) -> tuple[str, str]:
        """No stage.

        Returns:
            Empty pair.
        """
        return "", ""


class NoResolver:
    """Offline WorkResolver that finds nothing (no Crossref / OpenAlex calls)."""

    def by_doi(self, doi: str) -> None:
        """Nothing.

        Args:
            doi: DOI.
        """

    def search(self, query: str, rows: int = 5) -> list[Any]:
        """Nothing.

        Args:
            query: Query.
            rows: Rows.

        Returns:
            Empty list.
        """
        return []


class LiteratureHttpTest(unittest.TestCase):
    """Literature routes answer with the right status codes and start the right jobs."""

    def setUp(self) -> None:
        """App on a temp database with the fake runner and an offline resolver."""
        patcher = mock.patch(
            "notebooklm_batch_studio.adapters.literature.factory.AdapterLiteratureRuntime.build_resolver",
            lambda self, stack: NoResolver(),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name) / "data"
        cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("testserver",),
        )
        cfg.ensure_data_dirs()
        Base.metadata.create_all(create_db_engine(cfg.database_url))
        app = create_app(config=cfg)
        self.runner = FakeRunner()
        app.state.literature_jobs = self.runner
        self.client = TestClient(app)
        res = self.client.post(
            "/api/literature/add", json={"text": "Smith, J. (2024). Memory. Journal, 1, 1-2."}
        )
        self.assertEqual(res.status_code, 200)
        self.key = res.json()["keys"][0]

    def test_process_retry_refresh_start_jobs(self) -> None:
        """Each action starts its job kind; unknown keys are 404; a busy runner is 409."""
        self.assertEqual(
            self.client.post("/api/literature/process", json={"identify_only": True}).status_code, 200
        )
        self.assertEqual(
            self.client.post("/api/literature/process", json={"interactive": True}).status_code, 200
        )
        self.assertEqual(self.client.post(f"/api/literature/{self.key}/retry", json={}).status_code, 200)
        self.assertEqual(self.client.post(f"/api/literature/{self.key}/refresh", json={}).status_code, 200)
        self.assertEqual([k for k, _ in self.runner.started], ["identify", "interactive", "retry", "refresh"])
        for action in ("retry", "refresh"):
            self.assertEqual(self.client.post(f"/api/literature/nope/{action}", json={}).status_code, 404)
        self.runner.busy = True
        for url in (
            "/api/literature/process",
            f"/api/literature/{self.key}/retry",
            f"/api/literature/{self.key}/refresh",
        ):
            self.assertEqual(self.client.post(url, json={}).status_code, 409, url)

    def test_list_reidentify_import_unarchive_delete(self) -> None:
        """List shows the item; reidentify works; import without a PDF fails cleanly; delete removes it."""
        listing = self.client.get("/api/literature").json()
        self.assertEqual([i["key"] for i in listing["items"]], [self.key])
        res = self.client.post(f"/api/literature/{self.key}/reidentify", json={"text": "A new title"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            self.client.post("/api/literature/nope/reidentify", json={"text": "x"}).status_code, 404
        )
        imp = self.client.post(f"/api/literature/{self.key}/import-to-course", json={})
        self.assertIn(imp.status_code, (400, 404, 409))
        self.assertIn(self.client.post("/api/literature/nope/unarchive").status_code, (400, 404, 409))
        key = self.client.get("/api/literature").json()["items"][0]["key"]  # reidentify may rename it
        self.assertEqual(self.client.delete(f"/api/literature/{key}").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/literature/{key}").status_code, 404)


if __name__ == "__main__":
    unittest.main()

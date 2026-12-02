"""SPEC-031 R10–R12: one error shape, Idempotency-Key replay, and a small OpenAPI for Open WebUI."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from fastapi import APIRouter
from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.http_conventions import STUDY_OPERATIONS

logger = logging.getLogger(__name__)


def _app_and_counter() -> tuple[TestClient, list[int], tempfile.TemporaryDirectory[str]]:
    """App on a temp database plus two test-only routes.

    Returns:
        Client, call counter of the counted route, and the temp dir (keep it alive).
    """
    tmp = tempfile.TemporaryDirectory()
    data = Path(tmp.name) / "data"
    cfg = AppConfig(
        app_env="test",
        log_to_file=False,
        data_dir=data,
        database_url=f"sqlite:///{data / 'db' / 'app.db'}",
        http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
    )
    cfg.db_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(create_db_engine(cfg.database_url))
    app = create_app(config=cfg)
    calls: list[int] = []
    router = APIRouter()

    @router.post("/api/_test/count")
    def count() -> dict[str, int]:
        """Count calls.

        Returns:
            Number of calls so far.
        """
        calls.append(1)
        return {"n": len(calls)}

    @router.get("/api/_test/boom")
    def boom() -> None:
        """Raise an unexpected error.

        Raises:
            RuntimeError: Always.
        """
        raise RuntimeError("secret internal detail")

    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False), calls, tmp


class ApiConventionsTest(unittest.TestCase):
    """SPEC-031 S4–S6."""

    def setUp(self) -> None:
        """Build the app."""
        self.client, self.calls, tmp = _app_and_counter()
        self.addCleanup(tmp.cleanup)

    def test_http_errors_have_detail_code_hint(self) -> None:
        """S4: a 404 keeps `detail` and adds `code` and `hint`."""
        body = self.client.get("/api/courses/NOPE").json()
        self.assertEqual(body["code"], "not_found")
        self.assertTrue(body["detail"])
        self.assertTrue(body["hint"])

    def test_validation_error_shape(self) -> None:
        """S4: a 422 has code validation_error and keeps the field list in detail."""
        res = self.client.post("/api/courses/preview")
        body = res.json()
        self.assertEqual(res.status_code, 422)
        self.assertEqual(body["code"], "validation_error")
        self.assertIsInstance(body["detail"], list)

    def test_unexpected_error_hides_internals(self) -> None:
        """S4: a 500 never shows the exception text."""
        res = self.client.get("/api/_test/boom")
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json()["code"], "internal_error")
        self.assertNotIn("secret internal detail", res.text)

    def test_idempotency_key_replays_first_result(self) -> None:
        """S5: the same key runs the handler once and returns the same body."""
        headers = {"Idempotency-Key": "abc-1"}
        first = self.client.post("/api/_test/count", headers=headers).json()
        second = self.client.post("/api/_test/count", headers=headers)
        self.assertEqual(second.json(), first)
        self.assertEqual(second.headers.get("idempotent-replay"), "true")
        self.assertEqual(len(self.calls), 1)
        self.client.post("/api/_test/count", headers={"Idempotency-Key": "abc-2"})
        self.client.post("/api/_test/count")
        self.assertEqual(len(self.calls), 3)

    def test_study_openapi_is_a_small_subset(self) -> None:
        """S6: only the learning queries, each also in the full API."""
        full = self.client.get("/openapi.json").json()
        small = self.client.get("/openapi-study.json").json()
        ops = {op["operationId"] for path in small["paths"].values() for op in path.values()}
        full_ops = {op["operationId"] for path in full["paths"].values() for op in path.values()}
        self.assertEqual(ops, set(STUDY_OPERATIONS))
        self.assertTrue(ops <= full_ops)
        self.assertLessEqual(len(ops), 16)


if __name__ == "__main__":
    unittest.main()

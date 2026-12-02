"""SPEC-032 S6 / S7: Idempotency-Key bound to the body and shared through the database; HTTP status
chosen from the error type, never from the message text."""

from __future__ import annotations

import logging
import re
import tempfile
import unittest
from pathlib import Path

from fastapi import APIRouter
from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import ConflictError, InvalidInputError, NotFoundError
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.http_conventions import status_for

logger = logging.getLogger(__name__)

SRC = Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio"


class IdempotencyTest(unittest.TestCase):
    """SPEC-032 S6."""

    def setUp(self) -> None:
        """Two app instances on one database file, each with a counted POST route."""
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
        self.cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(self.cfg.database_url))
        self.calls: list[int] = []
        self.first, self.second = self._client(), self._client()

    def _client(self) -> TestClient:
        """An app instance with `/api/_test/count`.

        Returns:
            Test client.
        """
        app = create_app(config=self.cfg)
        router = APIRouter()

        @router.post("/api/_test/count")
        def count(payload: dict[str, int]) -> dict[str, int]:
            """Count calls.

            Args:
                payload: Any JSON object.

            Returns:
                Number of calls so far.
            """
            self.calls.append(1)
            return {"n": len(self.calls)}

        app.include_router(router)
        return TestClient(app)

    def test_same_key_other_body_is_refused(self) -> None:
        """Same key, different body: 422 and the handler does not run again."""
        headers = {"Idempotency-Key": "k1"}
        self.assertEqual(self.first.post("/api/_test/count", headers=headers, json={"a": 1}).status_code, 200)
        res = self.first.post("/api/_test/count", headers=headers, json={"a": 2})
        self.assertEqual(res.status_code, 422)
        self.assertEqual(len(self.calls), 1)

    def test_replay_works_from_another_instance(self) -> None:
        """The second app instance replays the first answer from the database."""
        headers = {"Idempotency-Key": "k2"}
        first = self.first.post("/api/_test/count", headers=headers, json={"a": 1}).json()
        again = self.second.post("/api/_test/count", headers=headers, json={"a": 1})
        self.assertEqual(again.json(), first)
        self.assertEqual(again.headers.get("idempotent-replay"), "true")
        self.assertEqual(len(self.calls), 1)


class TypedErrorsTest(unittest.TestCase):
    """SPEC-032 S7."""

    def test_status_comes_from_the_type(self) -> None:
        """NotFound 404, Conflict 409, InvalidInput keeps the route's 400/422, ValueError the default."""
        self.assertEqual(status_for(NotFoundError("找不到")), 404)
        self.assertEqual(status_for(ConflictError("衝突"), 422), 409)
        self.assertEqual(status_for(InvalidInputError("不對"), 422), 422)
        self.assertEqual(status_for(InvalidInputError("不對"), 404), 400)
        self.assertEqual(status_for(ValueError("x"), 404), 404)

    def test_typed_errors_are_value_errors(self) -> None:
        """Old `except ValueError` blocks still catch them."""
        for cls in (NotFoundError, ConflictError, InvalidInputError):
            self.assertTrue(issubclass(cls, ValueError))

    def test_no_entry_point_matches_error_text(self) -> None:
        """No route decides a status code by searching the message."""
        pattern = re.compile(r"""in (msg|str\(exc\))|"not found" in|"找不到課程" in""")
        hits = [
            str(p)
            for p in (SRC / "entrypoints").rglob("*.py")
            if pattern.search(p.read_text(encoding="utf-8"))
        ]
        self.assertEqual(hits, [])

    def test_service_errors_are_chinese(self) -> None:
        """SPEC-032 R8: every message raised in services/ and domain/ has Chinese text."""
        english = []
        for p in [*(SRC / "services").rglob("*.py"), *(SRC / "domain").rglob("*.py")]:
            for line in p.read_text(encoding="utf-8").splitlines():
                m = re.search(
                    r"raise (ValueError|InvalidInputError|NotFoundError|ConflictError)\((f?[\"'].*)", line
                )
                if m and not re.search(r"[一-鿿]", m.group(2)):
                    english.append(f"{p.name}: {line.strip()[:80]}")
        self.assertEqual(english, [])


if __name__ == "__main__":
    unittest.main()

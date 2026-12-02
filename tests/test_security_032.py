"""SPEC-032 S1–S5: CSRF, validation errors, token redaction, request size, migration check isolation."""

from __future__ import annotations

import logging
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.logging_setup import RedactTokenFilter
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
EVIL = "https://evil.example"


def _client() -> tuple[TestClient, tempfile.TemporaryDirectory[str]]:
    """App on a temp database.

    Returns:
        Client and the temp dir (keep it alive).
    """
    tmp = tempfile.TemporaryDirectory()
    data = Path(tmp.name) / "data"
    cfg = AppConfig(
        app_env="test",
        log_to_file=False,
        data_dir=data,
        database_url=f"sqlite:///{data / 'db' / 'app.db'}",
        http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
        http_allowed_origins=("http://127.0.0.1:8768", "http://127.0.0.1:8080"),
    )
    cfg.ensure_data_dirs()
    cfg.db_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(create_db_engine(cfg.database_url))
    return TestClient(create_app(config=cfg), raise_server_exceptions=False), tmp


class CsrfTest(unittest.TestCase):
    """SPEC-032 S1."""

    def setUp(self) -> None:
        """Build the app."""
        self.client, tmp = _client()
        self.addCleanup(tmp.cleanup)

    def test_cross_site_form_post_is_refused_and_not_run(self) -> None:
        """A form post from another site gets 403 and the database check does not run."""
        res = self.client.post("/api/system/db-check", headers={"origin": EVIL}, data={"a": "1"})
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()["code"], "forbidden")
        backups = Path(self.client.app.state.config.backups_dir)  # type: ignore[attr-defined]
        self.assertFalse(backups.exists() and any(backups.iterdir()))

    def test_cross_site_fetch_metadata_is_refused(self) -> None:
        """Sec-Fetch-Site: cross-site without Origin is refused too."""
        res = self.client.post(
            "/api/usage", headers={"sec-fetch-site": "cross-site"}, json={"counts": {"go": 1}}
        )
        self.assertEqual(res.status_code, 403)

    def test_same_origin_allowed_origin_and_non_browser_clients_work(self) -> None:
        """The page itself, Open WebUI (allowed origin) and clients without Origin still work."""
        for headers in ({"origin": "http://testserver"}, {"origin": "http://127.0.0.1:8080"}, {}):
            res = self.client.post("/api/usage", headers=headers, json={"counts": {"go": 1}})
            self.assertEqual(res.status_code, 200, headers)
        self.assertEqual(self.client.get("/api/status", headers={"origin": EVIL}).status_code, 200)

    def test_null_origin_is_refused(self) -> None:
        """Origin: null (sandboxed frames, file pages) cannot change data."""
        res = self.client.post("/api/usage", headers={"origin": "null"}, json={"counts": {"go": 1}})
        self.assertEqual(res.status_code, 403)


class MalformedAndSizeTest(unittest.TestCase):
    """SPEC-032 S2 / S5."""

    def setUp(self) -> None:
        """Build the app."""
        self.client, tmp = _client()
        self.addCleanup(tmp.cleanup)

    def test_text_plain_body_is_422_not_500(self) -> None:
        """S2: a JSON endpoint given text/plain answers 422 with the shared error shape."""
        res = self.client.post(
            "/api/data/deleted/purge", headers={"content-type": "text/plain"}, content=b'{"names":["x"]}'
        )
        self.assertEqual(res.status_code, 422)
        self.assertEqual(res.json()["code"], "validation_error")

    def test_oversized_json_is_413(self) -> None:
        """S5: more than 2 MB of JSON is refused before it is read."""
        big = b'{"counts": {"go": 1}, "pad": "' + b"x" * (2 * 1024 * 1024 + 10) + b'"}'
        res = self.client.post("/api/usage", headers={"content-type": "application/json"}, content=big)
        self.assertEqual(res.status_code, 413)
        self.assertEqual(res.json()["code"], "payload_too_large")


class TokenRedactionTest(unittest.TestCase):
    """SPEC-032 S3."""

    def test_access_log_line_hides_token(self) -> None:
        """uvicorn's access record with ?token= is written as token=***."""
        record = logging.LogRecord(
            "uvicorn.access",
            logging.INFO,
            __file__,
            1,
            '%s - "%s %s HTTP/%s" %d',
            ("1.2.3.4:5", "GET", "/?token=s3cret&x=1", "1.1", 303),
            None,
        )
        self.assertTrue(RedactTokenFilter().filter(record))
        self.assertIn("token=***", record.getMessage())
        self.assertNotIn("s3cret", record.getMessage())

    def test_filter_installed_on_uvicorn_access_logger(self) -> None:
        """Creating the app puts the filter on uvicorn.access and uvicorn.error."""
        client, tmp = _client()
        self.addCleanup(tmp.cleanup)
        for name in ("uvicorn.access", "uvicorn.error"):
            self.assertTrue(
                any(isinstance(f, RedactTokenFilter) for f in logging.getLogger(name).filters), name
            )


class MigrationCheckIsolationTest(unittest.TestCase):
    """SPEC-032 S4."""

    def test_check_never_touches_the_configured_database(self) -> None:
        """scripts/db_migration_check.py migrates a copy; the configured file stays byte-identical."""
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real.db"
            con = sqlite3.connect(real)
            con.execute("CREATE TABLE marker (x INTEGER)")
            con.commit()
            con.close()
            before = (real.read_bytes(), real.stat().st_mtime_ns)
            env = {**os.environ, "DATABASE_URL": f"sqlite:///{real}"}
            done = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "db_migration_check.py")],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=ROOT,
                env=env,
            )
            self.assertEqual((real.read_bytes(), real.stat().st_mtime_ns), before)
        self.assertEqual(done.returncode, 0, done.stdout[-1500:] + done.stderr[-1500:])
        self.assertIn("copy of the configured database", done.stdout)


if __name__ == "__main__":
    unittest.main()

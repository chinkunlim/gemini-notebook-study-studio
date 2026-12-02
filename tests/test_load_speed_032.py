"""SPEC-032 S9: versioned static links are immutable, text answers are gzip-compressed, binaries and
range requests are not."""

from __future__ import annotations

import logging
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.http_gzip import wants_gzip

logger = logging.getLogger(__name__)


class LoadSpeedTest(unittest.TestCase):
    """SPEC-032 S9."""

    def setUp(self) -> None:
        """App on a temp database."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data = Path(self.tmp.name) / "data"
        cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
        )
        cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(cfg.database_url))
        self.client = TestClient(create_app(config=cfg))

    def test_page_links_carry_content_versions(self) -> None:
        """Every /static/ script and stylesheet link in the page has ?v=<12 hex>."""
        html = self.client.get("/").text
        links = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
        self.assertGreater(len(links), 10)
        self.assertEqual([u for u in links if not re.search(r"\?v=[0-9a-f]{12}$", u)], [])

    def test_scripts_are_bundled(self) -> None:
        """SPEC-033 S11: at most 5 script requests; the bundle holds every listed file and is cached."""
        html = self.client.get("/").text
        self.assertLessEqual(len(re.findall(r"<script\b", html)), 5)
        tag = re.search(r'<script src="(/static/bundle\.js\?v=[0-9a-f]{12})" data-files="([^"]+)"', html)
        assert tag is not None
        files = tag.group(2).split()
        self.assertGreater(len(files), 50)
        res = self.client.get(tag.group(1), headers={"accept-encoding": "gzip"})
        self.assertIn("immutable", res.headers["cache-control"])
        self.assertEqual(res.headers.get("content-encoding"), "gzip")
        self.assertIn("javascript", res.headers["content-type"])
        for name in (files[0], files[-1], "studio-literature.js"):
            self.assertIn(f"/*! ---- {name} ---- */", res.text)  # marker kept by the minifier (SPEC-036 R8)
        self.assertEqual(self.client.get("/static/bundle.js").headers["cache-control"], "no-cache")

    def test_versioned_files_are_immutable_and_gzipped(self) -> None:
        """A versioned script is cached for a year and compressed; an unversioned one is revalidated."""
        res = self.client.get("/static/studio-actions.js?v=abc", headers={"accept-encoding": "gzip"})
        self.assertIn("immutable", res.headers["cache-control"])
        self.assertEqual(res.headers.get("content-encoding"), "gzip")
        self.assertEqual(self.client.get("/static/studio-actions.js").headers["cache-control"], "no-cache")

    def test_binaries_and_ranges_are_not_compressed(self) -> None:
        """Downloads, PDFs, audio and range requests bypass gzip."""
        self.assertFalse(wants_gzip({"path": "/api/artifacts/C1/download/a.m4a", "headers": []}))
        self.assertFalse(wants_gzip({"path": "/api/courses/C1/lectures/1/source.pdf", "headers": []}))
        self.assertFalse(wants_gzip({"path": "/static/studio.css", "headers": [(b"range", b"bytes=0-")]}))
        self.assertTrue(wants_gzip({"path": "/api/courses", "headers": []}))


if __name__ == "__main__":
    unittest.main()

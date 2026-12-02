"""SPEC-036 S11: the study flow in WebKit (Safari's engine) on an iPhone-sized screen.

The user studies on an iPhone, so the main pages, the bottom bar and the quiz must work in WebKit with
no page errors. Skipped when WebKit is not installed (CI installs it).
"""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.browser_support import WEBKIT_SKIP_REASON, webkit_available
from tests.e2e import live_server
from tests.e2e.test_study_flow_e2e import _pdf, _seed

logger = logging.getLogger(__name__)


@unittest.skipUnless(webkit_available(), WEBKIT_SKIP_REASON)
class WebKitE2ETest(unittest.TestCase):
    """SPEC-036 S11."""

    @classmethod
    def setUpClass(cls) -> None:
        """A course with outputs on an isolated server."""
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        course = root / "BIO101 細胞生物學"
        course.mkdir()
        _pdf(course / "Ch01-Membranes.pdf", "Chapter 1 Membranes")
        _pdf(course / "Ch02-Energy.pdf", "Chapter 2 Energy")
        cls.cfg = live_server.isolated_config(root, live_server.free_port())
        _seed(cls.cfg, course)
        cls.server = live_server.start(cls.cfg)

    @classmethod
    def tearDownClass(cls) -> None:
        """Stop the server."""
        cls.server.stop()
        cls.tmp.cleanup()

    def test_iphone_pages_bar_and_quiz(self) -> None:
        """Every page opens from the bottom bar, the quiz shows questions, and nothing throws."""
        from playwright.sync_api import sync_playwright

        problems: list[str] = []
        with sync_playwright() as p:
            browser = p.webkit.launch(headless=True)
            context = browser.new_context(**p.devices["iPhone 14"])
            page: Any = context.new_page()
            page.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
            page.set_default_timeout(20000)
            page.goto(self.server.url + "/")
            page.wait_for_load_state("networkidle")
            for view in ("queue", "record", "review", "studio"):
                page.locator(f'.dock-btn[data-view="{view}"]').tap()
                page.locator(f"#view-{view}.on").wait_for(state="attached")
            page.locator('#view-studio [data-tool="quiz"]:visible').first.tap()
            page.locator(".q-title").first.wait_for(state="visible")
            questions = page.locator(".q-title").count()
            browser.close()
        self.assertEqual(problems, [])
        self.assertGreater(questions, 0)


if __name__ == "__main__":
    unittest.main()

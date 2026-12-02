"""SPEC-035 S2: a brand-new install (no courses, not signed in) in headless Chromium.

Every page must settle: no "…中…" loading text left behind, no console error, no page error, the quota
area says that Gemini Notebook is not signed in, and no personal name appears anywhere.
"""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.browser_support import SKIP_REASON, chromium_available
from tests.e2e import live_server

logger = logging.getLogger(__name__)

VIEWS = ("overview", "studio", "review", "queue", "record")
STUCK_JS = """() => [...document.querySelectorAll('.view.on .loading-line, .view.on .checkin-state')]
  .filter(el => el.offsetParent !== null && /中…/.test(el.textContent))
  .map(el => (el.id || el.className) + ': ' + el.textContent.trim())"""


@unittest.skipUnless(chromium_available(), SKIP_REASON)
class FirstRunE2ETest(unittest.TestCase):
    """SPEC-035 S2."""

    @classmethod
    def setUpClass(cls) -> None:
        """Empty isolated install."""
        cls.tmp = tempfile.TemporaryDirectory()
        cls.cfg = live_server.isolated_config(Path(cls.tmp.name), live_server.free_port())
        cls.server = live_server.start(cls.cfg)

    @classmethod
    def tearDownClass(cls) -> None:
        """Stop the server and remove the data."""
        cls.server.stop()
        cls.tmp.cleanup()

    def _wait_settled(self, page: Any) -> list[str]:
        """Wait up to 5 s for loading text on the current page to go away.

        Args:
            page: Playwright page.

        Returns:
            Loading texts still shown.
        """
        stuck: list[str] = []
        for _ in range(25):
            stuck = page.evaluate(STUCK_JS)
            if not stuck:
                return []
            page.wait_for_timeout(200)
        return stuck

    def test_every_page_settles_without_errors(self) -> None:
        """No stuck loading text, no console or page errors, a sign-in hint, and no personal name."""
        from playwright.sync_api import sync_playwright

        problems: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
            page.on("console", lambda m: problems.append(f"console: {m.text}") if m.type == "error" else None)
            page.goto(self.server.url + "/")
            page.wait_for_load_state("networkidle")
            for view in VIEWS:
                page.evaluate("v => go(v)", view)
                page.locator(f"#view-{view}.on").wait_for(state="attached")
                page.wait_for_load_state("networkidle")
                problems += [f"{view} stuck: {s}" for s in self._wait_settled(page)]
            page.evaluate("v => go(v)", "queue")
            page.get_by_text("尚未登入 Gemini Notebook").first.wait_for(state="attached")
            body = page.locator("body").inner_text()
            greeting = page.locator("#greet").inner_text()
            browser.close()
        self.assertEqual(problems, [])
        self.assertNotIn("LK", body)
        self.assertNotIn("，", greeting)  # no name in the greeting by default

    def test_usage_is_saved_when_the_tab_closes(self) -> None:
        """SPEC-036 S10: page switches counted before closing the tab reach the server (pagehide)."""
        import json
        import urllib.request

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(self.server.url + "/")
            page.wait_for_load_state("networkidle")
            page.click('.dock-btn[data-view="review"]')
            page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))")
            page.wait_for_timeout(800)
            browser.close()
        with urllib.request.urlopen(self.server.url + "/api/usage") as res:
            names = [f["name"] for f in json.loads(res.read())["features"]]
        self.assertIn("view:review", names)


if __name__ == "__main__":
    unittest.main()

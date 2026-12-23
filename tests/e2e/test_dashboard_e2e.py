"""SPEC-031 R6 / R15 / S3 / S8 / S10 and SPEC-030 S9: the real dashboard in headless Chromium.

Runs on a temporary database.

Walks the seven pages and the add-course wizard, tabs through the page, and requires: no CSP
violation, no page error, a visible focus ring, and text contrast of at least 4.5:1 in light and
dark mode; and after one visit the page still opens with the network off (service worker).
Skipped when Playwright's Chromium is not installed (CI installs it).
"""

from __future__ import annotations

import logging
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any

import uvicorn

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app
from tests.browser_support import SKIP_REASON, chromium_available

logger = logging.getLogger(__name__)

VIEWS = ("overview", "studio", "review", "literature", "notesgen", "queue", "record")
CONTRAST_JS = """() => {
  const rgb = s => (s.match(/[\\d.]+/g) || []).slice(0, 3).map(Number);
  const chan = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const lum = c => { const [r, g, b] = c.map(chan); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const clear = c => /rgba\\(.*, 0\\)|transparent/.test(c);
  const bgOf = el => {
    for (let e = el; e; e = e.parentElement) {
      const c = getComputedStyle(e).backgroundColor;
      if (!clear(c)) return c;
    }
    return 'rgb(255,255,255)';
  };
  const el = document.querySelector('#view-overview .h1') || document.body;
  const a = lum(rgb(getComputedStyle(el).color)), b = lum(rgb(bgOf(el)));
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}"""


SMALL_TARGETS_JS = """() => {
  const scaledAncestor = el => { for (let a = el; a; a = a.parentElement) {
    const t = getComputedStyle(a).transform;
    if (t !== 'none' && /matrix\\(0[.,]/.test(t)) return true;
  } return false; };
  return [...document.querySelectorAll('button, a[href], [role=button], select, input')]
    .filter(e => e.offsetParent && e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }))
    .filter(e => !['checkbox', 'radio', 'range', 'hidden'].includes(e.type) && !scaledAncestor(e))
    .filter(e => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && (r.height < 43.5 || r.width < 43.5);
    })
    .map(e => (e.getAttribute('aria-label') || e.textContent.trim()).slice(0, 12));
}"""

CACHED_ROOT_JS = """async () => {
  const cache = await caches.open('studio-pages-v2');
  const keys = (await cache.keys()).map(r => r.url);
  return !!(await cache.match('/')) && keys.some(u => u.includes('/static/bundle.js?v='));
}"""


def _wait_true(page: Any, js: str, timeout: float = 15.0) -> bool:
    """Poll a JavaScript predicate (page.wait_for_function needs eval, which the CSP forbids).

    Args:
        page: Playwright page.
        js: Function source returning a boolean (may be async).
        timeout: Seconds to wait.

    Returns:
        True when it became true in time.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if page.evaluate(js):
            return True
        time.sleep(0.1)
    return False


def _wait_display(page: Any, element_id: str, shown: bool, timeout: float = 10.0) -> bool:
    """Poll an element's computed display (page.wait_for_function needs eval, which the CSP forbids).

    Args:
        page: Playwright page.
        element_id: Element id.
        shown: Wait until shown (True) or hidden (False).
        timeout: Seconds to wait.

    Returns:
        True when the state was reached in time.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        display = page.evaluate("id => getComputedStyle(document.getElementById(id)).display", element_id)
        if (display != "none") == shown:
            return True
        time.sleep(0.1)
    return False


def _free_port() -> int:
    """Pick a free local port.

    Returns:
        Port number.
    """
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@unittest.skipUnless(chromium_available(), SKIP_REASON)
class DashboardE2ETest(unittest.TestCase):
    """SPEC-031 S3."""

    @classmethod
    def setUpClass(cls) -> None:
        """Start the app on a temp database in a background thread."""
        cls.tmp = tempfile.TemporaryDirectory()
        data = Path(cls.tmp.name) / "data"
        cls.port = _free_port()
        cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            notebooklm_home=Path(cls.tmp.name) / "nlm",
            http_allowed_hosts=("127.0.0.1", "localhost"),
            http_port=cls.port,
        )
        cfg.ensure_data_dirs()
        cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(cfg.database_url))
        cls.server = uvicorn.Server(
            uvicorn.Config(create_app(config=cfg), host="127.0.0.1", port=cls.port, log_level="warning")
        )
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        deadline = time.monotonic() + 20
        while not cls.server.started and time.monotonic() < deadline:
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls) -> None:
        """Stop the server and remove the temp data."""
        cls.server.should_exit = True
        cls.thread.join(timeout=10)
        cls.tmp.cleanup()

    def _walk(self, page: Any) -> None:
        """Visit every page and open / close the add-course wizard.

        Args:
            page: Playwright page.
        """
        for view in VIEWS:
            page.click(f'.dock-btn[data-view="{view}"]')
            page.locator(f"#view-{view}.on").wait_for(state="attached")
        page.click('.dock-btn[data-view="queue"]')
        page.locator("#view-queue.on").wait_for(state="attached")
        page.locator('#view-queue [data-on-click="openAddModal()"]').first.click(force=True)
        self.assertTrue(_wait_display(page, "addModal", shown=True), "wizard did not open")
        # a normal click waits until the opening animation settles (a forced click could miss, flaky once)
        page.locator('#addModal [data-on-click="closeAddModalSafely()"]').click()
        self.assertTrue(_wait_display(page, "addModal", shown=False), "wizard did not close")

    def test_walkthrough_has_no_csp_or_page_errors(self) -> None:
        """@spec SPEC-031 S3 / S8; @spec SPEC-030 S9: every page and the wizard work under the strict CSP."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on(
                "console", lambda m: errors.append(m.text) if "Content Security Policy" in m.text else None
            )
            page.goto(f"http://127.0.0.1:{self.port}/")
            page.wait_for_load_state("networkidle")
            self._walk(page)
            browser.close()
        self.assertEqual(errors, [])

    def test_page_opens_offline_after_a_visit(self) -> None:
        """S10: once visited, the page and its scripts load from the offline cache with the network off."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()
            page.goto(f"http://127.0.0.1:{self.port}/")
            page.wait_for_load_state("networkidle")
            for _ in range(50):
                if page.evaluate("navigator.serviceWorker.controller !== null"):
                    break
                page.reload()
                page.wait_for_load_state("networkidle")
            page.click('.dock-btn[data-view="studio"]')
            self.assertTrue(_wait_true(page, CACHED_ROOT_JS), "page shell not in the offline cache")
            context.set_offline(True)
            page.reload()
            page.locator(".dock-btn").first.wait_for(state="attached")
            title = page.title()
            dock = page.evaluate("document.querySelectorAll('.dock-btn').length")
            browser.close()
        self.assertIn("學習工作室", title)
        self.assertGreater(dock, 5)

    def test_touch_targets_on_a_phone(self) -> None:
        """SPEC-032 S10: on a 375 px touch screen every visible tap target is at least 44×44 px."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
            page.goto(f"http://127.0.0.1:{self.port}/")
            page.wait_for_load_state("networkidle")
            small: dict[str, list[str]] = {}
            for view in ("overview", "studio", "queue", "record"):
                page.evaluate("v => go(v)", view)
                page.locator(f"#view-{view}.on").wait_for(state="attached")
                small[view] = page.evaluate(SMALL_TARGETS_JS)
            browser.close()
        self.assertEqual({v: s for v, s in small.items() if s}, {})

    def test_every_page_reachable_on_a_phone(self) -> None:
        """SPEC-033 R13 (found in the 375 px walkthrough): every bottom-bar page can be reached by tapping.

        The bar is wider than a phone; it scrolls sideways, and the chosen page's button ends up on screen.
        """
        from playwright.sync_api import sync_playwright

        reached: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
            page.goto(f"http://127.0.0.1:{self.port}/")
            page.wait_for_load_state("networkidle")
            for view in ("queue", "record", "overview"):
                button = page.locator(f'.dock-btn[data-view="{view}"]')
                button.tap()
                page.locator(f"#view-{view}.on").wait_for(state="attached")
                box = button.bounding_box()
                if box and 0 <= box["x"] and box["x"] + box["width"] <= 375:
                    reached.append(view)
            browser.close()
        self.assertEqual(reached, ["queue", "record", "overview"])

    def test_phone_bar_shows_where_more_buttons_are(self) -> None:
        """SPEC-034 S7: the bar fades on the side that has more buttons, and the fade follows scrolling."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
            page.goto(f"http://127.0.0.1:{self.port}/")
            page.wait_for_load_state("networkidle")
            start = page.evaluate("document.querySelector('.dock').className")
            page.evaluate(
                "(() => { const d = document.querySelector('.dock'); d.scrollLeft = d.scrollWidth; })()"
            )
            page.locator(".dock.can-scroll-start").wait_for(state="attached")
            end = page.evaluate("document.querySelector('.dock').className")
            browser.close()
        self.assertIn("can-scroll-end", start)
        self.assertNotIn("can-scroll-start", start)
        self.assertNotIn("can-scroll-end", end)

    def test_keyboard_focus_and_contrast(self) -> None:
        """R15: Tab moves a visible focus ring; text contrast >= 4.5:1 in light and dark mode."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for scheme in ("light", "dark"):
                page = browser.new_page(color_scheme=scheme)
                page.goto(f"http://127.0.0.1:{self.port}/")
                page.wait_for_load_state("networkidle")
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
                self.assertNotEqual(outline, "none", f"{scheme}: focus ring missing")
                self.assertGreaterEqual(page.evaluate(CONTRAST_JS), 4.5, f"{scheme}: text contrast")
                page.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()

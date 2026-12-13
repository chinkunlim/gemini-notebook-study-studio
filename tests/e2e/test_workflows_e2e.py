"""SPEC-033 R7 / S6: more user flows in headless Chromium on isolated data.

- 加入課程精靈: browse to a course folder from the study shortcut, pick it, step through the wizard,
  confirm, then 啟動批次生成 and see finished outputs — with the offline DummyStudioClient.
- 文獻收集: add a reference with 僅辨識 (the resolver is offline) and see the row.
- 筆記生成: the page renders its controls.

Every page is checked for CSP violations and page errors; waits are for visible states only.
"""

from __future__ import annotations

import logging
import re
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest import mock

from reportlab.pdfgen import canvas

from tests.browser_support import SKIP_REASON, chromium_available
from tests.dummy_client import DummyStudioClient
from tests.e2e import live_server

logger = logging.getLogger(__name__)

TIMEOUT_MS = 20000


def _pdf(path: Path, title: str) -> None:
    """Write a one-page PDF.

    Args:
        path: Destination.
        title: Text on the page.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path))
    c.drawString(72, 720, title)
    c.save()


class _NoResolver:
    """Offline WorkResolver that finds nothing."""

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


def _offline_batch_context(self: Any, stack: ExitStack, need_browser: bool, interactive: bool) -> Any:
    """Literature batch context without HTTP client or browser.

    Args:
        self: Runtime.
        stack: Exit stack.
        need_browser: Ignored.
        interactive: Ignored.

    Returns:
        (client, browser, resolver).
    """
    return None, None, _NoResolver()


@unittest.skipUnless(chromium_available(), SKIP_REASON)
class WorkflowsE2ETest(unittest.TestCase):
    """SPEC-033 S6."""

    @classmethod
    def setUpClass(cls) -> None:
        """Isolated data with one course folder; offline Gemini Notebook and literature lookups."""
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.cfg = live_server.isolated_config(root, live_server.free_port())
        course = cls.cfg.study_root_dir / "115-1" / "BIO101 細胞生物學"
        _pdf(course / "02 Handouts" / "Ch01-Membranes.pdf", "Chapter 1 Membranes")
        _pdf(course / "02 Handouts" / "Ch02-Energy.pdf", "Chapter 2 Energy")
        cls.patches = [
            mock.patch(
                "notebooklm_batch_studio.entrypoints.composition.NotebookLMAdapter",
                lambda cfg: DummyStudioClient(),
            ),
            mock.patch(
                "notebooklm_batch_studio.adapters.literature.factory.AdapterLiteratureRuntime.open_batch_context",
                _offline_batch_context,
            ),
        ]
        for p in cls.patches:
            p.start()
        cls.server = live_server.start(cls.cfg)

    @classmethod
    def tearDownClass(cls) -> None:
        """Stop the server, undo patches, remove data."""
        cls.server.stop()
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()

    def _open(self, p: Any) -> tuple[Any, Any, list[str]]:
        """Open the dashboard and collect CSP violations and page errors.

        Args:
            p: Playwright instance.

        Returns:
            Browser, page and the problem list.
        """
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        problems: list[str] = []
        page.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
        page.on("console", lambda m: problems.append(m.text) if "Content Security Policy" in m.text else None)
        page.set_default_timeout(TIMEOUT_MS)
        page.goto(self.server.url + "/")
        page.wait_for_load_state("networkidle")
        return browser, page, problems

    def test_1_add_course_wizard_then_run_queue(self) -> None:
        """Pick the folder in the wizard, confirm, start the queue and see finished outputs."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser, page, problems = self._open(p)
            page.click('.dock-btn[data-view="queue"]')
            add = page.locator('#view-queue [data-on-click="openAddModal()"]:visible', has_text="加入課程")
            add.first.click()
            page.locator("#folderList .folder-open", has_text="學習資料庫").first.click()
            page.locator("#folderList .folder-open", has_text="115-1").first.click()
            page.locator("#folderList .folder-item", has_text="BIO101").locator(".folder-check").click()
            page.locator("#pickedFolders", has_text="BIO101").wait_for(state="visible")
            page.click("#wizardNext")  # no course number in the folder name: the wizard stops and asks
            page.locator(".toast, [role=status]", has_text="課號").first.wait_for(state="attached")
            page.locator("#addCourseNo:visible").wait_for(state="visible")
            page.fill("#addCourseNo", "BIO101")
            for _ in range(3):
                page.click("#wizardNext")
            page.locator("#btnConfirmAdd:enabled").wait_for(state="visible")
            page.click("#btnConfirmAdd")
            page.locator("#addModal").wait_for(state="hidden")
            page.locator("text=BIO101").first.wait_for(state="visible")
            start = page.locator("#btnStartQueue:visible")
            if start.count():  # the wizard's 自動開始 option may already have started the queue
                start.click()
            # the course row shows "done / total": wait until at least one output is finished
            done = page.locator("#view-queue .cr-meta", has_text=re.compile(r"^[1-9]\d* / \d+"))
            done.first.wait_for(state="visible", timeout=60000)
            browser.close()
        self.assertEqual(problems, [])
        outputs = list((self.cfg.study_root_dir / "115-1" / "BIO101 細胞生物學" / "03 Notes").rglob("*.*"))
        self.assertTrue(outputs, "the queue wrote no output files")

    def test_2_literature_identify_adds_row(self) -> None:
        """僅辨識 adds the pasted reference as a row (offline resolver), with no page error."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser, page, problems = self._open(p)
            page.click('.dock-btn[data-view="literature"]')
            page.fill("#litInputText", "Smith, J. (2024). Memory and sleep. Journal of Sleep, 1, 1-2.")
            page.click("#litIdentifyBtn")
            page.locator("#view-literature .lit-row").first.wait_for(state="visible")
            rows = page.locator("#view-literature .lit-row").count()
            browser.close()
        self.assertEqual(problems, [])
        self.assertGreaterEqual(rows, 1)

    def test_3_notes_page_renders(self) -> None:
        """筆記生成 shows its sign-in badge and generation controls without errors."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser, page, problems = self._open(p)
            page.click('.dock-btn[data-view="notesgen"]')
            page.locator("#view-notesgen.on #btnNoteGenStart").wait_for(state="visible")
            badge = page.locator("#ngGeminiAuthBadge").inner_text()
            page.locator("#ngGeminiAuthBadge:not(:has-text('檢查中'))").wait_for(state="attached")
            browser.close()
        self.assertEqual(problems, [])
        self.assertTrue(badge)


if __name__ == "__main__":
    unittest.main()

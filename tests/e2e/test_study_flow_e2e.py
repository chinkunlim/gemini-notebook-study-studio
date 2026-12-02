"""SPEC-032 R9 / S8: the study flow in headless Chromium on a course with real data.

A course with two real PDFs is registered on a temporary database, and a quiz, flashcards, a mind map
and a study guide are generated through the offline DummyStudioClient. The test then opens the page,
reads the lecture PDF, submits the quiz, and finds the wrong answers in 弱點複習 — waiting for visible
states, never for fixed delays — with no CSP violation and no page error.

Covers SPEC-010 (end-to-end user workflow).
"""

from __future__ import annotations

import asyncio
import logging
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any

import uvicorn
from reportlab.pdfgen import canvas

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine, session_scope
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.models import ArtifactType
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.services.orchestrator import BatchStudioService
from tests.browser_support import SKIP_REASON, chromium_available
from tests.dummy_client import DummyStudioClient

logger = logging.getLogger(__name__)

TIMEOUT_MS = 15000


def _pdf(path: Path, title: str) -> None:
    """Write a one-page PDF with real text (pdf.js renders it).

    Args:
        path: Destination.
        title: Text on the page.
    """
    c = canvas.Canvas(str(path))
    c.drawString(72, 720, title)
    c.drawString(72, 700, "Cell membranes control what enters and leaves the cell.")
    c.save()


def _free_port() -> int:
    """Pick a free local port.

    Returns:
        Port number.
    """
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _seed(cfg: AppConfig, course_dir: Path) -> str:
    """Register the course and generate lecture 1 outputs with the offline client.

    Args:
        cfg: Configuration of the temporary data folder.
        course_dir: Folder with the lecture PDFs.

    Returns:
        Course code.
    """
    engine = create_db_engine(cfg.database_url)
    Base.metadata.create_all(engine)
    with session_scope(engine) as session:
        courses, queue = CourseRepository(session), QueueRepository(session)
        service = BatchStudioService(courses, queue, DummyStudioClient(), cfg)
        service.add_course_folders([str(course_dir)], paused=True)
        code = courses.list_courses()[0].code
        kinds = {
            ArtifactType.QUIZ_1,
            ArtifactType.FLASHCARDS,
            ArtifactType.MIND_MAP,
            ArtifactType.STUDY_GUIDE,
        }
        # run the jobs the course registration already queued for lecture 1
        jobs = [
            j for j in queue.list_jobs(course_code=code) if j.lecture_no == 1 and j.artifact_type in kinds
        ]
        for job in jobs:
            out = asyncio.run(service.execute_job(job))
            queue.complete_job(job.id, output_file=out)
    return code


@unittest.skipUnless(chromium_available(), SKIP_REASON)
class StudyFlowE2ETest(unittest.TestCase):
    """SPEC-032 S8."""

    @classmethod
    def setUpClass(cls) -> None:
        """Seed a course and start the server."""
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        course_dir = root / "BIO101 細胞生物學"
        course_dir.mkdir()
        _pdf(course_dir / "Ch01-Membranes.pdf", "Chapter 1 Membranes")
        _pdf(course_dir / "Ch02-Energy.pdf", "Chapter 2 Energy")
        cls.port = _free_port()
        data = root / "data"
        cls.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            notebooklm_home=root / "nlm",
            http_allowed_hosts=("127.0.0.1", "localhost"),
            http_port=cls.port,
        )
        cls.cfg.ensure_data_dirs()
        cls.code = _seed(cls.cfg, course_dir)
        config = uvicorn.Config(
            create_app(config=cls.cfg), host="127.0.0.1", port=cls.port, log_level="warning"
        )
        cls.server = uvicorn.Server(config)
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        deadline = time.monotonic() + 20
        while not cls.server.started and time.monotonic() < deadline:
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls) -> None:
        """Stop the server and remove temp data."""
        cls.server.should_exit = True
        cls.thread.join(timeout=10)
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
        page.goto(f"http://127.0.0.1:{self.port}/")
        page.wait_for_load_state("networkidle")
        return browser, page, problems

    def test_read_quiz_and_review(self) -> None:
        """Reader shows the PDF, the quiz is submitted, and the mistakes appear in 弱點複習."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser, page, problems = self._open(p)
            page.click('.dock-btn[data-view="studio"]')
            page.locator('#view-studio [data-tool="notes"]:visible').first.click()
            page.locator(".textLayer span, .pdf-page canvas, canvas").first.wait_for(state="attached")
            page.locator('#view-studio [data-tool="quiz"]:visible').first.click()
            page.locator(".q-title").first.wait_for(state="visible")
            page.locator('[id^="choice-0-"]').first.click()
            page.locator('[data-on-click^="submitQuizAttempt"]:visible').first.click()
            page.get_by_text("只重做錯的").first.wait_for(state="visible")
            page.click('.dock-btn[data-view="review"]')
            page.locator("#view-review .mistake-q").first.wait_for(state="attached")
            mistakes = page.locator("#view-review .mistake-q").count()
            browser.close()
        self.assertEqual(problems, [])
        self.assertGreater(mistakes, 0)

    def test_text_contrast_everywhere(self) -> None:
        """SPEC-032 S11: no visible text below 4.5:1 (3:1 large) on five pages, light and dark."""
        from playwright.sync_api import sync_playwright

        js = (Path(__file__).parent / "contrast_failures.js").read_text(encoding="utf-8")
        js = js[js.index("() =>") :]
        failures: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for scheme in ("light", "dark"):
                page = browser.new_page(color_scheme=scheme)
                page.goto(f"http://127.0.0.1:{self.port}/")
                page.wait_for_load_state("networkidle")
                for view in ("overview", "studio", "review", "queue", "record"):
                    page.evaluate("v => go(v)", view)
                    page.locator(f"#view-{view}.on").wait_for(state="attached")
                    page.wait_for_load_state("networkidle")
                    failures += [f"{scheme}/{view}: {x}" for x in page.evaluate(js)]
                page.close()
            browser.close()
        self.assertEqual(failures, [])

    def test_mind_map_and_flashcards(self) -> None:
        """The mind map draws nodes in its frame and the flashcards tool shows a card."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser, page, problems = self._open(p)
            page.click('.dock-btn[data-view="studio"]')
            page.locator('#view-studio [data-tool="mindmap"]:visible').first.click()
            frame = page.frame_locator("iframe.report-frame, iframe[src*='/view/']").first
            frame.locator("#svg .node").first.wait_for(state="attached")
            page.locator('#view-studio [data-tool="flash"]:visible').first.click()
            page.locator(
                "#view-studio .flashcard, #view-studio .fc-card, #view-studio [data-card]"
            ).first.wait_for(state="attached")
            browser.close()
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()

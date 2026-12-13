"""SPEC-042: automatic textbook chapter splitting when onboarding new courses."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

import pypdf

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine, make_session_factory
from notebooklm_batch_studio.adapters.pdf_textbook import PypdfTextbookTools
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.textbook_sections import TEXTBOOK_MARKER
from notebooklm_batch_studio.services.orchestrator import BatchStudioService

logger = logging.getLogger(__name__)

OUTLINE = [
    (1, "Contents", 2),
    (2, "1 Introduction", 3),
    (2, "2 Methods", 5),
    (2, "3 Results", 7),
]


def _make_book(path: Path, pages: int = 8, outline: list[tuple[int, str, int]] | None = None) -> None:
    """Write a minimal PDF with optional bookmarks.

    Args:
        path: Output PDF path.
        pages: Total blank pages.
        outline: Optional `(level, title, 1-based page)` tuples.
    """
    writer = pypdf.PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    parents: dict[int, object] = {}
    for level, title, page in outline or []:
        parent = parents.get(level - 1) if level > 1 else None
        parents[level] = writer.add_outline_item(title, page - 1, parent=parent)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        writer.write(handle)


class _DummyClient:
    """Minimal async stub for NotebookLMClientProtocol in offline onboarding tests."""

    async def get_quota_status(self) -> dict[str, object]:
        """Return unavailable quota status.

        Returns:
            Status dict.
        """
        return {"status": "unavailable"}


class AutoSplitOnCourseAddTest(unittest.IsolatedAsyncioTestCase):
    """Verify SPEC-042 S1-S3 automatic textbook splitting during preview and add."""

    def _build_service(self, home: Path) -> tuple[AppConfig, BatchStudioService]:
        """Create an isolated config and BatchStudioService under `home`.

        Args:
            home: Temp root directory.

        Returns:
            Tuple of `(AppConfig, BatchStudioService)`.
        """
        cfg = AppConfig(data_dir=home / "data", log_to_file=False)
        cfg.ensure_data_dirs()
        engine = create_db_engine(cfg.database_url)
        Base.metadata.create_all(engine)
        sf = make_session_factory(engine)
        db = sf()
        self.addCleanup(db.close)
        self.addCleanup(engine.dispose)
        svc = BatchStudioService(
            course_repo=CourseRepository(db),
            queue_repo=QueueRepository(db),
            notebooklm_client=_DummyClient(),  # type: ignore[arg-type]
            config=cfg,
        )
        return cfg, svc

    async def test_s1_add_course_auto_splits_unsplit_materials_textbook(self) -> None:
        """@spec SPEC-042 S1: adding a course with only 01 Materials textbook auto-splits and enqueues."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            cfg, svc = self._build_service(home)
            course_dir = cfg.study_root_dir / "114-2" / "CP__20100 社會心理學"
            _make_book(course_dir / "01 Materials" / "Social Psychology.pdf", outline=OUTLINE)

            result = svc.add_course_folders(
                [str(course_dir)],
                profile="quiz-only",
                chapter_artifacts=["quiz_1"],
                paused=True,
                pdf_tools=PypdfTextbookTools(),
            )
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["code"], "114-2_CP20100")
            self.assertEqual(result[0]["lecture_count"], 3)
            self.assertGreater(result[0]["enqueued_jobs"], 0)
            split_dir = course_dir / "01 Materials" / "Social Psychology"
            self.assertTrue((split_dir / TEXTBOOK_MARKER).is_file())

    async def test_s2_preview_reflects_unsplit_chapters_without_writing_disk(self) -> None:
        """@spec SPEC-042 S2: preview estimates unsplit chapters read-only without creating files."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            cfg, svc = self._build_service(home)
            course_dir = cfg.study_root_dir / "114-2" / "CP__22200 生理心理學"
            _make_book(course_dir / "01 Materials" / "Biopsychology.pdf", outline=OUTLINE)

            previews = await svc.preview_course_folders(
                [str(course_dir)],
                chapter_artifacts=["quiz_1"],
                pdf_tools=PypdfTextbookTools(),
            )
            self.assertEqual(len(previews), 1)
            self.assertTrue(previews[0]["is_valid"])
            self.assertEqual(previews[0]["lecture_count"], 3)
            self.assertGreater(previews[0]["estimated_jobs"], 0)
            self.assertFalse((course_dir / "01 Materials" / "Biopsychology").exists())

    async def test_s3_existing_handouts_or_bookmarkless_pdf_are_safe(self) -> None:
        """@spec SPEC-042 S3: existing handouts skip auto-split; bookmarkless PDFs do not crash add."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            cfg, svc = self._build_service(home)

            c_handout = cfg.study_root_dir / "114-2" / "CP__10100 普通心理學"
            _make_book(c_handout / "02 Handouts" / "Ch01.pdf", pages=2)
            _make_book(c_handout / "01 Materials" / "ExtraBook.pdf", outline=OUTLINE)

            c_nobook = cfg.study_root_dir / "114-2" / "CP__10200 發展心理學"
            _make_book(c_nobook / "01 Materials" / "NoBookmarks.pdf", pages=4, outline=None)

            res = svc.add_course_folders(
                [str(c_handout), str(c_nobook)],
                profile="quiz-only",
                chapter_artifacts=["quiz_1"],
                paused=True,
                pdf_tools=PypdfTextbookTools(),
            )
            self.assertEqual(res[0]["lecture_count"], 1)
            self.assertFalse((c_handout / "01 Materials" / "ExtraBook").exists())
            self.assertEqual(res[1]["lecture_count"], 0)

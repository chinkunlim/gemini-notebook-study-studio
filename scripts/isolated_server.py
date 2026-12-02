#!/usr/bin/env python3
"""Start the web app on 127.0.0.1:8770 with throw-away data for UI checks (PROJECT_RULES 實機驗收).

Never touches the real DATA_DIR: everything lives in a temporary folder that is deleted on exit. One
course (BIO101, two lecture PDFs) is registered and its first lecture's quiz, flashcards, mind map and
study guide are generated with the offline DummyStudioClient, so every page has content. Gemini Notebook
is replaced by the same offline client; the queue does not start by itself.

Usage:
    uv run python scripts/isolated_server.py            # port 8770
    uv run python scripts/isolated_server.py --port 8772
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

logger = logging.getLogger(__name__)


def _seed(cfg: object, course_dir: Path) -> None:
    """Register the course and generate lecture 1 outputs offline.

    Args:
        cfg: AppConfig of the temporary folder.
        course_dir: Course folder with lecture PDFs.
    """
    from notebooklm_batch_studio.adapters.db.repository import CourseRepository, QueueRepository
    from notebooklm_batch_studio.adapters.db.session import create_db_engine, session_scope
    from notebooklm_batch_studio.domain.models import ArtifactType
    from notebooklm_batch_studio.services.orchestrator import BatchStudioService
    from tests.dummy_client import DummyStudioClient

    kinds = {ArtifactType.QUIZ_1, ArtifactType.FLASHCARDS, ArtifactType.MIND_MAP, ArtifactType.STUDY_GUIDE}
    with session_scope(create_db_engine(cfg.database_url)) as session:  # type: ignore[attr-defined]
        courses, queue = CourseRepository(session), QueueRepository(session)
        service = BatchStudioService(courses, queue, DummyStudioClient(), cfg)  # type: ignore[arg-type]
        service.add_course_folders([str(course_dir)], paused=True)
        code = courses.list_courses()[0].code
        for job in queue.list_jobs(course_code=code):
            if job.lecture_no == 1 and job.artifact_type in kinds:
                queue.complete_job(job.id, output_file=asyncio.run(service.execute_job(job)))


def main() -> int:
    """Seed and serve until Ctrl+C.

    Returns:
        Exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    from reportlab.pdfgen import canvas

    from tests.dummy_client import DummyStudioClient
    from tests.e2e import live_server

    with tempfile.TemporaryDirectory() as tmp:
        cfg = live_server.isolated_config(Path(tmp), args.port)
        course = cfg.study_root_dir / "115-1" / "BIO__101-細胞生物學" / "02 Handouts"
        course.mkdir(parents=True)
        for name, title in (("Ch01-Membranes.pdf", "Chapter 1 Membranes"), ("Ch02-Energy.pdf", "Chapter 2")):
            c = canvas.Canvas(str(course / name))
            c.drawString(72, 720, title)
            c.save()
        with mock.patch(
            "notebooklm_batch_studio.entrypoints.composition.NotebookLMAdapter",
            lambda _cfg: DummyStudioClient(),
        ):
            _seed(cfg, course.parent)
            server = live_server.start(cfg)
            print(f"isolated server on {server.url} (data in {tmp}, deleted on exit)", flush=True)
            try:
                server.thread.join()
            except KeyboardInterrupt:
                server.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Run one Comic job: Studio RPC creation -> wait until done -> PDF download (SPEC-046)."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from notebooklm_batch_studio.domain.comic import (
    STATUS_DONE,
    STATUS_GENERATING,
    ComicClientProtocol,
    ComicRow,
)
from notebooklm_batch_studio.domain.models import ArtifactJob, Course
from notebooklm_batch_studio.domain.naming import versioned_name
from notebooklm_batch_studio.services.quiz_runner import JobTarget, ProcessResult

logger = logging.getLogger(__name__)

FINISH_SECONDS = 1800
POLL_SECONDS = 20
LECTURE_FILE = "comic.pdf"
COURSE_FILE = "course_comic.pdf"


def _comic_prompt(course: Course, job: ArtifactJob) -> str:
    """Build the comic description prompt for a lecture or whole course.

    Args:
        course: Course entity.
        job: Comic artifact job.

    Returns:
        Prompt string passed to NotebookLM Studio Comics.
    """
    lecture = next((lec for lec in course.lectures if lec.no == job.lecture_no), None)
    if lecture is not None:
        base = (
            f"Create a clear, engaging educational comic explaining the key concepts of "
            f"{lecture.topic} ({course.name})."
        )
    else:
        base = f"Create a comprehensive educational comic synthesizing the key concepts of {course.name}."
    if job.custom_prompt and job.custom_prompt.strip():
        return f"{base}\n{job.custom_prompt.strip()}"
    return base


class ComicRunner:
    """Produce comic PDFs through a `ComicClientProtocol`."""

    def __init__(
        self,
        client: ComicClientProtocol,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        """Store the client and clock used for polling.

        Args:
            client: Gemini Notebook adapter implementing the comic protocol.
            clock: Monotonic clock in seconds.
            sleep: Async sleep callable.
        """
        self.client = client
        self.clock = clock
        self.sleep = sleep

    async def process(self, job: ArtifactJob, course: Course, target: JobTarget) -> ProcessResult:
        """Generate and download one comic PDF.

        Args:
            job: Comic job (`comic` or `course_comic`).
            course: Course the job belongs to.
            target: Notebook, ticked sources, and output folder.

        Returns:
            Saved PDF path and the Studio id of the comic.
        """
        opts = course.generation_options
        prompt = _comic_prompt(course, job)
        name = LECTURE_FILE if job.lecture_no is not None else COURSE_FILE
        out_file = target.out_dir / versioned_name(name, job.version)
        sub_comics = getattr(self.client, "comics", None)
        comics = (
            sub_comics
            if sub_comics is not None and type(sub_comics).__module__.startswith("notebooklm_batch_studio.")
            else self.client
        )
        comic_id = await comics.generate_comic(
            target.nb_id,
            prompt,
            target.source_ids,
            language=course.language,
            style=opts.comic_style,
            comic_format=opts.comic_format,
            length=opts.comic_length,
        )
        logger.info("comic requested job=%s comic_id=%s", job.id, comic_id)
        comic = await self._wait_until_done(comics, target.nb_id, comic_id)
        Path(target.out_dir).mkdir(parents=True, exist_ok=True)
        await comics.download_comic(comic, str(out_file))
        logger.info("comic saved job=%s comic=%s path=%s", job.id, comic.id, out_file)
        return str(out_file), [comic.id]

    async def _wait_until_done(self, comics: ComicClientProtocol, nb_id: str, comic_id: str) -> ComicRow:
        """Poll Studio until the comic is finished.

        Args:
            comics: Comic client protocol.
            nb_id: Notebook identifier.
            comic_id: Studio id of the new comic.

        Returns:
            Finished ComicRow with a download URL.

        Raises:
            RuntimeError: When generation fails or times out.
        """
        deadline = self.clock() + FINISH_SECONDS
        while True:
            row = next((r for r in await comics.list_comic_rows(nb_id) if r.id == comic_id), None)
            if row is not None and row.status == STATUS_DONE and row.download_url:
                return row
            if row is not None and row.status not in (STATUS_GENERATING, STATUS_DONE):
                raise RuntimeError(f"Gemini Notebook 漫畫生成失敗（status={row.status}）")
            if self.clock() >= deadline:
                raise RuntimeError("Gemini Notebook 漫畫生成超過 30 分鐘仍未完成")
            await self.sleep(POLL_SECONDS)

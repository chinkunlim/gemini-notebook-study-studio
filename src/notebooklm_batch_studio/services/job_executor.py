"""Single-job execution helper: resolves job target and runs one artifact job."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.models import ArtifactJob, Course
from notebooklm_batch_studio.domain.repositories import (
    CourseRepositoryProtocol,
    NotebookLMClientProtocol,
)
from notebooklm_batch_studio.domain.study_hierarchy import resolve_course_output_root
from notebooklm_batch_studio.services.artifact_runner import ArtifactRunner, JobTarget
from notebooklm_batch_studio.services.course_settings import apply_job_settings
from notebooklm_batch_studio.services.quota_planner import ensure_quota_for

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from notebooklm_batch_studio.services.worker_pool import QueueSessionProvider

logger = logging.getLogger(__name__)


class JobExecutor:
    """Executes one claimed ArtifactJob from quota check through artifact ID persistence."""

    def __init__(
        self,
        course_repo: CourseRepositoryProtocol,
        notebooklm_client: NotebookLMClientProtocol,
        config: AppConfig,
        runner: ArtifactRunner,
        queue_provider: QueueSessionProvider,
        setup_notebook_fn: Callable[[str], Awaitable[Course]],
    ) -> None:
        """Initialize the job executor.

        Args:
            course_repo: Course repository.
            notebooklm_client: Gemini Notebook client protocol.
            config: Application configuration.
            runner: Artifact runner.
            queue_provider: Context-manager factory yielding a queue repository.
            setup_notebook_fn: Async callback ensuring notebook and sources are ready.
        """
        self.course_repo = course_repo
        self.notebooklm_client = notebooklm_client
        self.config = config
        self.runner = runner
        self.queue_provider = queue_provider
        self._setup_notebook = setup_notebook_fn

    def resolve_job_target(
        self, job: ArtifactJob, course: Course, nb_id: str
    ) -> tuple[ArtifactJob, Course, JobTarget]:
        """Apply job overrides and resolve source ids and output directory.

        Args:
            job: Claimed artifact job entity.
            course: Associated domain Course entity.
            nb_id: Resolved Gemini Notebook identifier.

        Returns:
            Tuple of `(configured_job, narrowed_course, JobTarget)`.
        """
        run_job, run_course = apply_job_settings(job, course)  # SPEC-006 (may narrow lectures)
        course_out_root = resolve_course_output_root(
            self.config.courses_output_dir, course.code, course.study_dir
        )
        if job.lecture_no is not None:
            lec = next((item for item in course.lectures if item.no == job.lecture_no), None)
            source_ids = [lec.source_id] if (lec and lec.source_id) else []
            out_dir = course_out_root / f"{job.lecture_no:02d}_{lec.topic if lec else 'lecture'}"
        else:
            source_ids = [item.source_id for item in run_course.lectures if item.source_id]
            out_dir = course_out_root / "_course_synthesis"

        out_dir.mkdir(parents=True, exist_ok=True)
        return run_job, run_course, JobTarget(nb_id=nb_id, source_ids=source_ids, out_dir=out_dir)

    async def execute_job(self, job: ArtifactJob) -> str:
        """Process a single artifact generation task from the queue.

        Args:
            job: The claimed ArtifactJob entity.

        Returns:
            Output file path or review folder path upon completion.

        Raises:
            CourseNotFoundError: When the job's course is missing.
        """
        course = self.course_repo.get_course(job.course_code)
        if course is None:
            raise CourseNotFoundError(f"Course {job.course_code} not found")
        await ensure_quota_for(self.notebooklm_client, job.artifact_type)
        if not course.notebook_id or any(
            not lec.source_id or lec.upload_status == "failed" for lec in course.lectures
        ):
            logger.info("Initializing Gemini Notebook notebook and sources for course %s", course.code)
            course = await self._setup_notebook(course.code)

        nb_id = course.notebook_id
        if not nb_id:
            raise RuntimeError(f"Course {job.course_code} lacks Gemini Notebook notebook_id")

        run_job, run_course, target = self.resolve_job_target(job, course, nb_id)
        path, artifact_ids = await self.runner.process_job_with_ids(run_job, run_course, target)
        with self.queue_provider() as repo:
            repo.record_artifact_ids(job.id, artifact_ids)  # Refs: ADR-005
        return path

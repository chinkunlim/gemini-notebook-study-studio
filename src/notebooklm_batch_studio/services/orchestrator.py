"""Batch orchestrator: coordinates course scanning, task enqueuing, and execution.

Integrates CourseRepository, QueueRepository, Gemini Notebook client, artifact converters,
and the parallel WorkerPool to provide an end-to-end processing pipeline.
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.models import (
    ArtifactJob,
    Course,
    ProfileName,
)
from notebooklm_batch_studio.domain.repositories import (
    CourseRepositoryProtocol,
    NotebookLMClientProtocol,
    OllamaClientProtocol,
    QueueRepositoryProtocol,
)
from notebooklm_batch_studio.services.artifact_runner import ArtifactRunner
from notebooklm_batch_studio.services.course_onboarding import CourseOnboarding
from notebooklm_batch_studio.services.course_queries import CourseQueryHelper
from notebooklm_batch_studio.services.course_settings import CourseSettingsService
from notebooklm_batch_studio.services.job_executor import JobExecutor
from notebooklm_batch_studio.services.queue_control import QueueControl
from notebooklm_batch_studio.services.remote_course_ops import RemoteCourseOps
from notebooklm_batch_studio.services.source_manager import CourseSourceManager
from notebooklm_batch_studio.services.worker_pool import (
    CourseCompleteHook,
    QueueSessionProvider,
    WorkerPool,
    generate_jobs_for_course,
)

logger = logging.getLogger(__name__)


class BatchStudioService:
    """Core domain service for orchestrating course batch operations."""

    def __init__(
        self,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
        *args: Any,
        **options: Any,
    ) -> None:
        """Initialize the batch studio service.

        Args:
            course_repo: Repository for course and lecture persistence.
            queue_repo: Repository for task queue state.
            *args: Optional positional `notebooklm_client` and `config`.
            **options: Optional `notebooklm_client`, `config`, `queue_provider`, and `ollama_client`.
        """
        notebooklm_client: NotebookLMClientProtocol = (
            args[0] if len(args) >= 1 else options["notebooklm_client"]
        )
        raw_config: AppConfig = args[1] if len(args) >= 2 else options["config"]
        queue_provider: QueueSessionProvider | None = options.get("queue_provider")
        ollama_client: OllamaClientProtocol | None = options.get("ollama_client")

        self.course_repo = course_repo
        self.queue_repo = queue_repo
        self.notebooklm_client = notebooklm_client
        self.config = raw_config
        self.runner = ArtifactRunner(self.notebooklm_client, self.config)
        self.queue_provider: QueueSessionProvider = queue_provider or self._default_queue_provider
        self._init_helpers(ollama_client)

    def _init_helpers(self, ollama_client: OllamaClientProtocol | None = None) -> None:
        """Instantiate composed domain service helpers.

        Args:
            ollama_client: Optional local Ollama client.
        """
        self.course_settings = CourseSettingsService(self.course_repo, self.queue_repo, self.config)
        self.queries = CourseQueryHelper(self.course_repo, self.queue_repo, self.config)
        self.onboarding = CourseOnboarding(
            self.course_repo,
            self.queue_repo,
            self.notebooklm_client,
            self.config,
            self.course_settings,
            self.enqueue_course_artifacts,
        )
        self.sources = CourseSourceManager(
            self.course_repo, self.notebooklm_client, self.config, self.onboarding
        )
        self.executor = JobExecutor(
            self.course_repo,
            self.notebooklm_client,
            self.config,
            self.runner,
            self.queue_provider,
            self.setup_notebook_and_sources,
        )
        self.queue_control = QueueControl(
            self.config,
            self.notebooklm_client,
            self.course_repo,
            self.queue_repo,
            self.queue_provider,
            self.execute_job,
        )
        self.queue_control.start_queue_hook = lambda: self.start_queue()
        self.remote_ops = RemoteCourseOps(
            self.config, self.notebooklm_client, self.queue_repo, self.course_repo, ollama_client
        )

    @property
    def ollama_client(self) -> OllamaClientProtocol | None:
        """Return the active Ollama client managed by RemoteCourseOps."""
        return self.remote_ops.ollama_client

    @ollama_client.setter
    def ollama_client(self, value: OllamaClientProtocol | None) -> None:
        """Assign the active Ollama client on RemoteCourseOps.

        Args:
            value: OllamaClientProtocol instance or None.
        """
        self.remote_ops.ollama_client = value

    @property
    def worker_pool(self) -> WorkerPool | None:
        """Return the active WorkerPool managed by QueueControl."""
        return self.queue_control.worker_pool

    @worker_pool.setter
    def worker_pool(self, value: WorkerPool | None) -> None:
        """Assign the active WorkerPool on QueueControl.

        Args:
            value: WorkerPool instance or None.
        """
        self.queue_control.worker_pool = value

    @property
    def course_complete_hook(self) -> CourseCompleteHook | None:
        """Return the course completion hook."""
        return self.queue_control.course_complete_hook

    @course_complete_hook.setter
    def course_complete_hook(self, value: CourseCompleteHook | None) -> None:
        """Set the course completion hook on QueueControl.

        Args:
            value: CourseCompleteHook callback or None.
        """
        self.queue_control.course_complete_hook = value

    @contextmanager
    def _default_queue_provider(self) -> Iterator[QueueRepositoryProtocol]:
        """Default fallback queue provider yielding the bound queue repository.

        Yields:
            The bound QueueRepositoryProtocol instance.
        """
        yield self.queue_repo

    async def get_notebooklm_quota(self) -> dict[str, Any]:
        """Return the live Gemini Notebook usage meter and account limits.

        Returns:
            Quota summary from the Gemini Notebook adapter.
        """
        return await self.notebooklm_client.get_quota_status()

    def enqueue_course_artifacts(self, course_code: str) -> int:
        """Generate artifact jobs based on active profile and enqueue into database.

        Args:
            course_code: Course code identifier.

        Returns:
            Count of newly added tasks in queue.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")

        jobs = generate_jobs_for_course(course)
        added = self.queue_repo.enqueue_jobs(jobs)
        logger.info("Enqueued %d jobs for course %s", added, course_code)
        return added

    async def execute_job(self, job: ArtifactJob) -> str:
        """Process a single artifact generation task from the queue.

        Args:
            job: The claimed ArtifactJob entity.

        Returns:
            Output file path or review folder path upon completion.
        """
        return await self.executor.execute_job(job)

    def generate_summary(self, course_code: str) -> tuple[Path, Path]:
        """Generate summary.md and summary.html for a given course.

        Args:
            course_code: Course identifier.

        Returns:
            Tuple of (summary_md_path, summary_html_path).
        """
        return self.queries.generate_summary(course_code)

    def get_quiz_content(
        self, course_code: str, lecture_no: int, variant: str, with_answers: bool = False
    ) -> dict[str, Any]:
        """Locate and read generated quiz content for a specific lecture.

        Args:
            course_code: Course code identifier.
            lecture_no: Sequence number of the lecture.
            variant: Quiz variant.
            with_answers: Whether to include the answer key.

        Returns:
            Dictionary containing quiz metadata, question count, and content text.
        """
        return self.queries.get_quiz_content(
            course_code, lecture_no, variant=variant, with_answers=with_answers
        )

    def retry_job(self, job_id: str) -> bool:
        """Reset a failed, needs-review, or quota-waiting task back to pending and start queue.

        Args:
            job_id: Task UUID.

        Returns:
            True if task was reset, False if job not found.
        """
        return self.queue_control.retry_job(job_id)

    def retry_course_failed_jobs(
        self, course_code: str | None = None, include_needs_review: bool = True
    ) -> int:
        """Reset failed (and optionally needs_review) jobs to pending and start the worker pool.

        Args:
            course_code: Optional course filter.
            include_needs_review: Also reset NEEDS_REVIEW jobs back to pending.

        Returns:
            Number of jobs re-queued to pending.
        """
        return self.queue_control.retry_course_failed_jobs(
            course_code=course_code, include_needs_review=include_needs_review
        )

    def resume_quota_wait(self) -> int:
        """Wake all quota-blocked and failed tasks back to pending immediately.

        Returns:
            Number of awakened jobs.
        """
        return self.queue_control.resume_quota_wait()

    def get_courses_summary(self) -> list[dict[str, Any]]:
        """Return summary rows for all registered courses."""
        return self.queries.get_courses_summary()

    def get_course_detail(self, course_code: str) -> dict[str, Any]:
        """Return full course detail including lectures and job progress.

        Args:
            course_code: Course identifier.

        Returns:
            Course detail dictionary.
        """
        return self.queries.get_course_detail(course_code)

    def list_artifact_files(self, course_code: str, lecture_no: int | None = None) -> list[dict[str, Any]]:
        """List generated artifact files on disk for a course or lecture.

        Args:
            course_code: Course identifier.
            lecture_no: Optional lecture filter.

        Returns:
            List of file metadata dictionaries.
        """
        return self.queries.list_artifact_files(course_code, lecture_no=lecture_no)

    def register_course_folder(self, folder_path: Path | str) -> Course:
        """Scan a folder, detect course code and lectures, and persist to database.

        Args:
            folder_path: Filesystem path to course directory.

        Returns:
            Registered Course entity.
        """
        return self.onboarding.register_course_folder(folder_path)

    async def setup_notebook_and_sources(self, course_code: str) -> Course:
        """Ensure Gemini Notebook exists and all lecture/material PDFs are uploaded.

        Args:
            course_code: Course identifier.

        Returns:
            Updated Course entity.
        """
        return await self.onboarding.setup_notebook_and_sources(course_code)

    async def preview_course_folders(
        self,
        folder_paths: list[str],
        chapter_artifacts: list[str] | None = None,
        course_artifacts: list[str] | None = None,
        pdf_tools: Any = None,
    ) -> list[dict[str, Any]]:
        """Preview detected courses and quota estimates for folder paths.

        Args:
            folder_paths: Candidate folder paths.
            chapter_artifacts: Optional selected chapter artifact types.
            course_artifacts: Optional selected course-wide artifact types.
            pdf_tools: Optional PDF outline reader for unsplit textbooks.

        Returns:
            List of preview result dictionaries.
        """
        args = (folder_paths, chapter_artifacts, course_artifacts, pdf_tools)
        return await self.onboarding.preview_course_folders(*args)

    def add_course_folders(
        self, folder_paths: list[str], profile: str = ProfileName.FULL.value, **options: Any
    ) -> list[dict[str, Any]]:
        """Register multiple course folders and enqueue their artifact jobs.

        Args:
            folder_paths: Course folder paths.
            profile: Profile name string.
            **options: Optional registration options.

        Returns:
            List of registration result dictionaries.
        """
        return self.onboarding.add_course_folders(folder_paths, profile=profile, **options)

    async def list_course_sources(self, course_code: str) -> dict[str, Any]:
        """List remote Gemini Notebook sources cross-referenced with course lectures.

        Args:
            course_code: Course identifier.

        Returns:
            Sources and lectures dictionary.
        """
        return await self.sources.list_course_sources(course_code)

    async def upload_lecture_source(
        self, course_code: str, lecture_no: int, force: bool = False
    ) -> dict[str, Any]:
        """Upload or re-upload a single lecture PDF to the course notebook.

        Args:
            course_code: Course identifier.
            lecture_no: Lecture sequence number.
            force: Re-upload even if ready source exists.

        Returns:
            Upload status dictionary.
        """
        return await self.sources.upload_lecture_source(course_code, lecture_no, force=force)

    async def upload_custom_source(self, course_code: str, **payload: Any) -> dict[str, Any]:
        """Upload a custom PDF to the course notebook.

        Args:
            course_code: Course identifier.
            **payload: Upload payload parameters.

        Returns:
            Upload result dictionary.
        """
        return await self.sources.upload_custom_source(course_code, **payload)

    async def delete_course_source(self, course_code: str, source_id: str) -> dict[str, Any]:
        """Delete a source from the course's Gemini Notebook.

        Args:
            course_code: Course identifier.
            source_id: Remote source identifier.

        Returns:
            Deletion summary dictionary.
        """
        return await self.sources.delete_course_source(course_code, source_id)

    def check_auth_status(self) -> dict[str, Any]:
        """Check Gemini Notebook credential readiness."""
        return self.queue_control.check_auth_status()

    def is_queue_running(self) -> bool:
        """Return whether the worker pool queue is actively running."""
        return self.queue_control.is_queue_running()

    def pause_queue(self) -> bool:
        """Pause the worker pool queue."""
        return self.queue_control.pause_queue()

    def resume_queue(self) -> bool:
        """Resume the worker pool queue."""
        return self.queue_control.resume_queue()

    def start_queue(self) -> bool:
        """Start active queue processing."""
        return self.queue_control.start_queue()

    def set_course_profile(self, course_code: str, profile: str) -> dict[str, Any]:
        """Update active profile for a course and enqueue missing jobs.

        Args:
            course_code: Course identifier.
            profile: New profile name.

        Returns:
            Updated course summary.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")

        prof_enum = ProfileName(profile)
        self.course_repo.update_profile(course_code, prof_enum.value)
        course = dataclasses.replace(course, profile=prof_enum)
        new_jobs = generate_jobs_for_course(course)
        enqueued = self.queue_repo.enqueue_jobs(new_jobs)
        return {
            "course_code": course_code,
            "profile": prof_enum.value,
            "new_jobs_enqueued": enqueued,
        }

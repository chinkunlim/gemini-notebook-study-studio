"""Start, pause and resume the generation queue and report sign-in status (mixin of BatchStudioService,
SPEC-030 R8).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.models import ArtifactJob
from notebooklm_batch_studio.domain.notebooklm_protocol import NotebookLMClientProtocol
from notebooklm_batch_studio.domain.repositories import (
    CourseRepositoryProtocol,
    QueueRepositoryProtocol,
)
from notebooklm_batch_studio.services.worker_pool import (
    CourseCompleteHook,
    QueueSessionProvider,
    WorkerPool,
)

logger = logging.getLogger(__name__)


class QueueControl:
    """Start, pause, resume, and retry the generation queue and report sign-in status."""

    def __init__(
        self,
        config: AppConfig,
        notebooklm_client: NotebookLMClientProtocol,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
        queue_provider: QueueSessionProvider,
        execute_job_fn: Callable[[ArtifactJob], Awaitable[str]],
    ) -> None:
        """Initialize queue control with repositories, worker factory, and job executor.

        Args:
            config: Application configuration.
            notebooklm_client: Gemini Notebook client protocol.
            course_repo: Course repository.
            queue_repo: Queue repository.
            queue_provider: Context-manager factory yielding a queue repository.
            execute_job_fn: Async callback executing a single ArtifactJob.
        """
        self.config = config
        self.notebooklm_client = notebooklm_client
        self.course_repo = course_repo
        self.queue_repo = queue_repo
        self.queue_provider = queue_provider
        self.execute_job = execute_job_fn
        self.worker_pool: WorkerPool | None = None
        self.course_complete_hook: CourseCompleteHook | None = None
        self.start_queue_hook: Callable[[], bool] | None = None
        self._is_queue_running = False

    def check_auth_status(self) -> dict[str, Any]:
        """Check Gemini Notebook credential readiness.

        Returns:
            Dictionary indicating whether login state file is valid.
        """
        storage_path = str(self.config.notebooklm_home / "profiles" / "default" / "storage_state.json")
        has_auth = False
        if hasattr(self.notebooklm_client, "check_auth"):
            has_auth = bool(self.notebooklm_client.check_auth())
        else:
            has_auth = Path(storage_path).exists()
        return {"authenticated": has_auth, "storage_path": storage_path}

    def is_queue_running(self) -> bool:
        """Check if queue execution is currently active.

        Returns:
            True if running and not paused, False otherwise.
        """
        if self.worker_pool is not None:
            return self.worker_pool._running and not self.worker_pool.is_paused
        return self._is_queue_running

    def pause_queue(self) -> bool:
        """Pause active queue processing gracefully.

        Returns:
            True upon pause request.
        """
        self._is_queue_running = False
        if self.worker_pool:
            self.worker_pool.pause()
            logger.info("WorkerPool paused gracefully.")
        return True

    def resume_queue(self) -> bool:
        """Resume active queue processing.

        Returns:
            True upon resume request.
        """
        self._is_queue_running = True
        if self.worker_pool:
            self.worker_pool.resume()
            logger.info("WorkerPool resumed.")
        else:
            self.start_queue()
        return True

    def _schedule_worker_pool_start(self, loop: asyncio.AbstractEventLoop) -> None:
        """Ensure a WorkerPool exists and schedule its startup task on an active loop.

        Args:
            loop: Running asyncio event loop.
        """
        if loop.is_closed():
            return
        if self.worker_pool is None:
            self.worker_pool = WorkerPool(self.queue_provider, self.execute_job, concurrency=2)
            self.worker_pool.on_course_complete = self.course_complete_hook
        if not self.worker_pool._running:
            loop.create_task(self.worker_pool.start())
            logger.info("WorkerPool background start scheduled.")

    def start_queue(self) -> bool:
        """Re-queue any FAILED jobs and start active queue processing.

        Returns:
            True upon start request.
        """
        retry_fn = getattr(self.queue_repo, "retry_failed_jobs", None)
        if callable(retry_fn):
            retry_fn(include_needs_review=False, respect_cooldown=False)
        self._is_queue_running = True
        if self.worker_pool and self.worker_pool.is_paused:
            self.worker_pool.resume()
            return True

        try:
            self._schedule_worker_pool_start(asyncio.get_running_loop())
        except RuntimeError as exc:
            logger.debug("No running event loop; worker pool starts later: %s", exc)
        return True

    def retry_job(self, job_id: str) -> bool:
        """Reset a failed, needs-review, or quota-waiting task back to pending and start queue.

        Args:
            job_id: Task UUID.

        Returns:
            True if task was reset, False if job not found.
        """
        job = self.queue_repo.get_job(job_id)
        ok = self.queue_repo.retry_job(job_id)
        if ok:
            if job is not None and self.worker_pool is not None:
                self.worker_pool.blocked_quota_types.discard(job.artifact_type)
            (self.start_queue_hook or self.start_queue)()
        return ok

    def retry_course_failed_jobs(
        self, course_code: str | None = None, include_needs_review: bool = True
    ) -> int:
        """Reset failed (and optionally needs_review) jobs to pending and start the worker pool.

        Args:
            course_code: Optional course filter (validated when supplied).
            include_needs_review: Also reset NEEDS_REVIEW jobs back to pending.

        Returns:
            Number of jobs re-queued to pending.

        Raises:
            CourseNotFoundError: When `course_code` does not exist.
        """
        if course_code is not None and self.course_repo.get_course(course_code) is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")
        count = self.queue_repo.retry_failed_jobs(
            course_code=course_code, include_needs_review=include_needs_review, respect_cooldown=False
        )
        if self.worker_pool is not None:
            self.worker_pool.blocked_quota_types.clear()
        (self.start_queue_hook or self.start_queue)()
        logger.info("Re-queued %d failed job(s) for course=%s", count, course_code or "*")
        return int(count)

    def resume_quota_wait(self) -> int:
        """Wake all quota-blocked and failed tasks back to pending immediately.

        Returns:
            Number of awakened jobs.
        """
        awakened = self.queue_repo.refresh_quota_wait(force=True)
        retried = self.queue_repo.retry_failed_jobs(include_needs_review=False, respect_cooldown=False)
        if isinstance(retried, int):
            awakened += retried
        if self.worker_pool is not None:
            self.worker_pool.blocked_quota_types.clear()
        return awakened

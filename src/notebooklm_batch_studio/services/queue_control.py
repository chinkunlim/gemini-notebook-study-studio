"""Start, pause and resume the generation queue and report sign-in status (mixin of BatchStudioService,
SPEC-030 R8).
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.services.worker_pool import (
    WorkerPool,
)

if TYPE_CHECKING:
    from notebooklm_batch_studio.config.settings import AppConfig
    from notebooklm_batch_studio.domain.models import ArtifactJob
    from notebooklm_batch_studio.domain.notebooklm_protocol import NotebookLMClientProtocol
    from notebooklm_batch_studio.domain.repositories import (
        QueueRepositoryProtocol,
    )
    from notebooklm_batch_studio.services.worker_pool import CourseCompleteHook, QueueSessionProvider

logger = logging.getLogger(__name__)


class QueueControlMixin:
    """Start, pause and resume the queue and report sign-in status (mixed into BatchStudioService)."""

    if TYPE_CHECKING:
        config: AppConfig
        notebooklm_client: NotebookLMClientProtocol
        queue_repo: QueueRepositoryProtocol
        queue_provider: QueueSessionProvider
        worker_pool: WorkerPool | None
        course_complete_hook: CourseCompleteHook | None

        async def execute_job(self, job: ArtifactJob) -> str:
            """Run one queued job (implemented by BatchStudioService).

            Args:
                job: Job to run.

            Returns:
                Final job status text.
            """
            ...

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
        except RuntimeError:
            pass
        return True

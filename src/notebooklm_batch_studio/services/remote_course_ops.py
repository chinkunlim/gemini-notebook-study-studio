"""Remote Gemini Notebook operations for a course: artifact sync and listing, deletion, prompt edits and
Ollama refinement (mixin of BatchStudioService, SPEC-030 R8).
"""

from __future__ import annotations

import logging
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError, OllamaUnavailableError
from notebooklm_batch_studio.domain.models import (
    LEARNING_SITE_TYPES,
    JobStatus,
)
from notebooklm_batch_studio.domain.notebooklm_protocol import NotebookLMClientProtocol
from notebooklm_batch_studio.domain.repositories import (
    CourseRepositoryProtocol,
    OllamaClientProtocol,
    QueueRepositoryProtocol,
)
from notebooklm_batch_studio.services.prompt_generator import PromptGenerator
from notebooklm_batch_studio.services.remote_notebook_match import (
    expected_notebook_title,
    rank_similar_notebooks,
)
from notebooklm_batch_studio.services.sync_service import RemoteSyncService

logger = logging.getLogger(__name__)


class RemoteCourseOps:
    """Remote Gemini Notebook operations for a course (composed by BatchStudioService)."""

    def __init__(
        self,
        config: AppConfig,
        notebooklm_client: NotebookLMClientProtocol,
        queue_repo: QueueRepositoryProtocol,
        course_repo: CourseRepositoryProtocol,
        ollama_client: OllamaClientProtocol | None = None,
    ) -> None:
        """Initialize remote course operations.

        Args:
            config: Application configuration.
            notebooklm_client: Gemini Notebook client protocol.
            queue_repo: Queue repository.
            course_repo: Course repository.
            ollama_client: Optional local Ollama client.
        """
        self.config = config
        self.notebooklm_client = notebooklm_client
        self.queue_repo = queue_repo
        self.course_repo = course_repo
        self.ollama_client = ollama_client

    def update_job_prompt(self, job_id: str, prompt: str) -> bool:
        """Update customized prompt for an artifact generation job.

        Args:
            job_id: Task UUID.
            prompt: Customized prompt string.

        Returns:
            True if updated, False otherwise.
        """
        return self.queue_repo.update_job_prompt(job_id, prompt)

    def refine_course_prompts_with_ollama(self, course_code: str) -> int:
        """Rewrite prompts of a course's unfinished jobs using local Ollama.

        DONE and RUNNING jobs are skipped; only prompts that actually changed are counted.
        Refs: ISSUE-001

        Args:
            course_code: Course identifier.

        Returns:
            Count of prompts that were replaced by an Ollama-refined version.

        Raises:
            CourseNotFoundError: If the course does not exist.
            OllamaUnavailableError: If no Ollama client is configured or it is unreachable.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")
        if self.ollama_client is None or not self.ollama_client.is_available():
            raise OllamaUnavailableError(
                "Ollama is not configured or not reachable; prompts were not changed"
            )
        prompt_gen = PromptGenerator(self.ollama_client)
        skip = (JobStatus.DONE, JobStatus.RUNNING)
        jobs = [j for j in self.queue_repo.list_jobs(course_code=course_code) if j.status not in skip]
        # Learning sites render their own fixed prompt; a refined one would become 補充要求 (SPEC-021).
        jobs = [j for j in jobs if j.artifact_type not in LEARNING_SITE_TYPES]
        updated_count = 0
        for j in jobs:
            lec = next((item for item in course.lectures if item.no == j.lecture_no), None)
            topic = lec.topic if lec else "全範圍整合"
            base = prompt_gen.get_base_blueprint_prompt(j.artifact_type, topic, course.name, course.language)
            refined = prompt_gen.generate_refined_prompt(
                j.artifact_type, topic, course.name, language=course.language, use_ollama=True
            )
            if refined and refined != base and self.queue_repo.update_job_prompt(j.id, refined):
                updated_count += 1
        logger.info("Refined %d/%d prompts with Ollama for course %s", updated_count, len(jobs), course_code)
        return updated_count

    def _sync_service(self) -> RemoteSyncService:
        """Build a RemoteSyncService bound to current repos and output dir."""
        return RemoteSyncService(
            notebooklm_client=self.notebooklm_client,
            course_repo=self.course_repo,
            queue_repo=self.queue_repo,
            output_base_dir=self.config.output_dir,
        )

    async def sync_course_artifacts(self, course_code: str) -> dict[str, Any]:
        """Synchronize remote Gemini Notebook artifacts back to local storage and database.

        Args:
            course_code: Course identifier.

        Returns:
            Dictionary summary with count and synced item metadata.
        """
        return await self._sync_service().sync_course(course_code)

    async def list_remote_artifacts(self, course_code: str) -> dict[str, Any]:
        """List remote Gemini Notebook artifacts annotated with active local version info.

        Args:
            course_code: Course identifier.

        Returns:
            Dictionary with course metadata and annotated remote artifacts.
        """
        return await self._sync_service().list_remote_artifacts(course_code)

    async def delete_remote_artifact(
        self, course_code: str, artifact_id: str, delete_local: bool = False
    ) -> dict[str, Any]:
        """Delete a remote Gemini Notebook artifact and unlink/clean local job state.

        Args:
            course_code: Course identifier.
            artifact_id: Remote artifact identifier.
            delete_local: Whether to also delete the downloaded local file.

        Returns:
            Deletion summary dictionary.
        """
        return await self._sync_service().delete_remote_artifact(
            course_code, artifact_id, delete_local=delete_local
        )

    async def find_similar_notebooks(self, course_code: str) -> dict[str, Any]:
        """List remote Gemini Notebooks ranked by similarity to a registered course.

        Args:
            course_code: Course identifier.

        Returns:
            Dictionary with `course_code`, `current_notebook_id`, and ranked `notebooks`.

        Raises:
            CourseNotFoundError: When the course does not exist.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")
        notebooks = await self.notebooklm_client.list_notebooks()
        return {
            "course_code": course_code,
            "current_notebook_id": course.notebook_id,
            "notebooks": rank_similar_notebooks(notebooks, course),
        }

    async def link_course_notebook(
        self, course_code: str, notebook_id: str, sync_artifacts: bool = False
    ) -> dict[str, Any]:
        """Link an existing Gemini Notebook ID to a course and optionally sync its artifacts.

        Args:
            course_code: Course identifier.
            notebook_id: Target remote Gemini Notebook ID.
            sync_artifacts: Whether to also download existing remote artifacts.

        Returns:
            Dictionary with `course_code`, `notebook_id`, and optional `sync` summary.

        Raises:
            CourseNotFoundError: When the course does not exist.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")
        clean_id = notebook_id.strip()
        self.course_repo.update_notebook_id(course_code, clean_id)
        result: dict[str, Any] = {"course_code": course_code, "notebook_id": clean_id}
        target_title = expected_notebook_title(course)
        rename_fn = getattr(self.notebooklm_client, "rename_notebook", None)
        if callable(rename_fn):
            try:
                await rename_fn(clean_id, target_title)
                result["renamed_to"] = target_title
            except Exception as err:
                logger.warning("Could not rename notebook %s to %s: %s", clean_id, target_title, err)
        if sync_artifacts:
            result["sync"] = await self._sync_service().sync_course(course_code)
        return result

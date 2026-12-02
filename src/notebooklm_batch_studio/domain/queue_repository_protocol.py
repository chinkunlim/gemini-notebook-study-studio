"""Persistence contract for the artifact job queue (claim, complete, fail, quota blocks, versions), split
from repositories (SPEC-030 R8).
"""

from __future__ import annotations

import logging
from typing import Protocol

from notebooklm_batch_studio.domain.models import (
    ArtifactJob,
    ArtifactType,
    JobStatus,
)

logger = logging.getLogger(__name__)


class QueueRepositoryProtocol(Protocol):
    """Abstract interface for task queue persistence and state transitions."""

    def enqueue_jobs(self, jobs: list[ArtifactJob]) -> int:
        """Enqueue new artifact jobs.

        Args:
            jobs: List of domain ArtifactJob entities to enqueue.

        Returns:
            Number of newly added jobs.
        """
        ...

    def claim_next_job(
        self, worker_id: str, excluded_types: set[ArtifactType] | None = None
    ) -> ArtifactJob | None:
        """Claim the next eligible job atomically.

        Args:
            worker_id: Identifier of the worker claiming the job.
            excluded_types: Artifact types that are currently blocked by quota limits.

        Returns:
            The claimed domain ArtifactJob, or None if no eligible job is waiting.
        """
        ...

    def complete_job(self, job_id: str, output_file: str, interactive_path: str | None = None) -> None:
        """Mark a job as finished.

        Args:
            job_id: Task UUID.
            output_file: Path of the generated output file.
            interactive_path: Optional path to interactive HTML output.
        """
        ...

    def update_job_style_options(self, job_id: str, style_options: str | None) -> None:
        """Store one job's own option overrides (JSON), or clear them with None.

        Args:
            job_id: Task UUID.
            style_options: JSON object text, or None.
        """
        ...

    def record_artifact_ids(self, job_id: str, artifact_ids: list[str]) -> None:
        """Remember which Gemini Notebook artifacts / notes a job produced.

        Args:
            job_id: Task UUID.
            artifact_ids: Artifact or note ids.
        """
        ...

    def set_types_status(
        self,
        course_code: str,
        artifact_types: list[str],
        from_statuses: list[JobStatus],
        to_status: JobStatus,
    ) -> int:
        """Move a course's jobs of the given types from some statuses to another.

        Args:
            course_code: Course code.
            artifact_types: Artifact type values.
            from_statuses: Statuses that may change.
            to_status: New status.

        Returns:
            Number of jobs changed.
        """
        ...

    def max_version(self, course_code: str, lecture_no: int | None, artifact_type: ArtifactType) -> int:
        """Return the highest version generated so far for one artifact slot.

        Args:
            course_code: Course code.
            lecture_no: Lecture number, or None for course-wide artifacts.
            artifact_type: Artifact type.

        Returns:
            Highest version, or 0 when none exists.
        """
        ...

    def mark_needs_review(self, job_id: str, output_file: str, message: str) -> None:
        """Mark a job as finished but needing manual review (no automatic retry).

        Args:
            job_id: Task UUID.
            output_file: Path of the quarantined output file.
            message: Why the output needs review.
        """
        ...

    def fail_job(self, job_id: str, error_message: str, max_attempts: int = 3) -> None:
        """Record job execution failure.

        Args:
            job_id: Task UUID.
            error_message: Detailed failure explanation.
            max_attempts: Maximum retry threshold before permanent failure.
        """
        ...

    def block_job_quota(self, job_id: str, artifact_type: ArtifactType, cooldown_seconds: int = 3600) -> None:
        """Transition job into quota wait state.

        Args:
            job_id: Task UUID.
            artifact_type: The artifact type that hit quota.
            cooldown_seconds: Duration before quota probe should attempt wake up.
        """
        ...

    def refresh_quota_wait(self, artifact_type: ArtifactType | None = None, force: bool = False) -> int:
        """Wake quota-waiting jobs whose cooldown has elapsed (or all when forced).

        Args:
            artifact_type: Specific artifact type to reset, or None for all eligible.
            force: When True, wake matching quota-waiting jobs regardless of cooldown.

        Returns:
            Number of jobs awakened back to PENDING.
        """
        ...

    def list_jobs(self, course_code: str | None = None, status: JobStatus | None = None) -> list[ArtifactJob]:
        """List tasks matching filters.

        Args:
            course_code: Filter by course identifier.
            status: Filter by job state.

        Returns:
            List of matching domain ArtifactJob entities.
        """
        ...

    def get_job(self, job_id: str) -> ArtifactJob | None:
        """Retrieve a specific job by ID.

        Args:
            job_id: Task UUID.

        Returns:
            Domain ArtifactJob entity or None.
        """
        ...

    def retry_job(self, job_id: str) -> bool:
        """Reset a job back to PENDING status to allow re-execution.

        Args:
            job_id: Task UUID.

        Returns:
            True if the job was found and reset, False otherwise.
        """
        ...

    def retry_failed_jobs(
        self,
        course_code: str | None = None,
        include_needs_review: bool = False,
        respect_cooldown: bool = False,
    ) -> int:
        """Reset failed (and optionally needs_review) jobs back to PENDING.

        Args:
            course_code: Optional course filter.
            include_needs_review: Whether to include NEEDS_REVIEW jobs.
            respect_cooldown: When True, honor cooldown_until and max auto-retry rounds.

        Returns:
            Number of jobs reset to PENDING.
        """
        ...

    def recover_running_jobs(self) -> int:
        """Reset orphaned RUNNING jobs back to PENDING on worker pool startup.

        Returns:
            Number of recovered jobs.
        """
        ...

    def update_job_prompt(self, job_id: str, prompt: str) -> bool:
        """Update the custom generation prompt for a specific job.

        Args:
            job_id: Task UUID.
            prompt: New custom prompt string.

        Returns:
            True if job was found and updated, False otherwise.
        """
        ...

    def count_by_status(
        self, course_code: str | None = None, runnable_only: bool = False
    ) -> dict[JobStatus, int]:
        """Get summary count per status.

        Args:
            course_code: Optional course filter.
            runnable_only: Leave out paused courses.

        Returns:
            Mapping from JobStatus to integer count.
        """
        ...

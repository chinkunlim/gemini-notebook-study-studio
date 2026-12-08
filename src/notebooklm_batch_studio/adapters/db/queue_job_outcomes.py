"""Record how a queued job ended and put failed or blocked jobs back in line: done, needs review, failed,
quota wait, retry, recover.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import timedelta
from typing import TYPE_CHECKING

from sqlalchemy import or_, select

from notebooklm_batch_studio.adapters.db.models import (
    ArtifactJobRecord,
    QuotaRecord,
    utc_now,
)
from notebooklm_batch_studio.domain.models import ArtifactType, JobStatus

if TYPE_CHECKING:
    from sqlalchemy import Select
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class QueueJobOutcomeHelper:
    """How queued jobs end and return to the queue (composed by QueueRepository)."""

    def __init__(self, session: Session, inactive_course_codes: Callable[[], Select[str]]) -> None:
        """Initialize outcome helper with an active session and inactive-course lookup.

        Args:
            session: SQLAlchemy session.
            inactive_course_codes: Callable returning Select of archived or paused course codes.
        """
        self.session = session
        self._inactive_course_codes = inactive_course_codes

    def complete_job(self, job_id: str, output_file: str, interactive_path: str | None = None) -> None:
        """Mark a job as successfully completed.

        Args:
            job_id: Task UUID.
            output_file: Path of the generated output file.
            interactive_path: Optional path to interactive HTML output.
        """
        record = self.session.get(ArtifactJobRecord, job_id)
        if record:
            record.status = JobStatus.DONE.value
            record.output_file = output_file
            if interactive_path:
                record.interactive_path = interactive_path
            record.error_message = None
            record.worker_id = None
            record.updated_at = utc_now()
            self.session.flush()
            self.session.commit()

    def mark_needs_review(self, job_id: str, output_file: str, message: str) -> None:
        """Mark a job as NEEDS_REVIEW; it is not retried until the user retries it.

        Args:
            job_id: Task UUID.
            output_file: Path of the quarantined output file.
            message: Why the output needs review.
        """
        record = self.session.get(ArtifactJobRecord, job_id)
        if record:
            record.status = JobStatus.NEEDS_REVIEW.value
            record.output_file = output_file
            record.error_message = message
            record.worker_id = None
            record.updated_at = utc_now()
            self.session.flush()
            self.session.commit()

    def fail_job(self, job_id: str, error_message: str, max_attempts: int = 3) -> None:
        """Handle a job failure, retrying if under max_attempts or marking FAILED.

        Args:
            job_id: Task UUID.
            error_message: Detailed failure explanation.
            max_attempts: Maximum retry threshold before permanent failure.
        """
        record = self.session.get(ArtifactJobRecord, job_id)
        if record is None:
            return
        now = utc_now()
        record.error_message = error_message
        record.worker_id = None
        record.updated_at = now
        round_exhausted = record.attempts > 0 and record.attempts % max(1, max_attempts) == 0
        if round_exhausted:
            record.status = JobStatus.FAILED.value
            record.cooldown_until = now + timedelta(seconds=60)
        else:
            record.status = JobStatus.PENDING.value
            record.cooldown_until = None
        self.session.flush()
        self.session.commit()

    def block_job_quota(self, job_id: str, artifact_type: ArtifactType, cooldown_seconds: int = 3600) -> None:
        """Mark a job as waiting for quota refresh and set cooldown timer.

        Args:
            job_id: Task UUID.
            artifact_type: The artifact type that hit quota.
            cooldown_seconds: Duration before quota probe should attempt wake up.
        """
        now = utc_now()
        cooldown_time = now + timedelta(seconds=cooldown_seconds)
        record = self.session.get(ArtifactJobRecord, job_id)
        if record:
            # A quota wait is not a failed attempt: give back the attempt taken at claim. Refs: ISSUE-008
            record.attempts = max(0, record.attempts - 1)
            record.status = JobStatus.QUOTA_WAIT.value
            record.quota_blocked_at = now
            record.cooldown_until = cooldown_time
            record.worker_id = None
            record.updated_at = now

        quota = self.session.get(QuotaRecord, artifact_type.value)
        if quota is None:
            self.session.add(
                QuotaRecord(
                    artifact_type=artifact_type.value,
                    used_today=1,
                    last_blocked_at=now,
                    cooldown_until=cooldown_time,
                )
            )
        else:
            quota.last_blocked_at = now
            quota.cooldown_until = cooldown_time

        self.session.flush()
        self.session.commit()

    def refresh_quota_wait(self, artifact_type: ArtifactType | None = None, force: bool = False) -> int:
        """Reset jobs in QUOTA_WAIT state back to PENDING when cooldown has passed or forced.

        Args:
            artifact_type: Specific artifact type to reset, or None for all eligible.
            force: When True, reset matching jobs even if cooldown has not expired yet.

        Returns:
            Number of jobs awakened back to PENDING.
        """
        now = utc_now()
        stmt = select(ArtifactJobRecord).where(ArtifactJobRecord.status == JobStatus.QUOTA_WAIT.value)
        if artifact_type is not None:
            stmt = stmt.where(ArtifactJobRecord.artifact_type == artifact_type.value)
        elif not force:
            stmt = stmt.where(ArtifactJobRecord.cooldown_until <= now)

        records = self.session.scalars(stmt).all()
        for r in records:
            r.status = JobStatus.PENDING.value
            r.cooldown_until = None
            r.worker_id = None
            r.updated_at = now
        self.session.flush()
        self.session.commit()
        return len(records)

    def retry_job(self, job_id: str) -> bool:
        """Reset a job back to PENDING status to allow re-execution.

        Args:
            job_id: Task UUID.

        Returns:
            True if the job was found and reset, False otherwise.
        """
        record = self.session.get(ArtifactJobRecord, job_id)
        if record is None:
            return False
        record.status = JobStatus.PENDING.value
        record.attempts = 0
        record.cooldown_until = None
        record.worker_id = None
        record.error_message = None
        record.updated_at = utc_now()
        self.session.flush()
        self.session.commit()
        return True

    def retry_failed_jobs(
        self,
        course_code: str | None = None,
        include_needs_review: bool = False,
        respect_cooldown: bool = False,
    ) -> int:
        """Reset failed (and optionally needs_review) jobs back to PENDING.

        Args:
            course_code: Optional course filter.
            include_needs_review: Whether to also re-queue NEEDS_REVIEW jobs.
            respect_cooldown: When True (auto-recovery), honor cooldown and 9-attempt cap.

        Returns:
            Number of jobs transitioned back to PENDING.
        """
        now = utc_now()
        extra = [JobStatus.NEEDS_REVIEW.value] if include_needs_review else []
        stmt = select(ArtifactJobRecord).where(ArtifactJobRecord.status.in_([JobStatus.FAILED.value, *extra]))
        if course_code:
            stmt = stmt.where(ArtifactJobRecord.course_code == course_code)
        if respect_cooldown:
            inactive = self._inactive_course_codes()
            stmt = stmt.where(
                ArtifactJobRecord.course_code.not_in(inactive),
                ArtifactJobRecord.attempts < 9,
                or_(ArtifactJobRecord.cooldown_until.is_(None), ArtifactJobRecord.cooldown_until <= now),
            )
        records = self.session.scalars(stmt).all()
        for r in records:
            r.status, r.cooldown_until, r.worker_id, r.updated_at = JobStatus.PENDING.value, None, None, now
            if not respect_cooldown:
                r.attempts, r.error_message = 0, None
        self.session.flush()
        self.session.commit()
        return len(records)

    def recover_running_jobs(self) -> int:
        """Reset orphaned RUNNING jobs back to PENDING on worker pool startup.

        Returns:
            Number of jobs recovered from stale RUNNING state.
        """
        now = utc_now()
        stmt = select(ArtifactJobRecord).where(ArtifactJobRecord.status == JobStatus.RUNNING.value)
        records = self.session.scalars(stmt).all()
        for r in records:
            r.status = JobStatus.PENDING.value
            r.attempts = max(0, r.attempts - 1)
            r.worker_id = None
            r.cooldown_until = None
            r.updated_at = now
        self.session.flush()
        self.session.commit()
        return len(records)

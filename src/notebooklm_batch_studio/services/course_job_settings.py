"""Regenerate a finished artifact as a new version and read or change one job's generation options."""

from __future__ import annotations

import dataclasses
import json
import logging
import uuid
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import ConflictError, InvalidInputError, NotFoundError
from notebooklm_batch_studio.domain.models import (
    ArtifactJob,
    ArtifactType,
    Course,
    JobStatus,
    ProfileName,
    effective_options,
    merge_generation_options,
)
from notebooklm_batch_studio.domain.naming import label_for
from notebooklm_batch_studio.domain.repositories import CourseRepositoryProtocol, QueueRepositoryProtocol
from notebooklm_batch_studio.services.artifact_type_groups import COURSE_TYPES
from notebooklm_batch_studio.services.course_options import (
    default_options,
    fields_for_type,
    job_overrides,
    option_choices,
)
from notebooklm_batch_studio.services.job_planner import blueprint_or_none
from notebooklm_batch_studio.services.prompt_generator import PromptGenerator

logger = logging.getLogger(__name__)


class CourseJobSettingsMixin:
    """Regenerate artifacts as new versions and edit one job's options (mixed into CourseSettingsService)."""

    if TYPE_CHECKING:
        queue_repo: QueueRepositoryProtocol
        course_repo: CourseRepositoryProtocol
        config: AppConfig

        def _course(self, code: str) -> Course:
            """Load a course or raise.

            Args:
                code: Course code.

            Returns:
                The course.

            Raises:
                CourseNotFoundError: When the course does not exist.
            """
            ...

    def _latest_slot_job(
        self, course_code: str, lecture_no: int | None, art_type: ArtifactType
    ) -> ArtifactJob | None:
        """Return the highest-version job recorded for one `(course, lecture, artifact_type)` slot.

        Args:
            course_code: Course code.
            lecture_no: Target lecture number or None for course-wide scope.
            art_type: Target ArtifactType enum value.

        Returns:
            Highest-version domain ArtifactJob in that slot, or None when absent.
        """
        slot = [
            j
            for j in self.queue_repo.list_jobs(course_code=course_code)
            if j.lecture_no == lecture_no and j.artifact_type == art_type
        ]
        return max(slot, key=lambda j: j.version) if slot else None

    def _build_regenerated_job(
        self, course: Course, lecture_no: int | None, art_type: ArtifactType
    ) -> ArtifactJob:
        """Construct the next versioned ArtifactJob inheriting slot style overrides.

        Args:
            course: Domain Course entity.
            lecture_no: Target lecture number or None for course-wide scope.
            art_type: Target ArtifactType enum value.

        Returns:
            Newly created pending ArtifactJob ready for enqueueing.
        """
        lecture = next((lec for lec in course.lectures if lec.no == lecture_no), None)
        if lecture_no is not None and lecture is None:
            raise NotFoundError(f"課程 {course.code} 沒有第 {lecture_no} 講")
        version = self.queue_repo.max_version(course.code, lecture_no, art_type) + 1
        latest = self._latest_slot_job(course.code, lecture_no, art_type)
        # Always start from the current blueprint: an older version's stored prompt may predate
        # prompt fixes (e.g. the 10-question quizzes, ISSUE-017). Edit the queued job to customize.
        topic = lecture.topic if lecture else f"{course.code} 全範圍整合"
        prompt = blueprint_or_none(PromptGenerator(), art_type, topic, course)
        return ArtifactJob(
            id=str(uuid.uuid4()),
            course_code=course.code,
            lecture_no=lecture_no,
            artifact_type=art_type,
            custom_prompt=prompt,
            version=version,
            # The output's own settings carry over to the new version (SPEC-006).
            style_options=latest.style_options if latest else None,
        )

    def regenerate(self, code: str, lecture_no: int | None, artifact_type: str) -> dict[str, Any]:
        """Enqueue the next version of one artifact slot, reviving skipped v1 jobs when present.

        Args:
            code: Course code.
            lecture_no: Lecture number, or None for a course-wide artifact.
            artifact_type: Artifact type value (e.g. 'infographic').

        Returns:
            Summary of the new or revived job (id, version, label, lecture_no).

        Raises:
            ValueError: When the artifact type is unknown, scope mismatches, or lecture is missing.
        """
        course = self._course(code)
        if course.profile == ProfileName.RECORD_ONLY:  # Refs: ISSUE-068
            raise ConflictError(
                "此課程為 record-only 模式且未連結 Gemini Notebook，"
                "請先變更產出模式並完成筆記本設定後再重新生成"
            )
        art_type = ArtifactType(artifact_type)
        if (lecture_no is None) != (art_type.value in COURSE_TYPES):
            raise InvalidInputError(f"{artifact_type} 的範圍不對（lecture_no={lecture_no}）")
        if lecture_no is not None and not any(lec.no == lecture_no for lec in course.lectures):
            raise NotFoundError(f"課程 {course.code} 沒有第 {lecture_no} 講")
        latest = self._latest_slot_job(code, lecture_no, art_type)
        if latest is not None and latest.status == JobStatus.SKIPPED:
            self.queue_repo.retry_job(latest.id)
            logger.info("Revived skipped %s v%d for %s L%s", art_type.value, latest.version, code, lecture_no)
            job = latest
        else:
            job = self._build_regenerated_job(course, lecture_no, art_type)
            self.queue_repo.enqueue_jobs([job])
            logger.info("Enqueued %s v%d for %s L%s", art_type.value, job.version, code, lecture_no)
        return {
            "job_id": job.id,
            "version": job.version,
            "label": label_for(art_type),
            "lecture_no": lecture_no,
        }

    def _job(self, job_id: str) -> ArtifactJob:
        """Load a job or raise.

        Args:
            job_id: Job id.

        Returns:
            The job.

        Raises:
            ValueError: When the job does not exist.
        """
        job = self.queue_repo.get_job(job_id)
        if job is None:
            raise NotFoundError(f"找不到產出工作：{job_id}")
        return job

    def get_job_options(self, job_id: str) -> dict[str, Any]:
        """Return one output's own settings, the settings it will actually use, and its fields.

        Args:
            job_id: Job id.

        Returns:
            Dictionary with `overrides`, `effective` (course + overrides), `fields` relevant to the
            type, `choices`, `status`, and `unsupported` notes for options the library lacks.
        """
        job = self._job(job_id)
        course = self._course(job.course_code)
        overrides = job_overrides(job)
        effective = effective_options(course.generation_options, overrides)
        is_quiz = job.artifact_type.value.removeprefix("course_").startswith(("quiz", "mock_exam"))
        return {
            "job_id": job.id,
            "artifact_type": job.artifact_type.value,
            "label": label_for(job.artifact_type),
            "status": job.status.value,
            "overrides": overrides,
            "effective": dataclasses.asdict(effective),
            "fields": fields_for_type(job.artifact_type.value),
            "choices": option_choices(),
            "defaults": default_options(),
            "unsupported": ["題型（選擇題／簡答題）：等 notebooklm-py 下一版支援後開放"] if is_quiz else [],
        }

    def set_job_options(self, job_id: str, overrides: dict[str, Any]) -> dict[str, Any]:
        """Replace one output's own settings; empty values fall back to the course settings.

        Args:
            job_id: Job id.
            overrides: Option name to value; "" or None removes that override.

        Returns:
            The same shape as `get_job_options`.

        Raises:
            ValueError: On an option the type does not use, or an invalid value.
        """
        job = self._job(job_id)
        allowed = set(fields_for_type(job.artifact_type.value))
        cleaned = {k: v for k, v in overrides.items() if v not in ("", None)}
        bad = sorted(set(cleaned) - allowed)
        if bad:
            raise InvalidInputError(f"{job.artifact_type.value} 不使用這些設定：{'、'.join(bad)}")
        merge_generation_options(self._course(job.course_code).generation_options, cleaned)  # validates
        self.queue_repo.update_job_style_options(
            job_id, json.dumps(cleaned, ensure_ascii=False) if cleaned else None
        )
        logger.info("Updated own settings of job %s: %s", job_id, sorted(cleaned))
        return self.get_job_options(job_id)

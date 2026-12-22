"""Per-course settings and versioned regeneration, kept apart from the orchestrator.

Generation options change how future Gemini Notebook generations look (infographic orientation,
audio format, ...). Regeneration enqueues a new version of one artifact slot and never deletes
or overwrites the older version (ADR-005).
"""

from __future__ import annotations

import dataclasses
import logging
import shutil
from datetime import date, datetime
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError, InvalidInputError
from notebooklm_batch_studio.domain.models import (
    DISABLED_ARTIFACT_TYPES,
    Course,
    CourseStatus,
    JobStatus,
    merge_generation_options,
)
from notebooklm_batch_studio.domain.naming import label_for
from notebooklm_batch_studio.domain.repositories import CourseRepositoryProtocol, QueueRepositoryProtocol
from notebooklm_batch_studio.domain.study_hierarchy import resolve_course_output_root
from notebooklm_batch_studio.services.adopt_outputs import AdoptOutputsService
from notebooklm_batch_studio.services.artifact_type_groups import CHAPTER_TYPES
from notebooklm_batch_studio.services.artifact_type_groups import COURSE_TYPES as COURSE_TYPES
from notebooklm_batch_studio.services.course_job_settings import CourseJobSettingsHelper
from notebooklm_batch_studio.services.course_options import (
    apply_job_settings as apply_job_settings,
)
from notebooklm_batch_studio.services.course_options import (
    default_options as default_options,
)
from notebooklm_batch_studio.services.course_options import (
    fields_for_type as fields_for_type,
)
from notebooklm_batch_studio.services.course_options import (
    job_overrides as job_overrides,
)
from notebooklm_batch_studio.services.course_options import (
    option_choices as option_choices,
)
from notebooklm_batch_studio.services.job_planner import generate_jobs_for_course

UNSTARTED = [JobStatus.PENDING, JobStatus.QUOTA_WAIT, JobStatus.FAILED]
LANGUAGES = ("zh-TW", "en", "bilingual")
MOCK_EXAM_RANGE = (10, 100)


logger = logging.getLogger(__name__)


class CourseSettingsService:
    """Read and change generation options; enqueue new versions of artifacts."""

    def __init__(
        self,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
        config: AppConfig,
    ) -> None:
        """Bind the service to its repositories.

        Args:
            course_repo: Course persistence.
            queue_repo: Job queue persistence.
            config: Application configuration (folders used when deleting a course).
        """
        self.course_repo = course_repo
        self.queue_repo = queue_repo
        self.config = config
        self.job_settings = CourseJobSettingsHelper(self.queue_repo, self._course)

    def regenerate(self, code: str, lecture_no: int | None, artifact_type: str) -> dict[str, Any]:
        """Enqueue a new version (or retry a failed slot) for one artifact.

        Args:
            code: Course code.
            lecture_no: Lecture number, or None for course-wide artifacts.
            artifact_type: Artifact type value string.

        Returns:
            Dictionary describing the queued or retried job.
        """
        return self.job_settings.regenerate(code, lecture_no, artifact_type)

    def get_job_options(self, job_id: str) -> dict[str, Any]:
        """Return effective and overridden generation options for one job.

        Args:
            job_id: Job identifier.

        Returns:
            Dictionary of job generation options.
        """
        return self.job_settings.get_job_options(job_id)

    def set_job_options(self, job_id: str, overrides: dict[str, Any]) -> dict[str, Any]:
        """Update per-job generation option overrides.

        Args:
            job_id: Job identifier.
            overrides: Option overrides dictionary.

        Returns:
            Updated job generation options dictionary.
        """
        return self.job_settings.set_job_options(job_id, overrides)

    def _course(self, code: str) -> Course:
        """Load a course or raise.

        Args:
            code: Course code.

        Returns:
            The course.

        Raises:
            CourseNotFoundError: When the course does not exist.
        """
        course = self.course_repo.get_course(code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {code}")
        return course

    def get_options(self, code: str) -> dict[str, Any]:
        """Return a course's generation options and the allowed values.

        Args:
            code: Course code.

        Returns:
            Dictionary with `options` (current values) and `choices` (allowed values; None = boolean).
        """
        course = self._course(code)
        options = dataclasses.asdict(course.generation_options)
        options.update(
            language=course.language,
            mock_exam_questions=course.mock_exam_questions,
            exam_date=course.exam_date or "",
        )
        choices = option_choices()
        choices.update(
            language=list(LANGUAGES),
            mock_exam_questions={"min": MOCK_EXAM_RANGE[0], "max": MOCK_EXAM_RANGE[1]},
            exam_date="date",
        )
        return {"options": options, "choices": choices, "defaults": default_options()}

    def set_options(self, code: str, changes: dict[str, Any]) -> dict[str, Any]:
        """Validate and store option changes; they apply to generations started afterwards.

        Args:
            code: Course code.
            changes: Option name to new value.

        Returns:
            The updated options in the same shape as `get_options`.

        Raises:
            ValueError: On an unknown option or a disallowed value.
        """
        course = self._course(code)
        changes = dict(changes)
        language = changes.pop("language", course.language)
        mock = changes.pop("mock_exam_questions", course.mock_exam_questions)
        exam_date = str(changes.pop("exam_date", course.exam_date or "") or "").strip() or None
        if exam_date is not None:
            try:
                date.fromisoformat(exam_date)
            except ValueError as err:
                raise InvalidInputError("考試日期格式要像 2026-12-20") from err
        if language not in LANGUAGES:
            raise InvalidInputError(f"語言只能是：{'、'.join(LANGUAGES)}")
        if (
            not isinstance(mock, int)
            or isinstance(mock, bool)
            or not MOCK_EXAM_RANGE[0] <= mock <= MOCK_EXAM_RANGE[1]
        ):
            raise InvalidInputError(f"模擬考題數必須是 {MOCK_EXAM_RANGE[0]} 到 {MOCK_EXAM_RANGE[1]} 的整數")
        updated = merge_generation_options(course.generation_options, changes)
        self.course_repo.update_generation_options(code, updated)
        if (language, mock, exam_date) != (course.language, course.mock_exam_questions, course.exam_date):
            self.course_repo.update_course_basics(code, language, mock, exam_date)
        logger.info("Updated generation options for %s: %s", code, sorted(changes))
        return self.get_options(code)

    def copy_options(self, code: str, targets: list[str]) -> dict[str, Any]:
        """Copy one course's options, language, and mock exam count to other courses.

        Each target course keeps its own exam date.

        Args:
            code: Source course code.
            targets: List of target course codes.

        Returns:
            Dictionary naming the source, updated targets, and copied values.

        Raises:
            CourseNotFoundError: If source or any target course does not exist.
            ValueError: If no valid target courses are specified.
        """
        source = self._course(code)
        clean_targets = list(dict.fromkeys(t.strip() for t in targets if t.strip() and t.strip() != code))
        if not clean_targets:
            raise InvalidInputError("至少要選一門其他課程")
        target_courses = [self._course(t) for t in clean_targets]
        for target in target_courses:
            self.course_repo.update_generation_options(target.code, source.generation_options)
            self.course_repo.update_course_basics(
                target.code, source.language, source.mock_exam_questions, target.exam_date
            )
        logger.info("Copied options from %s to %s", code, clean_targets)
        return {
            "source": code,
            "copied_to": clean_targets,
            "options": dataclasses.asdict(source.generation_options),
            "language": source.language,
            "mock_exam_questions": source.mock_exam_questions,
        }

    def get_artifact_selection(self, code: str) -> dict[str, Any]:
        """Return which artifact types a course generates, with labels for every choice.

        Args:
            code: Course code.

        Returns:
            Dictionary with `chapter` and `course` (selected type values) and `choices`
            (type value and label for each scope).
        """
        course = self._course(code)
        types = {j.artifact_type.value for j in generate_jobs_for_course(course)}
        if course.selected_chapter_artifacts or course.selected_course_artifacts:
            types = set(course.selected_chapter_artifacts) | set(course.selected_course_artifacts)
        disabled_vals = {t.value for t in DISABLED_ARTIFACT_TYPES}
        return {
            "chapter": [t for t in CHAPTER_TYPES if t in types],
            "course": [t for t in COURSE_TYPES if t in types],
            "choices": {
                "chapter": [
                    {"value": t, "label": label_for(t)} for t in CHAPTER_TYPES if t not in disabled_vals
                ],
                "course": [
                    {"value": t, "label": label_for(t)} for t in COURSE_TYPES if t not in disabled_vals
                ],
            },
        }

    def set_artifact_selection(self, code: str, chapter: list[str], whole: list[str]) -> dict[str, Any]:
        """Change which artifact types a course generates after it was added.

        Newly chosen types are queued (skipped jobs of that type are revived); unchosen types have
        their unstarted jobs skipped. Finished outputs are never deleted.

        Args:
            code: Course code.
            chapter: Per-lecture artifact type values to generate.
            whole: Course-wide artifact type values to generate.

        Returns:
            Counts of queued, revived and skipped jobs plus the new selection.

        Raises:
            ValueError: When a value is not a known type of the right scope.
        """
        bad = [t for t in chapter if t not in CHAPTER_TYPES] + [t for t in whole if t not in COURSE_TYPES]
        if bad:
            raise InvalidInputError(f"產出類型不存在或範圍不對：{'、'.join(bad)}")
        before = self.get_artifact_selection(code)
        old = set(before["chapter"]) | set(before["course"])
        new = set(chapter) | set(whole)
        self.course_repo.update_artifact_selection(code, list(chapter), list(whole))
        removed, added = sorted(old - new), sorted(new - old)
        skipped = self.queue_repo.set_types_status(code, removed, UNSTARTED, JobStatus.SKIPPED)
        revived = self.queue_repo.set_types_status(code, added, [JobStatus.SKIPPED], JobStatus.PENDING)
        course = self._course(code)
        AdoptOutputsService(self.config, self.course_repo, self.queue_repo).adopt_existing_outputs(
            code, dry_run=False
        )
        queued = self.queue_repo.enqueue_jobs(
            [j for j in generate_jobs_for_course(course) if j.artifact_type.value in new]
        )
        logger.info("Artifact selection for %s: +%s -%s", code, added, removed)
        return {"queued": queued, "revived": revived, "skipped": skipped, **self.get_artifact_selection(code)}

    def set_paused(self, code: str, paused: bool) -> dict[str, Any]:
        """Pause a course (its jobs wait) or start it (its jobs join the running queue).

        Args:
            code: Course code.
            paused: True to pause, False to start.

        Returns:
            Course code and its new paused state.
        """
        self._course(code)
        self.course_repo.set_course_paused(code, paused)
        logger.info("Course %s %s", code, "paused" if paused else "started")
        return {"code": code, "paused": paused}

    def _move_legacy_delete_targets(self, code: str) -> str | None:
        """Move only legacy output/courses and needs_review folders into deleted/.

        Args:
            code: Course code being removed from the database.

        Returns:
            Target archive path when at least one legacy folder moved, else None.
        """
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = self.config.deleted_dir / f"{code}-{stamp}"
        moved: str | None = None
        legacy_output = resolve_course_output_root(self.config.courses_output_dir, code, "")
        sources = [legacy_output, *self.config.needs_review_dir.glob(f"{code}_*")]
        for folder in (f for f in sources if f.exists()):
            target.mkdir(parents=True, exist_ok=True)
            shutil.move(str(folder), str(target / folder.name))
            moved = str(target)
        return moved

    def delete_course(self, code: str) -> dict[str, Any]:
        """Remove an archived course from DB while keeping all study/ files intact.

        Only legacy `output/courses/<code>` and `needs_review/<code>_*` folders are moved
        to `DATA_DIR/deleted/<code>-<time>/` (Refs: ISSUE-065). Active courses are refused.

        Args:
            code: Course code (must already have `status == CourseStatus.ARCHIVED`).

        Returns:
            Removed job count, legacy move target, and counts of removed learning records.
        """
        course = self._course(code)
        if course.status != CourseStatus.ARCHIVED:
            raise ValueError("請先封存課程，封存後才能刪除")
        counts = self.course_repo.count_learning_records(code)
        moved = self._move_legacy_delete_targets(code)
        removed = self.course_repo.delete_course(code)
        logger.info("Deleted archived course %s (%d jobs); legacy moved to %s", code, removed, moved)
        return {
            "code": code,
            "removed_jobs": removed,
            "moved_to": moved,
            "learning_records_removed": counts,
        }

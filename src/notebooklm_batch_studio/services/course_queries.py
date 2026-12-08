"""Course summary rows, detail view, progress and artifact file listing."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.models import Course, JobStatus
from notebooklm_batch_studio.domain.repositories import (
    CourseRepositoryProtocol,
    QueueRepositoryProtocol,
)
from notebooklm_batch_studio.domain.study_hierarchy import (
    resolve_course_output_root,
)
from notebooklm_batch_studio.domain.study_plan import compute_course_study_state
from notebooklm_batch_studio.services.job_views import (
    calc_job_progress,
    format_jobs_data,
    lecture_to_dict,
)
from notebooklm_batch_studio.services.quiz_reader import read_quiz_content
from notebooklm_batch_studio.services.reporter import CourseReporter

logger = logging.getLogger(__name__)


class CourseQueryHelper:
    """Course summary rows, detail view, progress and file listing (composed by BatchStudioService)."""

    def __init__(
        self,
        course_repo: CourseRepositoryProtocol,
        queue_repo: QueueRepositoryProtocol,
        config: AppConfig,
    ) -> None:
        """Initialize with course/queue repositories and app config.

        Args:
            course_repo: Course persistence repository.
            queue_repo: Queue persistence repository.
            config: Application configuration.
        """
        self.course_repo = course_repo
        self.queue_repo = queue_repo
        self.config = config
        self.reporter = CourseReporter(self.config.scratch_kind_dir("outputs"))

    def _course_study_state(self, course: Course) -> str:
        """Compute study progress classification ('not_started', 'in_progress', 'finished').

        Args:
            course: Domain Course entity.

        Returns:
            Study state string.
        """
        done_types = {
            (job.lecture_no, job.artifact_type.value)
            for job in self.queue_repo.list_jobs(course_code=course.code, status=JobStatus.DONE)
        }
        getter = getattr(self.course_repo, "get_study_activity", None)
        activity = getter(course.code) if callable(getter) else (set(), set(), set())
        if not (isinstance(activity, tuple) and len(activity) == 3):
            activity = (set(), set(), set())
        return compute_course_study_state([lec.no for lec in course.lectures], done_types, activity)

    def _build_course_summary_row(self, c: Course) -> dict[str, Any]:
        """Build summary metadata dictionary for a single registered course.

        Args:
            c: Domain Course entity.

        Returns:
            Summary dictionary with queue progress and notebook link.
        """
        counts = self.queue_repo.count_by_status(course_code=c.code)
        raw_counts = {st.value: counts.get(st, 0) for st in JobStatus}
        total_jobs, done_jobs, progress_percent = calc_job_progress(raw_counts)
        notebook_url = f"https://notebook.google.com/notebook/{c.notebook_id}" if c.notebook_id else None
        return {
            "code": c.code,
            "name": c.name,
            "profile": c.profile,
            "lecture_count": len(c.lectures),
            "notebook_id": c.notebook_id,
            "notebook_url": notebook_url,
            "total_jobs": total_jobs,
            "done_jobs": done_jobs,
            "progress_percent": progress_percent,
            "counts": raw_counts,
            "paused": c.paused,
            "status": c.status.value,
            "term": c.term,
            "course_no": c.course_no,
            "study_state": self._course_study_state(c),
        }

    def get_courses_summary(self) -> list[dict[str, Any]]:
        """List summary information for all registered courses with queue progress.

        Returns:
            List of dictionary records containing course metadata, lecture count, and progress.
        """
        return [self._build_course_summary_row(c) for c in self.course_repo.list_courses()]

    def _job_progress(self, course_code: str) -> dict[str, Any]:
        """Summarize a course's job counts and completion percentage.

        Args:
            course_code: Course identifier.

        Returns:
            Dictionary with `total_jobs`, `done_jobs`, `progress_percent`, and per-status `counts`.
        """
        counts = self.queue_repo.count_by_status(course_code=course_code)
        raw_counts = {st.value: counts.get(st, 0) for st in JobStatus}
        total_jobs, done_jobs, progress_percent = calc_job_progress(raw_counts)
        return {
            "total_jobs": total_jobs,
            "done_jobs": done_jobs,
            "progress_percent": progress_percent,
            "counts": raw_counts,
        }

    def get_course_detail(self, course_code: str) -> dict[str, Any]:
        """Retrieve detailed progress, lectures, and artifact job records for a course.

        Args:
            course_code: Course identifier (e.g. 'BIO101').

        Returns:
            Dictionary containing complete course profile, lecture list, and artifact jobs.

        Raises:
            CourseNotFoundError: If course code is not registered.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")

        jobs = self.queue_repo.list_jobs(course_code=course_code)
        course_dir = resolve_course_output_root(
            self.config.courses_output_dir, course.code, course.study_dir
        ).resolve()
        notebook_url = (
            f"https://notebook.google.com/notebook/{course.notebook_id}" if course.notebook_id else None
        )
        return {
            "code": course.code,
            "name": course.name,
            "profile": course.profile,
            "notebook_id": course.notebook_id,
            "notebook_url": notebook_url,
            "source_dir": course.source_dir,
            "mock_exam_questions": course.mock_exam_questions,
            **self._job_progress(course_code),
            "paused": course.paused,
            "status": course.status.value,
            "term": course.term,
            "course_no": course.course_no,
            "lectures": [lecture_to_dict(lec) for lec in course.lectures],
            "jobs": format_jobs_data(jobs, course_dir, self.config.needs_review_dir),
        }

    def list_artifact_files(self, course_code: str, lecture_no: int | None = None) -> list[dict[str, Any]]:
        """List generated deliverable files present on disk for a course.

        Args:
            course_code: Course identifier.
            lecture_no: Optional lecture filter.

        Returns:
            List of file metadata records including filename, relative path, and byte size.
        """
        course = self.course_repo.get_course(course_code)
        study_dir = course.study_dir if course else ""
        course_out = resolve_course_output_root(self.config.courses_output_dir, course_code, study_dir)
        if not course_out.exists():
            return []

        files: list[dict[str, Any]] = []
        prefix = f"{lecture_no:02d}_" if lecture_no is not None else ""
        for path in sorted(course_out.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            rel = path.relative_to(course_out)
            if lecture_no is not None and not rel.parts[0].startswith(prefix):
                continue
            files.append(
                {
                    "filename": path.name,
                    "relative_path": str(rel),
                    "size_bytes": path.stat().st_size,
                    "download_url": f"/api/artifacts/{course_code}/download/{rel}",
                }
            )
        return files

    def generate_summary(self, course_code: str) -> tuple[Path, Path]:
        """Generate summary.md and summary.html for a given course.

        Args:
            course_code: Course identifier.

        Returns:
            Tuple of (summary_md_path, summary_html_path).
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")

        jobs = self.queue_repo.list_jobs(course_code=course_code)
        status_map: dict[tuple[int | None, str], JobStatus] = {
            (j.lecture_no, j.artifact_type.value): j.status for j in jobs
        }
        return self.reporter.generate_summary(course, status_map)

    def get_quiz_content(
        self, course_code: str, lecture_no: int, variant: str, with_answers: bool = False
    ) -> dict[str, Any]:
        """Locate and read generated quiz content for a specific lecture.

        Args:
            course_code: Course code identifier.
            lecture_no: Sequence number of the lecture.
            variant: Quiz variant ('1-基礎', '2-理解', '3-模擬考', 'quiz_1', 'quiz_2', 'quiz_3').
            with_answers: If False, returns questions-only markdown; if True, includes answer key.

        Returns:
            Dictionary containing quiz metadata, question count, and content text.

        Raises:
            CourseNotFoundError: If course does not exist.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")

        return read_quiz_content(
            self.config.courses_output_dir, course, lecture_no, variant=variant, with_answers=with_answers
        )

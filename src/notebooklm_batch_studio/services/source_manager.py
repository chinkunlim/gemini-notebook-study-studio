"""Course source management service: list, upload, and delete Gemini Notebook sources.

Keeps source lifecycle operations separate from `orchestrator.py` and `course_onboarding.py`
so each service module stays concise and focused.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.domain.exceptions import CourseNotFoundError
from notebooklm_batch_studio.domain.models import Course, Lecture
from notebooklm_batch_studio.services.job_views import lecture_to_dict
from notebooklm_batch_studio.services.source_uploads import CourseSourceUploadMixin

if TYPE_CHECKING:
    from notebooklm_batch_studio.config.settings import AppConfig
    from notebooklm_batch_studio.domain.repositories import (
        CourseRepositoryProtocol,
        NotebookLMClientProtocol,
    )

logger = logging.getLogger(__name__)


def _annotate_sources_and_lectures(
    course: Course, remote_sources: list[dict[str, Any]], remote_error: str | None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Cross-reference remote Gemini Notebook sources with registered local lectures.

    Args:
        course: Course domain entity.
        remote_sources: Normalized remote source dictionaries from Gemini Notebook.
        remote_error: Optional error message when remote listing failed.

    Returns:
        Tuple of `(annotated_sources, annotated_lectures)`.
    """
    by_id = {lec.source_id: lec for lec in course.lectures if lec.source_id}
    by_title = {lec.filename: lec for lec in course.lectures}
    remote_ids = {str(src["id"]) for src in remote_sources if src.get("id")}

    annotated_sources: list[dict[str, Any]] = []
    for src in remote_sources:
        lec = by_id.get(str(src.get("id"))) or by_title.get(str(src.get("title")))
        annotated_sources.append(
            {
                **src,
                "lecture_no": lec.no if lec else None,
                "lecture_topic": lec.topic if lec else None,
            }
        )

    lectures_out: list[dict[str, Any]] = []
    for lec in course.lectures:
        row = lecture_to_dict(lec)
        row["in_notebook"] = bool(lec.source_id and (remote_error is not None or lec.source_id in remote_ids))
        lectures_out.append(row)
    return annotated_sources, lectures_out


class CourseSourceMixin(CourseSourceUploadMixin):
    """Mixin providing listing, upload, and deletion of Gemini Notebook sources for a course."""

    if TYPE_CHECKING:
        course_repo: CourseRepositoryProtocol
        notebooklm_client: NotebookLMClientProtocol
        config: AppConfig

        async def _ensure_notebook_id(self, course: Course) -> tuple[str, dict[str, str]]:
            """Resolve or create the Gemini Notebook ID for a course.

            Args:
                course: Domain Course entity.

            Returns:
                Tuple of `(notebook_id, existing_ready_sources)`.
            """
            ...

        async def _check_source_limit(self, course: Course) -> None:
            """Check whether course lecture count fits within account source limit.

            Args:
                course: Domain Course entity.
            """
            ...

        async def _perform_lecture_upload(
            self, course_code: str, notebook_id: str, lec: Lecture, pdf_file: Path
        ) -> None:
            """Upload one local PDF file and wait until ready.

            Args:
                course_code: Course identifier.
                notebook_id: Notebook identifier.
                lec: Target Lecture entity.
                pdf_file: Path to the local PDF file.
            """
            ...

        async def _upload_single_lecture(
            self,
            course: Course,
            notebook_id: str,
            lec: Lecture,
            existing_sources: dict[str, str],
        ) -> None:
            """Upload a single lecture PDF or reuse an existing ready source.

            Args:
                course: Domain Course entity.
                notebook_id: Notebook identifier.
                lec: Target Lecture entity.
                existing_sources: Mapping of source title to source id.
            """
            ...

    def _require_course(self, course_code: str) -> Course:
        """Load a registered course or raise CourseNotFoundError.

        Args:
            course_code: Course identifier.

        Returns:
            Domain Course entity.

        Raises:
            CourseNotFoundError: When the course is not registered.
        """
        course = self.course_repo.get_course(course_code)
        if course is None:
            raise CourseNotFoundError(f"Course not found: {course_code}")
        return course

    def _reconcile_course_sources(self, course: Course, remote_sources: list[dict[str, Any]]) -> Course:
        """Sync local lecture source_ids against the live remote source list.

        Args:
            course: Registered Course entity.
            remote_sources: Sources currently present in Gemini Notebook.

        Returns:
            Refreshed Course entity after reconciliation.
        """
        remote_ids = {str(s["id"]) for s in remote_sources if s.get("id")}
        ready_by_title = {
            str(s["title"]): str(s["id"])
            for s in remote_sources
            if s.get("title") and s.get("status") == "ready"
        }
        changed = False
        for lec in course.lectures:
            changed = self._reconcile_one_lecture(course.code, lec, remote_ids, ready_by_title) or changed
        return self._require_course(course.code) if changed else course

    def _reconcile_one_lecture(
        self,
        course_code: str,
        lec: Lecture,
        remote_ids: set[str],
        ready_by_title: dict[str, str],
    ) -> bool:
        """Reconcile one lecture's source link against remote IDs and ready titles.

        Args:
            course_code: Course identifier.
            lec: Lecture entity.
            remote_ids: Set of remote source IDs present in the notebook.
            ready_by_title: Mapping of ready remote source titles to IDs.

        Returns:
            True if the local lecture record was updated.
        """
        matched_id = ready_by_title.get(lec.filename)
        if lec.source_id and lec.source_id not in remote_ids:
            if matched_id:
                self.course_repo.update_lecture_upload_status(
                    course_code, lec.no, "ready", source_id=matched_id, error_message=None
                )
            else:
                self.course_repo.update_lecture_upload_status(
                    course_code, lec.no, "pending", source_id=None, error_message=None
                )
            return True
        if (not lec.source_id or lec.upload_status != "ready") and matched_id:
            self.course_repo.update_lecture_upload_status(
                course_code, lec.no, "ready", source_id=matched_id, error_message=None
            )
            return True
        return False

    async def list_course_sources(self, course_code: str) -> dict[str, Any]:
        """List remote Gemini Notebook sources and local lecture sync state for a course.

        Args:
            course_code: Course identifier.

        Returns:
            Dictionary containing course metadata, remote sources, local lectures, and any remote error.

        Raises:
            CourseNotFoundError: When the course is not registered.
        """
        course = self._require_course(course_code)
        remote_sources: list[dict[str, Any]] = []
        remote_error: str | None = None
        if course.notebook_id:
            try:
                remote_sources = await self.notebooklm_client.list_sources(course.notebook_id)
                course = self._reconcile_course_sources(course, remote_sources)
            except Exception as err:
                logger.warning("Failed to list sources for %s (%s): %s", course_code, course.notebook_id, err)
                remote_error = str(err)

        sources_out, lectures_out = _annotate_sources_and_lectures(course, remote_sources, remote_error)
        notebook_url = (
            f"https://notebook.google.com/notebook/{course.notebook_id}" if course.notebook_id else None
        )
        return {
            "code": course.code,
            "name": course.name,
            "notebook_id": course.notebook_id,
            "notebook_url": notebook_url,
            "source_dir": course.source_dir,
            "sources": sources_out,
            "lectures": lectures_out,
            "remote_error": remote_error,
        }

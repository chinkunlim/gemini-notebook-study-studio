"""Upload lecture and custom sources to a course notebook and delete them."""

from __future__ import annotations

import base64
import binascii
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from notebooklm_batch_studio.domain.models import Course, Lecture
from notebooklm_batch_studio.domain.path_safety import ensure_within_roots, validate_path_segment
from notebooklm_batch_studio.domain.study_layout import CategoryRole

if TYPE_CHECKING:
    pass

from typing import TYPE_CHECKING

from notebooklm_batch_studio.domain.exceptions import ConflictError, InvalidInputError, NotFoundError

if TYPE_CHECKING:
    from notebooklm_batch_studio.config.settings import AppConfig
    from notebooklm_batch_studio.domain.repositories import (
        CourseRepositoryProtocol,
        NotebookLMClientProtocol,
    )

logger = logging.getLogger(__name__)


class CourseSourceUploadMixin:
    """Upload lecture and custom sources to a notebook and delete them (mixed into CourseSourceMixin)."""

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
            ...

    def _resolve_lecture_and_pdf(self, course: Course, lecture_no: int) -> tuple[Lecture, Path]:
        """Find a course lecture and verify that its local PDF exists.

        Args:
            course: Domain Course entity.
            lecture_no: Sequence number of the lecture.

        Returns:
            Tuple of `(Lecture, Path)` pointing to the readable local PDF.

        Raises:
            ValueError: When `lecture_no` does not belong to `course`.
            FileNotFoundError: When the local lecture PDF does not exist.
        """
        lec = next((item for item in course.lectures if item.no == lecture_no), None)
        if lec is None:
            raise NotFoundError(f"課程 {course.code} 沒有第 {lecture_no} 講")
        rel = lec.relative_path or lec.filename
        pdf_file = Path(course.source_dir) / rel
        if not pdf_file.exists():
            pdf_file = Path(course.source_dir) / lec.filename
        if not pdf_file.exists():
            self.course_repo.update_lecture_upload_status(
                course.code, lec.no, "failed", error_message=f"File not found: {lec.filename}"
            )
            raise FileNotFoundError(f"Lecture PDF not found: {pdf_file}")
        return lec, pdf_file

    async def upload_lecture_source(
        self, course_code: str, lecture_no: int, force: bool = False
    ) -> dict[str, Any]:
        """Upload or re-upload a specific course lecture PDF to Gemini Notebook.

        Args:
            course_code: Course identifier.
            lecture_no: Sequence number of the lecture.
            force: When True, always upload the local PDF even if a source ID is recorded.

        Returns:
            Upload result dictionary with `code`, `notebook_id`, `no`, `upload_status`, and `source_id`.
        """
        course = self._require_course(course_code)
        lec, pdf_file = self._resolve_lecture_and_pdf(course, lecture_no)
        await self._check_source_limit(course)
        notebook_id, existing_sources = await self._ensure_notebook_id(course)

        if force:
            await self._perform_lecture_upload(course.code, notebook_id, lec, pdf_file)
        else:
            await self._upload_single_lecture(course, notebook_id, lec, existing_sources)

        updated = next(
            (item for item in self._require_course(course_code).lectures if item.no == lecture_no),
            lec,
        )
        return {
            "code": course_code,
            "notebook_id": notebook_id,
            "no": lecture_no,
            "filename": updated.filename,
            "upload_status": updated.upload_status,
            "source_id": updated.source_id,
            "error_message": updated.error_message,
        }

    def _resolve_upload_file_path(self, course: Course, raw_path: str) -> Path:
        """Validate a local PDF file path inside allowed filesystem roots.

        Refs: ISSUE-045, ADR-013.

        Args:
            course: Target Course entity whose `study_dir` and `source_dir` are allowed roots.
            raw_path: User-supplied filesystem path string.

        Returns:
            Resolved Path pointing to an existing `.pdf` file.

        Raises:
            PathSafetyError: When path is outside `DATA_DIR`, `STUDY_ROOT_DIR`, or the course's
                registered directories.
            FileNotFoundError: When the target file does not exist.
            ValueError: When the target file is not a `.pdf`.
        """
        roots = (
            self.config.data_dir,
            self.config.study_root_dir,
            Path(course.study_dir) if course.study_dir else None,
            Path(course.source_dir) if course.source_dir else None,
        )
        candidate = ensure_within_roots(Path(raw_path), roots, "file_path")
        if not candidate.exists() or not candidate.is_file():
            raise FileNotFoundError(f"PDF file not found: {raw_path}")
        if candidate.suffix.lower() != ".pdf":
            raise InvalidInputError("只能上傳 .pdf 檔作為來源")
        return candidate

    def _upload_dest_dir(self, course_code: str) -> Path:
        """Resolve upload destination inside `<HANDOUTS>/_uploaded` or `scratch/uploads/<code>`.

        Args:
            course_code: Course identifier.

        Returns:
            Directory path for uploaded custom PDF sources.
        """
        validate_path_segment(course_code, "course_code")
        course = self.course_repo.get_course(course_code)
        if course and course.study_dir:
            return (
                self.config.study_layout.primary_dir(Path(course.study_dir), CategoryRole.HANDOUTS)
                / "_uploaded"
            )
        return self.config.scratch_kind_dir("uploads") / course_code

    def _save_uploaded_base64_pdf(self, course_code: str, filename: str, content_base64: str) -> Path:
        """Decode and store a browser-uploaded PDF under `<HANDOUTS>/_uploaded` or `scratch/uploads`.

        Args:
            course_code: Course identifier.
            filename: Original uploaded filename.
            content_base64: Base64-encoded (or data-URI) PDF payload.

        Returns:
            Path to the written PDF file.

        Raises:
            ValueError: When filename is invalid, base64 is malformed, or content is not a PDF.
        """
        safe_name = Path(str(filename)).name.strip()
        if not safe_name or safe_name.startswith(".") or not safe_name.lower().endswith(".pdf"):
            raise InvalidInputError("檔名必須是有效的 .pdf 檔名")

        raw_b64 = content_base64.strip()
        if raw_b64.startswith("data:") and "," in raw_b64:
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            data = base64.b64decode(raw_b64, validate=True)
        except (binascii.Error, ValueError) as err:
            raise InvalidInputError("PDF 內容不是有效的 base64") from err
        if not data.startswith(b"%PDF"):
            raise InvalidInputError("上傳的檔案不是有效的 PDF")

        dest_dir = self._upload_dest_dir(course_code)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / safe_name
        dest_path.write_bytes(data)
        return dest_path

    def _resolve_payload_pdf_path(self, course: Course, payload: dict[str, Any]) -> Path:
        """Select and validate the PDF file path from an upload payload.

        Args:
            course: Target Course entity.
            payload: Keyword upload fields (`file_path`, `filename`, `content_base64`).

        Returns:
            Resolved Path to the PDF file ready for upload.

        Raises:
            ValueError: When no valid upload source fields were provided.
        """
        if payload.get("file_path"):
            return self._resolve_upload_file_path(course, str(payload["file_path"]))
        if payload.get("filename") and payload.get("content_base64"):
            return self._save_uploaded_base64_pdf(
                course.code, str(payload["filename"]), str(payload["content_base64"])
            )
        raise InvalidInputError("請提供 lecture_no、file_path，或 filename 加 content_base64")

    async def upload_custom_source(self, course_code: str, **payload: Any) -> dict[str, Any]:
        """Upload a lecture PDF, local PDF file, or browser-uploaded PDF to a course's notebook.

        Args:
            course_code: Course identifier.
            **payload: Upload fields (`lecture_no`, `file_path`, `filename`, `content_base64`).

        Returns:
            Dictionary describing the uploaded Gemini Notebook source.

        Raises:
            CourseNotFoundError: When the course is not registered.
            ValueError: When upload inputs are missing or invalid.
            FileNotFoundError: When a specified local file does not exist.
        """
        course = self._require_course(course_code)
        if payload.get("lecture_no") is not None:
            return await self.upload_lecture_source(course_code, int(payload["lecture_no"]), force=True)

        pdf_path = self._resolve_payload_pdf_path(course, payload)
        notebook_id, _ = await self._ensure_notebook_id(course)
        source_id = await self.notebooklm_client.upload_source(notebook_id, str(pdf_path))
        await self.notebooklm_client.wait_source_ready(notebook_id, source_id)
        for lec in course.lectures:
            if lec.filename == pdf_path.name:
                self.course_repo.update_lecture_upload_status(
                    course.code, lec.no, "ready", source_id=source_id, error_message=None
                )
        logger.info("Uploaded source %s (%s) to notebook %s", pdf_path.name, source_id, notebook_id)
        return {
            "code": course_code,
            "notebook_id": notebook_id,
            "source_id": source_id,
            "filename": pdf_path.name,
            "status": "ready",
        }

    def _unlink_deleted_source_lectures(self, course: Course, clean_id: str) -> list[int]:
        """Reset local lectures linked to a deleted Gemini Notebook source back to pending.

        Args:
            course: Domain Course entity.
            clean_id: Deleted remote source identifier.

        Returns:
            Sorted list of unlinked lecture sequence numbers.
        """
        unlinked: list[int] = []
        for lec in course.lectures:
            if lec.source_id == clean_id:
                self.course_repo.update_lecture_upload_status(
                    course.code, lec.no, "pending", source_id=None, error_message=None
                )
                unlinked.append(lec.no)
        return unlinked

    async def delete_course_source(self, course_code: str, source_id: str) -> dict[str, Any]:
        """Delete a source from the course's Gemini Notebook and unlink matching local lectures.

        Args:
            course_code: Course identifier.
            source_id: Remote Gemini Notebook source identifier.

        Returns:
            Dictionary confirming deletion and listing any unlinked lecture numbers.
        """
        course = self._require_course(course_code)
        clean_id = source_id.strip()
        if not clean_id:
            raise InvalidInputError("source_id 不能空白")
        if not course.notebook_id:
            raise ConflictError(f"課程 {course_code} 還沒有連結 Gemini Notebook")

        await self.notebooklm_client.delete_source(course.notebook_id, clean_id)
        unlinked = self._unlink_deleted_source_lectures(course, clean_id)
        logger.info(
            "Deleted source %s from course %s (%s); unlinked lectures=%s",
            clean_id,
            course_code,
            course.notebook_id,
            unlinked,
        )
        return {
            "code": course_code,
            "notebook_id": course.notebook_id,
            "deleted_source_id": clean_id,
            "unlinked_lectures": unlinked,
        }

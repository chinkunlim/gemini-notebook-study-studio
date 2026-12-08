"""Push one or a bundle of QA notes back into the notebook as sources, within the source limit."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import uuid4

from notebooklm_batch_studio.domain.exceptions import (
    ConflictError,
    InvalidInputError,
    NotFoundError,
    SourceLimitExceededError,
)
from notebooklm_batch_studio.domain.models import Course
from notebooklm_batch_studio.domain.notebooklm_protocol import NotebookLMClientProtocol
from notebooklm_batch_studio.domain.qa_notes import (
    CourseQANote,
    QANoteRepositoryProtocol,
)
from notebooklm_batch_studio.services.converters.note_pdf_renderer import render_markdown_to_pdf
from notebooklm_batch_studio.services.qa_notes_formatter import (
    note_to_dict,
    render_note_file_text,
    slugify_note_title,
)

logger = logging.getLogger(__name__)


class QANoteSourcePushHelper:
    """Push one or a bundle of QA notes back into the notebook as sources."""

    def __init__(
        self,
        notes_repo: QANoteRepositoryProtocol,
        notebooklm_client: NotebookLMClientProtocol,
        require_course_fn: Callable[[str], Course],
        upload_pdf_dir_fn: Callable[[Course], Path],
    ) -> None:
        """Initialize with repositories, NotebookLM client, and course helpers.

        Args:
            notes_repo: Q&A note repository.
            notebooklm_client: NotebookLM client protocol implementation.
            require_course_fn: Callable loading a Course or raising CourseNotFoundError.
            upload_pdf_dir_fn: Callable returning the upload PDF directory for a course.
        """
        self.notes_repo = notes_repo
        self.notebooklm_client = notebooklm_client
        self._require_course = require_course_fn
        self._upload_pdf_dir = upload_pdf_dir_fn

    async def _check_upload_capacity(self, course: Course) -> None:
        """Guard against exceeding Gemini Notebook's 50-source limit before pushing notes.

        Args:
            course: Domain Course entity.
        """
        if not course.notebook_id:
            raise ConflictError(f"課程 {course.code} 還沒有連結 Gemini Notebook")
        limit = await self.notebooklm_client.get_source_limit()
        if limit is None:
            return
        sources = await self.notebooklm_client.list_sources(course.notebook_id)
        if len(sources) >= limit:
            raise SourceLimitExceededError(
                f"Notebook for {course.code} already has {len(sources)}/{limit} sources; "
                "use bundle_notes_to_source or remove old sources first"
            )

    async def push_note_to_source(self, course_code: str, note_id: str) -> dict[str, Any]:
        """Render a single note as PDF and upload it to Gemini Notebook as a source.

        Args:
            course_code: Course identifier.
            note_id: Note identifier.

        Returns:
            Updated note dictionary with `uploaded_source_id`.
        """
        course = self._require_course(course_code)
        note = self.notes_repo.get_note(note_id)
        if note is None or note.course_code != course_code:
            raise NotFoundError(f"課程 {course_code} 找不到問答筆記 {note_id}")
        await self._check_upload_capacity(course)

        pdf_dir = self._upload_pdf_dir(course)
        pdf_path = pdf_dir / f"{note.id}_{slugify_note_title(note.title)}.pdf"
        render_markdown_to_pdf(note.title, render_note_file_text(note), pdf_path)

        assert course.notebook_id is not None
        source_id = await self.notebooklm_client.upload_source(course.notebook_id, str(pdf_path))
        await self.notebooklm_client.wait_source_ready(course.notebook_id, source_id)
        note.is_uploaded_as_source = True
        note.uploaded_source_id = source_id
        return note_to_dict(self.notes_repo.upsert_note(note))

    def _collect_bundle_notes(self, course_code: str, note_ids: list[str]) -> tuple[list[CourseQANote], str]:
        """Load valid notes and combine them into one Markdown string for PDF rendering.

        Args:
            course_code: Course identifier.
            note_ids: Note IDs to combine.

        Returns:
            Tuple of `(included notes, combined Markdown text)`.
        """
        parts: list[str] = []
        included: list[CourseQANote] = []
        for nid in note_ids:
            note = self.notes_repo.get_note(nid)
            if note is not None and note.course_code == course_code:
                included.append(note)
                memo = f"\n\n個人備忘：{note.personal_memo}" if note.personal_memo else ""
                parts.append(f"# {note.title}\n\n{note.content_markdown}{memo}\n\n---")
        if not included:
            raise NotFoundError("找不到符合的筆記")
        return included, "\n\n".join(parts)

    async def bundle_notes_to_source(
        self, course_code: str, note_ids: list[str], title: str
    ) -> dict[str, Any]:
        """Bundle multiple Q&A notes into a single PDF and upload once to save source quota.

        Args:
            course_code: Course identifier.
            note_ids: List of note IDs to combine.
            title: Title for the bundled PDF document.

        Returns:
            Dictionary containing `source_id`, `bundled_count`, and `filename`.
        """
        course = self._require_course(course_code)
        if not note_ids:
            raise InvalidInputError("請至少選一則筆記")
        await self._check_upload_capacity(course)

        included, combined_md = self._collect_bundle_notes(course_code, note_ids)
        pdf_dir = self._upload_pdf_dir(course)
        pdf_path = pdf_dir / f"bundle_{slugify_note_title(title)}_{uuid4().hex[:6]}.pdf"
        render_markdown_to_pdf(title, combined_md, pdf_path)

        assert course.notebook_id is not None
        source_id = await self.notebooklm_client.upload_source(course.notebook_id, str(pdf_path))
        await self.notebooklm_client.wait_source_ready(course.notebook_id, source_id)
        for note in included:
            note.is_uploaded_as_source = True
            note.uploaded_source_id = source_id
            self.notes_repo.upsert_note(note)
        return {
            "code": course_code,
            "source_id": source_id,
            "bundled_count": len(included),
            "filename": pdf_path.name,
        }

"""Targeted updates of one course or lecture: basics, name, options, profile, notebook and source ids,
locations.
"""

from __future__ import annotations

import dataclasses
import json
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from notebooklm_batch_studio.adapters.db.models import (
    CourseRecord,
    LectureRecord,
    utc_now,
)
from notebooklm_batch_studio.domain.models import GenerationOptions

logger = logging.getLogger(__name__)


class CourseUpdateHelper:
    """Targeted updates of one course or lecture: basics, name, options (composed by CourseRepository)."""

    def __init__(self, session: Session) -> None:
        """Bind helper to an active database session.

        Args:
            session: SQLAlchemy session.
        """
        self.session = session

    def update_lecture_upload_status(self, code: str, lecture_no: int, status: str, **details: Any) -> None:
        """Update upload state, source ID, and error message for a lecture PDF.

        Args:
            code: Course code.
            lecture_no: Sequence number of the lecture.
            status: Status string (pending, uploading, parsing, ready, failed).
            **details: Optional `source_id` (`str | None`) and `error_message` (`str | None`).
        """
        source_id = details.get("source_id")
        error_message = details.get("error_message")
        stmt = select(LectureRecord).where(LectureRecord.course_code == code, LectureRecord.no == lecture_no)
        record = self.session.scalars(stmt).first()
        if record:
            record.upload_status = status
            if "source_id" in details:
                record.source_id = source_id
            record.error_message = error_message
            self.session.flush()
            self.session.commit()

    def update_course_basics(
        self, code: str, language: str, mock_exam_questions: int, exam_date: str | None = None
    ) -> None:
        """Change a course's output language, mock exam question target and exam date.

        Args:
            code: Course code.
            language: 'zh-TW', 'en' or 'bilingual'.
            mock_exam_questions: Target number of questions in the course mock exam.
            exam_date: 'YYYY-MM-DD', or None for no date.
        """
        record = self.session.get(CourseRecord, code)
        if record:
            record.language = language
            record.mock_exam_questions = mock_exam_questions
            record.exam_date = exam_date
            record.updated_at = utc_now()
            self.session.flush()
            self.session.commit()

    def update_lecture_location(self, code: str, lecture_no: int, category: str, relative_path: str) -> bool:
        """Point a lecture at its moved PDF; number, hash and upload state stay (Refs: SPEC-018).

        Args:
            code: Course code.
            lecture_no: Lecture number.
            category: New top-level category folder name.
            relative_path: New path relative to the course folder.

        Returns:
            True when a lecture row was updated.
        """
        stmt = select(LectureRecord).where(LectureRecord.course_code == code, LectureRecord.no == lecture_no)
        record = self.session.scalars(stmt).first()
        if record is None:
            return False
        record.category = category
        record.relative_path = relative_path
        self.session.commit()
        return True

    def update_course_name(self, code: str, name: str) -> bool:
        """Change only a course's display name (Refs: SPEC-016).

        Args:
            code: Course code.
            name: New display name (already validated by the caller).

        Returns:
            True when the course exists and was updated.
        """
        record = self.session.get(CourseRecord, code)
        if record is None:
            return False
        record.name = name
        record.updated_at = utc_now()
        self.session.commit()
        return True

    def update_generation_options(self, code: str, options: GenerationOptions) -> None:
        """Store a course's Gemini Notebook generation options.

        Args:
            code: Course code.
            options: Options to persist.
        """
        record = self.session.get(CourseRecord, code)
        if record:
            record.generation_options = json.dumps(dataclasses.asdict(options))
            record.updated_at = utc_now()
            self.session.flush()
            self.session.commit()

    def update_notebook_id(self, code: str, notebook_id: str) -> None:
        """Update the linked Gemini Notebook notebook ID for a course.

        Args:
            code: Course code.
            notebook_id: Google Gemini Notebook notebook ID.
        """
        record = self.session.get(CourseRecord, code)
        if record:
            record.notebook_id = notebook_id
            record.updated_at = utc_now()
            self.session.flush()
            self.session.commit()

    def update_lecture_source_id(self, code: str, lecture_no: int, source_id: str) -> None:
        """Update the Gemini Notebook source ID for a lecture.

        Args:
            code: Course code.
            lecture_no: Sequence number of the lecture.
            source_id: Uploaded source ID from Gemini Notebook.
        """
        stmt = select(LectureRecord).where(LectureRecord.course_code == code, LectureRecord.no == lecture_no)
        record = self.session.scalars(stmt).first()
        if record:
            record.source_id = source_id
            self.session.flush()
            self.session.commit()

    def update_profile(self, code: str, profile: str) -> None:
        """Update the active profile for a course.

        Args:
            code: Course code.
            profile: New profile string.
        """
        record = self.session.get(CourseRecord, code)
        if record:
            record.profile = profile
            record.updated_at = utc_now()
            self.session.flush()
            self.session.commit()

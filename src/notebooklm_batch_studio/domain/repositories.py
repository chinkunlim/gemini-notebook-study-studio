"""Domain repository protocols: abstract interfaces decoupling services from storage adapters.

`NotebookLMClientProtocol` lives in `notebooklm_protocol.py` and is re-exported here.
"""

from __future__ import annotations

from typing import Any, Protocol

from notebooklm_batch_studio.domain.models import (
    Course,
    CourseStatus,
    GenerationOptions,
    QuizAttempt,
    QuizMistake,
)
from notebooklm_batch_studio.domain.notebooklm_protocol import (
    NotebookLMClientProtocol as NotebookLMClientProtocol,
)
from notebooklm_batch_studio.domain.queue_repository_protocol import (
    QueueRepositoryProtocol as QueueRepositoryProtocol,
)


class OllamaClientProtocol(Protocol):
    """Abstract interface for local Ollama text generation."""

    def is_available(self) -> bool:
        """Check whether Ollama endpoint is reachable.

        Returns:
            True if service is ready, False otherwise.
        """
        ...

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """Generate text completion from model.

        Args:
            prompt: User prompt content.
            system_prompt: Optional system prompt context.

        Returns:
            Generated text response.
        """
        ...


class CourseRepositoryProtocol(Protocol):
    """Abstract interface for course and lecture storage."""

    def save_course(self, course: Course) -> None:
        """Persist or update course details.

        Args:
            course: Domain course entity to persist.
        """
        ...

    def get_course(self, code: str) -> Course | None:
        """Retrieve course by code.

        Args:
            code: The unique course code (e.g. BIO101).

        Returns:
            The domain Course entity, or None if not found.
        """
        ...

    def list_courses(self, status: CourseStatus | None = None) -> list[Course]:
        """List registered courses, optionally filtered by lifecycle status.

        Args:
            status: Optional `CourseStatus` filter.

        Returns:
            List of domain Course entities.
        """
        ...

    def update_artifact_selection(self, code: str, chapter: list[str], whole: list[str]) -> None:
        """Replace a course's chosen per-lecture and course-wide artifact types.

        Args:
            code: Course code.
            chapter: Per-lecture artifact type values.
            whole: Course-wide artifact type values.
        """
        ...

    def delete_course(self, code: str) -> int:
        """Delete a course and its local records (Gemini Notebook untouched).

        Args:
            code: Course code.

        Returns:
            Number of jobs removed.
        """
        ...

    def count_learning_records(self, code: str) -> dict[str, int]:
        """Count removable learning records per table for a course.

        Args:
            code: Course code.

        Returns:
            Mapping of table name to record count.
        """
        ...

    def set_course_paused(self, code: str, paused: bool) -> None:
        """Pause or resume one course in the queue.

        Args:
            code: Course code.
            paused: True to hold its jobs.
        """
        ...

    def update_course_basics(
        self, code: str, language: str, mock_exam_questions: int, exam_date: str | None = None
    ) -> None:
        """Change a course's output language, mock exam question target and exam date.

        Args:
            code: Course code.
            language: Output language.
            mock_exam_questions: Mock exam question target.
            exam_date: 'YYYY-MM-DD' or None.
        """
        ...

    def update_generation_options(self, code: str, options: GenerationOptions) -> None:
        """Store a course's Gemini Notebook generation options.

        Args:
            code: Course code.
            options: Options to persist.
        """
        ...

    def get_study_activity(
        self, code: str
    ) -> tuple[set[tuple[int | None, str]], set[tuple[int | None, str]], set[int | None]]:
        """Summarize student progress marks, quiz attempts, and flashcard reviews for a course.

        Args:
            code: Course code.

        Returns:
            Tuple of (study_marks, attempted_quizzes, reviewed_flashcard_lectures).
        """
        ...

    def update_notebook_id(self, code: str, notebook_id: str) -> None:
        """Update linked Gemini Notebook notebook ID.

        Args:
            code: Course code.
            notebook_id: Google Gemini Notebook notebook ID.
        """
        ...

    def update_lecture_source_id(self, code: str, lecture_no: int, source_id: str) -> None:
        """Update the Gemini Notebook source ID for a lecture.

        Args:
            code: Course code.
            lecture_no: Sequence number of the lecture.
            source_id: Uploaded source ID from Gemini Notebook.
        """
        ...

    def update_profile(self, code: str, profile: str) -> None:
        """Update the artifact generation profile for a course.

        Args:
            code: Course code.
            profile: New profile name (e.g. 'full', 'quiz-only', 'exam-prep').
        """
        ...

    def update_lecture_upload_status(self, code: str, lecture_no: int, status: str, **details: Any) -> None:
        """Update upload state, source ID, and error message for a lecture PDF.

        Args:
            code: Course code.
            lecture_no: Sequence number of the lecture.
            status: Status string (pending, uploading, parsing, ready, failed).
            **details: Optional `source_id` (`str | None`) and `error_message` (`str | None`).
        """
        ...


class StudyRepositoryProtocol(Protocol):
    """Abstract interface for student study progress, quiz submissions, and mistake tracking."""

    def record_attempt(self, attempt: QuizAttempt) -> None:
        """Persist a completed quiz attempt along with any mistake records.

        Args:
            attempt: Domain QuizAttempt entity containing mistakes.
        """
        ...

    def list_attempts(self, course_code: str, lecture_no: int | None = None) -> list[QuizAttempt]:
        """List quiz attempts for a course or lecture.

        Args:
            course_code: Course code.
            lecture_no: Optional lecture number filter.

        Returns:
            List of domain QuizAttempt entities.
        """
        ...

    def list_mistakes(
        self, course_code: str, lecture_no: int | None = None, only_unresolved: bool = True
    ) -> list[QuizMistake]:
        """List recorded mistakes for a course or lecture.

        Args:
            course_code: Course code.
            lecture_no: Optional lecture number filter.
            only_unresolved: Whether to include only unresolved mistakes.

        Returns:
            List of domain QuizMistake entities.
        """
        ...

    def resolve_mistake(self, mistake_id: str) -> bool:
        """Mark a quiz mistake as resolved.

        Args:
            mistake_id: UUID of the mistake record.

        Returns:
            True if updated, False if not found.
        """
        ...


class PreferencesRepositoryProtocol(Protocol):
    """Storage for web preferences (key-value text pairs)."""

    def all(self) -> dict[str, str]:
        """Return every stored preference.

        Returns:
            Mapping of key to value.
        """
        ...

    def apply(self, changes: dict[str, str | None]) -> None:
        """Save and delete preferences in one transaction (None deletes the key).

        Args:
            changes: Mapping of key to new value, or None to delete it.
        """
        ...

    def delete_except(self, keep: list[str]) -> int:
        """Delete every preference except the listed keys.

        Args:
            keep: Keys to keep.

        Returns:
            Number of deleted preferences.
        """
        ...

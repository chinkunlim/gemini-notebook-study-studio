"""Storage contract for the study plan: step marks, spaced-repetition items, saved explanations.

Split from study_plan_service so each module keeps room to grow (SPEC-030 R8).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Protocol

from notebooklm_batch_studio.domain.study_plan import (
    ReviewItem,
)

logger = logging.getLogger(__name__)


class ReviewStoreProtocol(Protocol):
    """Storage the study plan needs for progress marks and review items."""

    def mark_step(self, course_code: str, lecture_no: int | None, step: str, done: bool) -> None:
        """Mark a step done or not done.

        Args:
            course_code: Course code.
            lecture_no: Lecture number or None.
            step: Step key.
            done: Whether it is done.
        """
        ...

    def list_steps(self, course_code: str) -> set[tuple[int | None, str]]:
        """List done steps.

        Args:
            course_code: Course code.

        Returns:
            Set of (lecture number, step).
        """
        ...

    def get_item(self, item_id: str) -> ReviewItem | None:
        """Load a review item.

        Args:
            item_id: Item id.

        Returns:
            The item or None.
        """
        ...

    def save_item(self, item: ReviewItem) -> None:
        """Insert or update a review item.

        Args:
            item: Review item.
        """
        ...

    def due_items(self, course_code: str, now: datetime, lecture_no: int | None = None) -> list[ReviewItem]:
        """List due items.

        Args:
            course_code: Course code.
            now: Current time.
            lecture_no: Optional lecture filter.

        Returns:
            Due items.
        """
        ...

    def reviewed_lectures(self, course_code: str, kind: str) -> set[int | None]:
        """Lectures with at least one reviewed item of a kind.

        Args:
            course_code: Course code.
            kind: Item kind.

        Returns:
            Lecture numbers.
        """
        ...

    def count_due(self, course_code: str, now: datetime) -> dict[str, int]:
        """Count due items per kind.

        Args:
            course_code: Course code.
            now: Current time.

        Returns:
            Kind to count.
        """
        ...

    def save_explanation(
        self, course_code: str, lecture_no: int | None, question_key: str, **content: Any
    ) -> None:
        """Save an explanation.

        Args:
            course_code: Course code.
            lecture_no: Lecture number or None.
            question_key: Hash of the question.
            **content: Must supply `question` and `answer_md`.
        """
        ...

    def get_explanation(self, course_code: str, question_key: str) -> dict[str, object] | None:
        """Load a saved explanation.

        Args:
            course_code: Course code.
            question_key: Hash of the question.

        Returns:
            Saved explanation or None.
        """
        ...

    def list_explanations(self, course_code: str, lecture_no: int | None = None) -> list[dict[str, object]]:
        """List saved explanations.

        Args:
            course_code: Course code.
            lecture_no: Optional lecture filter.

        Returns:
            Saved explanations.
        """
        ...

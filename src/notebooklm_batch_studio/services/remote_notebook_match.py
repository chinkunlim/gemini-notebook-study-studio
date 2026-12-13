"""Rank existing Gemini Notebook titles by similarity to a registered course (SPEC-040)."""

from __future__ import annotations

import logging
import re
from typing import Any

from notebooklm_batch_studio.domain.models import Course

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]{2,}", re.IGNORECASE)


def _score_notebook(title: str, course: Course) -> int:
    """Compute a similarity score between a remote notebook title and a course.

    Args:
        title: Remote notebook title.
        course: Registered Course domain entity.

    Returns:
        Integer similarity score (higher means more similar; >= 40 is considered matched).
    """
    low = title.strip().lower()
    if not low:
        return 0
    expected = (
        course.name
        if course.code == course.name or course.code in course.name
        else f"[{course.code}] {course.name}"
    ).lower()
    if low == expected:
        return 100
    score = 0
    for ident in (course.code, course.course_no):
        clean = (ident or "").strip().lower()
        if clean and clean in low:
            score = max(score, 80)
    for label in (course.name, course.subject):
        clean_label = (label or "").strip().lower()
        if clean_label and clean_label in low:
            score = max(score, 65)
        elif clean_label:
            tokens = {t.lower() for t in _TOKEN_RE.findall(clean_label) if len(t) >= 2}
            hits = sum(1 for t in tokens if t in low)
            if hits:
                score = max(score, min(55, 25 + hits * 15))
    return score


def rank_similar_notebooks(notebooks: list[dict[str, Any]], course: Course) -> list[dict[str, Any]]:
    """Sort remote notebooks by descending similarity to a course.

    Args:
        notebooks: Raw notebook dicts returned by `list_notebooks()`.
        course: Target Course entity.

    Returns:
        Sorted list of notebook dicts annotated with `score` and `matched`.
    """
    ranked: list[dict[str, Any]] = []
    for nb in notebooks:
        title = str(nb.get("title") or "")
        score = _score_notebook(title, course)
        ranked.append({**nb, "score": score, "matched": score >= 40})
    ranked.sort(key=lambda item: (-int(item["score"]), str(item.get("title") or "").lower()))
    return ranked

"""Rank existing Gemini Notebook titles by similarity to a registered course (SPEC-040)."""

from __future__ import annotations

import logging
import re
from typing import Any

from notebooklm_batch_studio.domain.models import Course

logger = logging.getLogger(__name__)

_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
_ASCII_TOKEN_RE = re.compile(r"[a-z0-9]{2,}", re.IGNORECASE)


def _tokens_for(text: str) -> set[str]:
    """Extract ASCII words and 2-char CJK bigrams for fuzzy title matching.

    Args:
        text: Course name or subject string.

    Returns:
        Set of lowercase tokens/bigrams.
    """
    tokens = {t.lower() for t in _ASCII_TOKEN_RE.findall(text)}
    for run in _CJK_RUN_RE.findall(text):
        tokens.add(run)
        for idx in range(len(run) - 1):
            tokens.add(run[idx : idx + 2])
    return tokens


def expected_notebook_title(course: Course) -> str:
    """Return the canonical Gemini Notebook title for a course.

    Args:
        course: Course domain entity.

    Returns:
        Canonical title such as `[115-1_CP30210] 心理學研究法`.
    """
    return (
        course.name
        if course.code == course.name or course.code in course.name
        else f"[{course.code}] {course.name}"
    )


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
    expected = expected_notebook_title(course).lower()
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
            tokens = _tokens_for(clean_label)
            hits = sum(1 for t in tokens if t in low)
            if hits:
                term_bonus = 10 if (course.term and course.term.lower() in low) else 0
                score = max(score, min(60, 25 + hits * 10 + term_bonus))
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

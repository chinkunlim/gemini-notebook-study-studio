"""Views, repository contract and file helpers behind the learning record (SPEC-014, SPEC-030 R8)."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

from notebooklm_batch_studio.domain.qa_notes import QANoteRepositoryProtocol
from notebooklm_batch_studio.domain.repositories import (
    QueueRepositoryProtocol,
    StudyRepositoryProtocol,
)
from notebooklm_batch_studio.services.literature.protocols import LiteratureRepoProtocol

logger = logging.getLogger(__name__)


class LearningActivityRepoProtocol(Protocol):
    """Subset of LearningRepository needed for cross-term activity and memory estimates."""

    def activity_times(self, course_code: str) -> list[datetime]:
        """Return activity timestamps for a course.

        Args:
            course_code: Course code.

        Returns:
            List of timezone-aware timestamps.
        """
        ...

    def memory_signals(self, course_code: str) -> dict[int | None, dict[str, list[Any]]]:
        """Return per-lecture quiz and flashcard history for memory decay scoring.

        Args:
            course_code: Course code.

        Returns:
            Lecture-keyed dictionary containing `quizzes` and `cards` lists.
        """
        ...


@dataclass(frozen=True)
class CategoryFiles:
    """One category role and its discovered relative file paths for a course.

    Attributes:
        role: Semantic role value (e.g. `materials`, `handouts`, `notes`).
        files: Sorted relative file paths under the course folder (symlinks excluded).
    """

    role: str
    files: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CourseRecordView:
    """Cross-term summary of one registered, archived, or unregistered course folder.

    Attributes:
        code: Course code (`<term>_<course_no>` or legacy code).
        name: Human-readable course name.
        term: Academic term label.
        status: `active`, `archived`, or `unregistered`.
        categories: Category file inventories without reading file contents.
        stats: Learning statistics mapping.
        artifacts: Done artifact entries (`lecture_no`, `artifact_type`, `rel_path`).
        study_dir: Absolute course folder (lets the web UI build file paths; Refs: SPEC-016).
    """

    code: str
    name: str
    term: str
    status: str
    categories: list[CategoryFiles]
    stats: dict[str, int | float]
    artifacts: list[dict[str, str]]
    study_dir: str = ""


@dataclass(frozen=True)
class TermRecordView:
    """Learning record grouping all courses and loose non-course entries for one academic term.

    Attributes:
        term: Academic term identifier (e.g. `115-1`).
        courses: Ordered course record views for this term.
        others: Non-course directory/file names directly under `study/<term>/`.
    """

    term: str
    courses: list[CourseRecordView]
    others: list[str]


@dataclass(frozen=True)
class RecordRepos:
    """Bundled read repositories consumed by `LearningRecordService`.

    Attributes:
        queue_repo: Queue repository for done artifacts.
        study_repo: Quiz attempt and mistake repository.
        learning_repo: Activity timestamps and memory signal repository.
        qa_repo: Saved Q&A notes repository.
        literature_repo: Literature reference repository.
    """

    queue_repo: QueueRepositoryProtocol
    study_repo: StudyRepositoryProtocol
    learning_repo: LearningActivityRepoProtocol
    qa_repo: QANoteRepositoryProtocol
    literature_repo: LiteratureRepoProtocol


def estimate_study_minutes(times: list[datetime]) -> int:
    """Estimate active study minutes by clustering timestamps within 30-minute sessions.

    Args:
        times: Activity timestamps (any order).

    Returns:
        Total estimated minutes across clustered sessions.
    """
    if not times:
        return 0
    ordered = sorted(times)
    total = 0
    start = prev = ordered[0]
    for cur in ordered[1:]:
        if cur - prev > timedelta(minutes=30):
            total += max(5, int((prev - start).total_seconds() // 60) + 5)
            start = cur
        prev = cur
    return total + max(5, int((prev - start).total_seconds() // 60) + 5)


def walk_dir_files(course_dir: Path, cat_dir: Path) -> list[str]:
    """Recursively list relative file paths under `cat_dir`, skipping hidden files and symlinks.

    Args:
        course_dir: Parent course study folder.
        cat_dir: Concrete category directory inside `course_dir`.

    Returns:
        Sorted list of POSIX paths relative to `course_dir`.
    """
    if course_dir.is_symlink() or cat_dir.is_symlink() or not cat_dir.is_dir():
        return []
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(cat_dir, topdown=True, followlinks=False):
        base = Path(dirpath)
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and not (base / d).is_symlink())
        for fname in sorted(filenames):
            candidate = base / fname
            if fname.startswith(".") or candidate.is_symlink():
                continue
            found.append(candidate.relative_to(course_dir).as_posix())
    return found


def short_course_label(course: CourseRecordView) -> str:
    """Return display course number/code prefix for Markdown section headings.

    Args:
        course: Rendered course record view.

    Returns:
        Short prefix such as `CP90000` when prefixed with `<term>_`, otherwise `course.code`.
    """
    prefix = f"{course.term}_"
    if course.term and course.code.startswith(prefix):
        return course.code.removeprefix(prefix)
    return course.code

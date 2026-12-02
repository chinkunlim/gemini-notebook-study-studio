"""Contracts and helpers for textbook splitting: PDF and repository ports, chapter bookmark selection,
marker files and preview rows (SPEC-018, SPEC-030 R8).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Protocol

from notebooklm_batch_studio.domain.models import Course
from notebooklm_batch_studio.domain.textbook_sections import (
    TEXTBOOK_MARKER,
    ChapterSection,
    OutlineEntry,
    PageRangeJob,
)
from notebooklm_batch_studio.services.textbook_folders import chapter_folder

logger = logging.getLogger(__name__)


class TextbookPdfProtocol(Protocol):
    """PDF capabilities supplied by the adapter layer."""

    def read_outline(self, pdf: Path) -> tuple[list[OutlineEntry], int]:
        """Return bookmarks and page count.

        Args:
            pdf: Source PDF.

        Returns:
            `(entries, total_pages)`.
        """
        ...

    def write_pages(self, job: PageRangeJob) -> None:
        """Write a page range with chapter-local bookmarks.

        Args:
            job: Source, page range, destination and bookmarks.
        """
        ...


class TextbookRepoProtocol(Protocol):
    """Course persistence needed by the textbook service."""

    def get_course(self, code: str) -> Course | None:
        """Return a course or None.

        Args:
            code: Course code.

        Returns:
            Course or None.
        """
        ...

    def save_course(self, course: Course) -> None:
        """Persist a course and its lectures.

        Args:
            course: Course entity.
        """
        ...

    def update_lecture_location(self, code: str, lecture_no: int, category: str, relative_path: str) -> bool:
        """Point a lecture at a moved PDF.

        Args:
            code: Course code.
            lecture_no: Lecture number.
            category: New category folder.
            relative_path: New course-relative path.

        Returns:
            True when updated.
        """
        ...


def chapter_bookmarks(entries: list[OutlineEntry], section: ChapterSection) -> list[OutlineEntry]:
    """Bookmarks inside a chapter, re-based to chapter pages with a valid nesting.

    Args:
        entries: Whole-book outline.
        section: Chapter range.

    Returns:
        Chapter-relative bookmarks (first level is 1, each step deeper by at most 1).
    """
    inside = [e for e in entries if section.start <= e.page <= section.end and e.title]
    if not inside:
        return []
    base = min(e.level for e in inside)
    out: list[OutlineEntry] = []
    prev = 1
    for idx, entry in enumerate(inside):
        level = 1 if idx == 0 else min(entry.level - base + 1, prev + 1)
        out.append(OutlineEntry(max(level, 1), entry.title, entry.page - section.start + 1))
        prev = max(level, 1)
    return out


def write_marker(folder: Path, source: str, chapters: list[str]) -> None:
    """Create or extend the `.textbook.json` marker of a chapter folder.

    Args:
        folder: Chapter folder.
        source: Original textbook file name ('' when chapters were moved from 02 Handouts).
        chapters: Chapter file names now in the folder.
    """
    marker = folder / TEXTBOOK_MARKER
    data = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else {}
    names = sorted(set(data.get("chapters", [])) | set(chapters))
    payload = {"source": data.get("source") or source, "chapters": names}
    marker.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def is_pdf(path: Path) -> bool:
    """Tell whether `path` is a visible PDF file.

    Args:
        path: Candidate path.

    Returns:
        True for visible `.pdf` files.
    """
    return path.is_file() and not path.name.startswith(".") and path.suffix.lower() == ".pdf"


def textbook_row(course_dir: Path, pdf: Path) -> dict[str, Any]:
    """Describe one textbook PDF and its chapter folder.

    Args:
        course_dir: Course study directory.
        pdf: Textbook PDF in a materials folder.

    Returns:
        `{relative_path, chapters_folder, split}`.
    """
    out = chapter_folder(pdf)
    return {
        "relative_path": pdf.relative_to(course_dir).as_posix(),
        "chapters_folder": out.relative_to(course_dir).as_posix(),
        "split": (out / TEXTBOOK_MARKER).is_file(),
    }


def section_row(section: ChapterSection, status: str) -> dict[str, Any]:
    """Serialize one planned chapter.

    Args:
        section: Detected chapter.
        status: `create` or `exists`.

    Returns:
        `{number, title, start, end, pages, filename, status}`.
    """
    keys = ("number", "title", "start", "end", "pages", "filename")
    return {**{k: getattr(section, k) for k in keys}, "status": status}


def move_row(no: int, src: Path, dest: Path, course_dir: Path) -> dict[str, Any]:
    """Describe one planned chapter move out of `02 Handouts`.

    Args:
        no: Lecture number.
        src: Current PDF path.
        dest: Destination chapter folder.
        course_dir: Course study directory.

    Returns:
        `{no, filename, from, to, status}`; status is `conflict` when the target already exists.
    """
    target = dest / src.name
    return {
        "no": no,
        "filename": src.name,
        "from": src.relative_to(course_dir).as_posix(),
        "to": target.relative_to(course_dir).as_posix(),
        "status": "conflict" if target.exists() else "move",
    }

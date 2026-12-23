"""Split `01 Materials` textbooks into chapter PDFs; move chapters out of `02 Handouts` (SPEC-018)."""

from __future__ import annotations

import logging
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.config.study_layout import CategoryRole, StudyLayout
from notebooklm_batch_studio.domain.exceptions import ConflictError, CourseNotFoundError, NotFoundError
from notebooklm_batch_studio.domain.models import Course
from notebooklm_batch_studio.domain.path_safety import ensure_within_roots, validate_path_segment
from notebooklm_batch_studio.domain.textbook_sections import (
    TEXTBOOK_MARKER,
    ChapterSection,
    OutlineEntry,
    PageRangeJob,
    find_chapter_sections,
)
from notebooklm_batch_studio.services.course_parser import _collect_unique_lectures, uses_textbook_lectures
from notebooklm_batch_studio.services.textbook_folders import chapter_folder, chosen_folder, folder_choices
from notebooklm_batch_studio.services.textbook_split_io import (
    TextbookPdfProtocol,
    TextbookRepoProtocol,
    chapter_bookmarks,
    is_pdf,
    move_row,
    section_row,
    textbook_row,
    write_marker,
)

logger = logging.getLogger(__name__)


class TextbookService:
    """List, split and relocate textbook chapter PDFs for one course without network calls."""

    def __init__(
        self, config: AppConfig, course_repo: TextbookRepoProtocol, pdf_tools: TextbookPdfProtocol
    ) -> None:
        """Bind configuration, repository and PDF adapter.

        Args:
            config: Application configuration (study layout).
            course_repo: Course repository.
            pdf_tools: PDF outline reader / page writer.
        """
        self.config = config
        self.course_repo = course_repo
        self.pdf = pdf_tools

    def _course(self, code: str) -> tuple[Course, Path]:
        """Load a course that has a study folder.

        Args:
            code: Course code.

        Returns:
            `(course, course_dir)`.

        Raises:
            CourseNotFoundError: Unknown course.
            ValueError: Course has no study folder.
        """
        course = self.course_repo.get_course(code)
        if course is None:
            raise CourseNotFoundError(f"找不到課程：{code}")
        if not course.study_dir or not Path(course.study_dir).is_dir():
            raise ValueError(f"課程 {code} 沒有學習資料夾")
        return course, Path(course.study_dir).resolve()

    def _materials_target(self, course_dir: Path) -> Path:
        """Choose the materials folder to write into: plural name unless only a non-empty alias exists.

        Args:
            course_dir: Course study directory.

        Returns:
            Materials directory path (may not exist yet).
        """
        layout = self.config.study_layout
        primary = course_dir / layout.names[CategoryRole.MATERIALS]
        if primary.is_dir():
            return primary
        for alias in layout.category_dirs(course_dir, CategoryRole.MATERIALS):
            if any(not p.name.startswith(".") for p in alias.iterdir()):
                return alias
        return primary

    def list_textbooks(self, code: str) -> list[dict[str, Any]]:
        """List top-level PDFs in the course's materials folders.

        Args:
            code: Course code.

        Returns:
            `[{relative_path, chapters_folder, split}]`.
        """
        _, course_dir = self._course(code)
        mat_dirs = self.config.study_layout.category_dirs(course_dir, CategoryRole.MATERIALS)
        return [textbook_row(course_dir, pdf) for d in mat_dirs for pdf in sorted(d.iterdir()) if is_pdf(pdf)]

    def pending_textbooks(self, codes: list[str]) -> list[dict[str, Any]]:
        """Find textbooks in `01 Materials` with chapters not split yet (Refs: SPEC-020, ISSUE-072).

        Args:
            codes: Course codes to inspect (courses without a study folder are skipped).

        Returns:
            `[{course_code, course_name, relative_path, chapters, existing, error}]`.
        """
        rows: list[dict[str, Any]] = []
        for code in codes:
            try:
                course, course_dir = self._course(code)
            except ValueError as exc:
                logger.warning("Skipping course %s when listing textbooks: %s", code, exc)
                continue
            for book in self.list_textbooks(code):
                row = self._pending_row(course_dir, book)
                pdf = course_dir / book["relative_path"]
                own_split = (pdf.parent / pdf.stem / TEXTBOOK_MARKER).is_file()
                # A marked folder may still miss chapters (only some were moved from 02 Handouts).
                if row["chapters"] > row["existing"] or (row["error"] and not own_split):
                    rows.append({"course_code": code, "course_name": course.name, **row})
        return rows

    def _pending_row(self, course_dir: Path, book: dict[str, Any]) -> dict[str, Any]:
        """Summarize one unsplit textbook: chapter count, chapters already on disk, or why it cannot split.

        Args:
            course_dir: Course study directory.
            book: Row from `list_textbooks`.

        Returns:
            `{relative_path, chapters, existing, error}`.
        """
        pdf = course_dir / book["relative_path"]
        try:
            _, plan = self._plan(pdf, self._suggested_folder(pdf))
        except (OSError, ValueError, RuntimeError) as exc:  # unreadable PDF or no chapter bookmarks
            return {"relative_path": book["relative_path"], "chapters": 0, "existing": 0, "error": str(exc)}
        existing = sum(1 for _, status in plan if status == "exists")
        return {
            "relative_path": book["relative_path"],
            "chapters": len(plan),
            "existing": existing,
            "error": "",
        }

    def _resolve_textbook(self, course_dir: Path, relative_path: str) -> Path:
        """Validate that `relative_path` is a top-level PDF inside a materials folder.

        Args:
            course_dir: Course study directory.
            relative_path: Course-relative path.

        Returns:
            Absolute PDF path.

        Raises:
            ValueError: Path outside materials, not top-level, or not an existing PDF.
        """
        mat_dirs = [
            d.resolve() for d in self.config.study_layout.category_dirs(course_dir, CategoryRole.MATERIALS)
        ]
        pdf = ensure_within_roots(course_dir / relative_path, mat_dirs, "textbook")
        if pdf.parent not in mat_dirs or pdf.suffix.lower() != ".pdf" or not pdf.is_file():
            raise ValueError("只能切割 01 Materials 頂層的 PDF 課本")
        return pdf

    def _plan(self, pdf: Path, out_dir: Path) -> tuple[list[OutlineEntry], list[tuple[ChapterSection, str]]]:
        """Detect chapters and mark each as `create` or `exists`.

        Args:
            pdf: Textbook PDF.
            out_dir: Chapter output folder.

        Returns:
            `(outline, [(section, status)])`.

        Raises:
            ValueError: When the PDF has no chapter bookmarks.
        """
        entries, total = self.pdf.read_outline(pdf)
        sections = find_chapter_sections(entries, total)
        if not sections:
            raise NotFoundError(f"找不到章節書籤：{pdf.name}（沒有書籤的 PDF 目前無法自動切割）")
        existing = {p.name[:5] for p in out_dir.glob("Ch*.pdf")} if out_dir.is_dir() else set()
        return entries, [(s, "exists" if s.filename[:5] in existing else "create") for s in sections]

    def split_textbook(
        self, code: str, relative_path: str, dry_run: bool = True, target_folder: str = ""
    ) -> dict[str, Any]:
        """Preview or write chapter PDFs into `01 Materials/<book>/`; existing chapters are skipped.

        Args:
            code: Course code.
            relative_path: Course-relative textbook path from `list_textbooks`.
            dry_run: Preview only when True.
            target_folder: Chapter folder name chosen by the user; required to apply when the course has
                several chapter folders (SPEC-025 R3).

        Returns:
            `{dry_run, source, output_dir, needs_folder_choice, folder_choices,
            chapters: [{number, title, start, end, pages, filename, status}]}`.

        Raises:
            ValueError: Applying without a needed folder choice, or an invalid choice.
        """
        course, course_dir = self._course(code)
        pdf = self._resolve_textbook(course_dir, relative_path)
        choices = folder_choices(pdf, course_dir)
        out_dir = chosen_folder(pdf, target_folder) if target_folder else self._suggested_folder(pdf)
        if choices and not target_folder and not dry_run:
            raise ValueError("這門課有多個課本資料夾，請先選擇要切割到哪一個")
        entries, plan = self._plan(pdf, out_dir)
        if not dry_run:
            self._write_chapters(pdf, out_dir, entries, plan)
            self._sync_textbook_lectures(course, course_dir)
            logger.info("Split %s into %d chapters for %s", pdf.name, len(plan), code)
        rows = [section_row(s, st) for s, st in plan]
        rel_out = out_dir.relative_to(course_dir).as_posix()
        choice = {"needs_folder_choice": bool(choices) and not target_folder, "folder_choices": choices}
        return {
            "dry_run": dry_run,
            "source": relative_path,
            "output_dir": rel_out,
            **choice,
            "chapters": rows,
        }

    def _suggested_folder(self, pdf: Path) -> Path:
        """Default chapter folder, ranking several marked folders by the book's chapter file names.

        Args:
            pdf: Textbook PDF.

        Returns:
            Suggested chapter folder.
        """
        try:
            names = [s.filename for s in find_chapter_sections(*self.pdf.read_outline(pdf))]
        except (OSError, ValueError, RuntimeError):  # unreadable PDF: _plan reports the real error
            names = []
        return chapter_folder(pdf, names)

    def _write_chapters(
        self, pdf: Path, out_dir: Path, entries: list[OutlineEntry], plan: list[tuple[ChapterSection, str]]
    ) -> None:
        """Write the `create` chapters and refresh the folder marker.

        Args:
            pdf: Textbook PDF.
            out_dir: Chapter output folder.
            entries: Whole-book outline.
            plan: `(section, status)` pairs from `_plan`.
        """
        out_dir.mkdir(exist_ok=True)
        for section in (s for s, status in plan if status == "create"):
            bookmarks = chapter_bookmarks(entries, section)
            self.pdf.write_pages(
                PageRangeJob(pdf, section.start, section.end, out_dir / section.filename, bookmarks)
            )
        write_marker(out_dir, pdf.name, [p.name for p in out_dir.glob("Ch*.pdf")])

    def _sync_textbook_lectures(self, course: Course, course_dir: Path) -> None:
        """Refresh lectures from textbook chapters when the course uses them (keeps upload state).

        Chapters stay the lectures even if a handout PDF sits in `02 Handouts` (SPEC-025 R4a).

        Args:
            course: Registered course.
            course_dir: Course study directory.
        """
        layout = self.config.study_layout
        textbook_only = uses_textbook_lectures(course, layout)
        lectures = _collect_unique_lectures(course_dir, layout=layout, textbook_only=textbook_only)
        if lectures and all(lec.category in layout.all_names(CategoryRole.MATERIALS) for lec in lectures):
            self.course_repo.save_course(replace(course, lectures=lectures))
            logger.info("Synced %d textbook lectures for %s", len(lectures), course.code)

    def relocate_handouts(self, code: str, book_folder: str, dry_run: bool = True) -> dict[str, Any]:
        """Preview or move lecture PDFs from `02 Handouts` into `01 Materials/<book_folder>/`.

        Args:
            code: Course code.
            book_folder: Textbook folder name (single path segment).
            dry_run: Preview only when True.

        Returns:
            `{dry_run, book_folder, destination, moves: [{no, filename, from, to, status}]}`.

        Raises:
            ValueError: When a destination file already exists (apply only).
        """
        course, course_dir = self._course(code)
        folder = validate_path_segment(book_folder.strip(), "book_folder")
        dest = self._materials_target(course_dir) / folder
        handout_names = self.config.study_layout.all_names(CategoryRole.HANDOUTS)
        sources = [
            (lec.no, course_dir / (lec.relative_path or lec.filename))
            for lec in course.lectures
            if lec.category in handout_names
        ]
        moves = [move_row(no, src, dest, course_dir) for no, src in sources if src.is_file()]
        if not dry_run and moves:
            self._apply_moves(code, course_dir, dest, moves)
        rel_dest = dest.relative_to(course_dir).as_posix()
        return {"dry_run": dry_run, "book_folder": folder, "destination": rel_dest, "moves": moves}

    def _apply_moves(self, code: str, course_dir: Path, dest: Path, moves: list[dict[str, Any]]) -> None:
        """Move files, update lecture rows, and write the marker.

        Args:
            code: Course code.
            course_dir: Course study directory.
            dest: Destination chapter folder.
            moves: Planned moves from `relocate_handouts`.

        Raises:
            ValueError: When any destination file already exists.
        """
        conflicts = [m["to"] for m in moves if m["status"] == "conflict"]
        if conflicts:
            raise ConflictError(f"目的地已存在同名檔案，未搬移任何檔案：{', '.join(conflicts)}")
        dest.mkdir(parents=True, exist_ok=True)
        category = dest.parent.name
        for move in moves:
            shutil.move(str(course_dir / move["from"]), str(course_dir / move["to"]))
            self.course_repo.update_lecture_location(code, move["no"], category, move["to"])
        write_marker(dest, "", [m["filename"] for m in moves])
        logger.info("Moved %d chapter PDFs of %s into %s", len(moves), code, dest)


def _unsplit_material_pdfs(course_dir: Path, layout: StudyLayout) -> list[Path]:
    """Return top-level `01 Materials` PDFs that do not yet have a split chapter marker.

    Args:
        course_dir: Course study directory.
        layout: Study category layout configuration.

    Returns:
        Sorted list of unsplit textbook PDF paths.
    """
    mat_dirs = layout.category_dirs(course_dir, CategoryRole.MATERIALS)
    return [
        pdf
        for mat_dir in mat_dirs
        for pdf in sorted(mat_dir.iterdir())
        if is_pdf(pdf) and not (pdf.parent / pdf.stem / TEXTBOOK_MARKER).is_file()
    ]


def preview_unsplit_textbook_chapters(
    course_dir: Path, layout: StudyLayout, pdf_tools: TextbookPdfProtocol
) -> list[dict[str, Any]]:
    """Estimate chapter lectures from unsplit `01 Materials` textbooks without writing to disk.

    Args:
        course_dir: Course study directory.
        layout: Study category layout configuration.
        pdf_tools: PDF outline reader adapter.

    Returns:
        List of synthetic `{no, topic, filename}` chapter dicts.
    """
    chapters: list[dict[str, Any]] = []
    for pdf in _unsplit_material_pdfs(course_dir, layout):
        try:
            entries, total = pdf_tools.read_outline(pdf)
            sections = find_chapter_sections(entries, total)
        except (OSError, ValueError, RuntimeError) as exc:
            logger.warning("Skipping textbook preview for %s: %s", pdf.name, exc)
            continue
        for sec in sections:
            chapters.append({"no": sec.number, "topic": sec.title, "filename": sec.filename})
    return chapters


def auto_split_unsplit_textbooks(
    course_dir: Path, layout: StudyLayout, pdf_tools: TextbookPdfProtocol
) -> int:
    """Split unsplit `01 Materials` textbooks into chapters during new-course onboarding.

    Args:
        course_dir: Course study directory.
        layout: Study category layout configuration.
        pdf_tools: PDF outline reader and page writer adapter.

    Returns:
        Total number of chapter PDFs split or already present in the target folders.
    """
    total_chapters = 0
    for pdf in _unsplit_material_pdfs(course_dir, layout):
        try:
            entries, total = pdf_tools.read_outline(pdf)
            sections = find_chapter_sections(entries, total)
        except (OSError, ValueError, RuntimeError) as exc:
            logger.warning("Auto-split skipped for %s: %s", pdf.name, exc)
            continue
        if not sections:
            logger.warning("Auto-split skipped for %s: no chapter bookmarks found", pdf.name)
            continue
        out_dir = chapter_folder(pdf, [s.filename for s in sections])
        out_dir.mkdir(exist_ok=True)
        existing = {p.name[:5] for p in out_dir.glob("Ch*.pdf")}
        for sec in sections:
            if sec.filename[:5] in existing:
                continue
            pdf_tools.write_pages(
                PageRangeJob(pdf, sec.start, sec.end, out_dir / sec.filename, chapter_bookmarks(entries, sec))
            )
        write_marker(out_dir, pdf.name, [p.name for p in out_dir.glob("Ch*.pdf")])
        total_chapters += len(sections)
        logger.info("Auto-split %s into %d chapters under %s", pdf.name, len(sections), out_dir.name)
    return total_chapters

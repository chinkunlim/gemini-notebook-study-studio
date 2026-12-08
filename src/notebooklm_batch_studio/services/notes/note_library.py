"""Read stitched notes, list chapters, push a note to the notebook and import legacy notes."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Callable

from notebooklm_batch_studio.domain.path_safety import validate_path_segment
from notebooklm_batch_studio.services.notes.note_paths import NotePathResolver
from notebooklm_batch_studio.services.notes.note_sync import (
    find_chapter_note,
    import_legacy_notes,
    list_chapter_notes,
    push_chapter_note_to_source,
)

logger = logging.getLogger(__name__)


class NoteLibraryHelper:
    """Read stitched notes, list chapters, push a note to the notebook, and import legacy notes."""

    def __init__(self, paths: NotePathResolver) -> None:
        """Initialize with a note path resolver.

        Args:
            paths: Course and chapter path resolver.
        """
        self.paths = paths

    def read_stitched_note(
        self,
        course_key: str,
        chapter_id: str,
        study_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Read the stitched Markdown note for a chapter if it exists.

        Args:
            course_key: Course identifier.
            chapter_id: Chapter identifier (e.g. `ch01`).
            study_dir: Optional explicit course study directory.

        Returns:
            Dictionary with `exists`, `path`, and `content`.
        """
        validate_path_segment(chapter_id, "chapter_id")
        course_dir = self.paths.notes_course_dir(course_key, study_dir)
        try:
            target = find_chapter_note(course_dir, chapter_id)
        except FileNotFoundError:
            return {"exists": False, "path": "", "content": ""}
        return {"exists": True, "path": str(target), "content": target.read_text(encoding="utf-8")}

    def list_chapters(self, course_key: str, study_dir: Path | None = None) -> list[dict[str, Any]]:
        """List stitched chapter `.md` notes for a course.

        Args:
            course_key: Course identifier.
            study_dir: Optional explicit course study directory.

        Returns:
            List of chapter note metadata dicts.
        """
        return list_chapter_notes(self.paths.notes_course_dir(course_key, study_dir))

    def push_to_source(
        self,
        course_key: str,
        chapter_id: str,
        notebook_id: str,
        upload_fn: Callable[[str, str], str],
    ) -> dict[str, Any]:
        """Render a chapter `.md` note to PDF and upload it to Gemini Notebook.

        Args:
            course_key: Course identifier.
            chapter_id: Chapter identifier (e.g. `ch01`).
            notebook_id: Target Gemini Notebook ID.
            upload_fn: Synchronous upload callback `(notebook_id, pdf_path) -> source_id`.

        Returns:
            Upload result dictionary with `source_id`.
        """
        validate_path_segment(chapter_id, "chapter_id")
        return push_chapter_note_to_source(
            self.paths.notes_course_dir(course_key), chapter_id, notebook_id, upload_fn
        )

    def import_legacy(
        self,
        source_dir: Path,
        course_key: str,
        overwrite: bool = False,
        study_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Import `.md` notes from a standalone `note-studio` folder into `03 Notes/NoteStudio`.

        Args:
            source_dir: Source folder containing `.md` files.
            course_key: Target course identifier.
            overwrite: Whether to overwrite existing files.
            study_dir: Optional explicit course study directory.

        Returns:
            Import summary dictionary.
        """
        checked_source = self.paths.checked_legacy_source_dir(source_dir)
        return import_legacy_notes(
            checked_source, self.paths.notes_course_dir(course_key, study_dir), overwrite=overwrite
        )

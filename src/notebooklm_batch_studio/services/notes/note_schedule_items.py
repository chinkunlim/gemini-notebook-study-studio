"""Schedule item helpers for the Gemini note scheduler (split from `note_scheduler`).

Builds the JSON item stored in `state/note_schedule.json` for one lecture and turns an
item back into a `ChapterNoteRequest`, resuming only unfinished modules after a quota stop.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.domain.models import Course
from notebooklm_batch_studio.domain.note_pipeline import STANDARD_NOTE_STEPS
from notebooklm_batch_studio.services.notes.note_paths import ChapterNoteRequest

logger = logging.getLogger(__name__)


def iso(dt: datetime) -> str:
    """Format a datetime as ISO text.

    Args:
        dt: Aware datetime.

    Returns:
        ISO 8601 string.
    """
    return dt.isoformat()


def lecture_item(
    course: Course, lecture: Any, *, model: str = "Hydrogen", thinking_level: str = ""
) -> dict[str, Any]:
    """Build one schedule item from a course lecture.

    Args:
        course: Registered course.
        lecture: Lecture entity.
        model: Gemini model name.
        thinking_level: Optional thinking depth.

    Returns:
        Schedule item dictionary.
    """
    chapter_id = f"ch{lecture.no:02d}"
    rel = lecture.relative_path or lecture.filename
    return {
        "id": f"{course.code}:{chapter_id}",
        "course_key": course.code,
        "course_name": course.name,
        "chapter_id": chapter_id,
        "lecture_no": lecture.no,
        "chapter_title": lecture.topic or Path(lecture.filename).stem,
        "pdf_path": str(Path(course.source_dir) / rel) if course.source_dir else "",
        "model": model,
        "thinking_level": thinking_level,
        "notebook_id": course.notebook_id or "",
        "source_ids": [lecture.source_id] if lecture.source_id else [],
        "study_dir": course.study_dir or "",
        "status": "pending",
        "resume_at": None,
        "completed_steps": [],
        "last_error": "",
    }


def request_for(item: dict[str, Any]) -> ChapterNoteRequest:
    """Turn a schedule item into a pipeline request (only unfinished modules after a quota stop).

    Args:
        item: Schedule item.

    Returns:
        ChapterNoteRequest.
    """
    done = set(item.get("completed_steps") or [])
    remaining = [s.step_id for s in STANDARD_NOTE_STEPS if s.step_id not in done] if done else None
    return ChapterNoteRequest(
        course_key=item["course_key"],
        course_name=item["course_name"],
        chapter_id=item["chapter_id"],
        chapter_title=item["chapter_title"],
        pdf_path=Path(item["pdf_path"]) if item.get("pdf_path") else None,
        model=item.get("model") or "Hydrogen",
        thinking_level=item.get("thinking_level") or "",
        prefer_notebook=bool(item.get("prefer_notebook", True)),
        notebook_id=item.get("notebook_id", ""),
        source_ids=list(item.get("source_ids") or []),
        steps_override=remaining,
        study_dir=Path(item["study_dir"]) if item.get("study_dir") else None,
    )

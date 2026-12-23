"""Open and name the Gemini chat used for one chapter (split from `note_pipeline_service`).

Prefers an existing Gemini Web sidebar Notebook, otherwise starts a new chat, applies the
thinking level and model, uploads the chapter PDF, and renames the chat after the first reply.
"""

from __future__ import annotations

import logging
from typing import Any

from notebooklm_batch_studio.domain.note_pipeline import NoteBackend
from notebooklm_batch_studio.services.notes.note_paths import (
    ChapterNoteRequest,
    format_chapter_chat_title,
)

logger = logging.getLogger(__name__)


def prepare_chat(driver: Any, request: ChapterNoteRequest) -> str:
    """Initialize the chat session (preferring an existing sidebar Notebook) and model.

    Args:
        driver: Active generation driver.
        request: Chapter note request.

    Returns:
        Standardized chat title to apply once the first reply creates the sidebar item.
    """
    chat_title = format_chapter_chat_title(request)
    open_nb = getattr(driver, "open_notebook_chat", None)
    opened_notebook = bool(
        request.backend == NoteBackend.GEMINI_WEB
        and getattr(request, "prefer_notebook", True)
        and callable(open_nb)
        and open_nb(request.course_name, request.course_key)
    )
    if not opened_notebook:
        driver.open_chapter_chat(chat_title)
    if request.thinking_level and hasattr(driver, "set_thinking_level"):
        driver.set_thinking_level(request.thinking_level)
    if request.model:
        driver.set_model(request.model)
    if not opened_notebook and request.pdf_path is not None:
        driver.upload_files([request.pdf_path])
    return chat_title


def try_rename_chat(driver: Any, chat_title: str) -> bool:
    """Best-effort post-reply chat rename.

    Args:
        driver: Active generation driver.
        chat_title: Standardized chat title.

    Returns:
        True if the rename succeeded, False otherwise.
    """
    try:
        return bool(driver.rename_chat(chat_title))
    except Exception as exc:
        logger.warning("Post-reply chat rename skipped (%s): %s", chat_title, exc)
        return False

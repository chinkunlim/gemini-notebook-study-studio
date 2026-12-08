"""Artifact generation, listing, renaming, and download helpers for NotebookLMAdapter."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from notebooklm import ReportFormat

from notebooklm_batch_studio.adapters.notebooklm.errors import (
    CONCEPT_EXPLANATION_DIRECTIVE,
    _translate_errors,
    build_language_instruction,
)
from notebooklm_batch_studio.adapters.notebooklm.generation import (
    finish_generation,
    generation_kwargs,
    to_nlm_language,
    to_quiz_difficulty,
)
from notebooklm_batch_studio.domain.exceptions import IncompleteArtifactError

logger = logging.getLogger(__name__)


def _report_format_and_kwargs(report_format: str, instructions: str) -> tuple[ReportFormat, dict[str, Any]]:
    """Build notebooklm-py ReportFormat and instruction kwargs for a report type.

    Args:
        report_format: Logical report format key.
        instructions: Language-prefixed instructions string.

    Returns:
        Tuple of (`ReportFormat`, kwargs dict).
    """
    formats = {"study_guide": ReportFormat.STUDY_GUIDE, "blog_post": ReportFormat.BLOG_POST}
    if report_format == "custom":
        return ReportFormat.CUSTOM, {"custom_prompt": instructions}
    if report_format == "concept_explanation":
        return ReportFormat.CUSTOM, {"custom_prompt": f"{CONCEPT_EXPLANATION_DIRECTIVE}\n\n{instructions}"}
    return formats.get(report_format, ReportFormat.BRIEFING_DOC), {"extra_instructions": instructions}


class ArtifactOperations:
    """Artifact studio generation methods (composed by NotebookLMAdapter)."""

    def __init__(
        self,
        client_factory: Callable[[], Any],
        quota_retry_after_fn: Callable[[], Awaitable[int | None]] | None = None,
    ) -> None:
        """Initialize with a callable that opens a notebooklm-py client context.

        Args:
            client_factory: Zero-arg callable returning an async context manager.
            quota_retry_after_fn: Optional async callable returning seconds until quota resets.
        """
        self._client_factory = client_factory
        self._quota_retry_after_fn = quota_retry_after_fn

    async def quota_retry_after(self) -> int | None:
        """Return seconds until quota resets when configured, else None.

        Returns:
            Seconds until quota resets, or None.
        """
        if self._quota_retry_after_fn is None:
            return None
        return await self._quota_retry_after_fn()

    @_translate_errors
    async def generate_quiz(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, **kwargs: Any
    ) -> str:
        """Generate a quiz from selected sources and wait for it to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: List of source identifiers to generate from.
            prompt: Optional instructional prompt for the quiz generation.
            **kwargs: Optional `difficulty` ('easy'/'medium'/'hard') and `options` (`GenerationOptions`).

        Returns:
            The completed quiz artifact id.
        """
        difficulty = kwargs.get("difficulty")
        options = kwargs.get("options")
        instructions = prompt or "Generate multiple choice questions with 4 options and detailed rationale."
        async with self._client_factory() as client:
            status = await client.artifacts.generate_quiz(
                notebook_id=notebook_id,
                source_ids=source_ids,
                instructions=instructions,
                difficulty=to_quiz_difficulty(difficulty),
                **generation_kwargs("quiz", options),
            )
            return await finish_generation(client, notebook_id, status, label="quiz")

    @_translate_errors
    async def generate_flashcards(
        self,
        notebook_id: str,
        source_ids: list[str],
        prompt: str | None = None,
        options: Any = None,
    ) -> str:
        """Generate flashcards from selected sources and wait for them to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: List of source identifiers to generate from.
            prompt: Optional instructional prompt for flashcards generation.
            options: Course generation options (None = defaults).

        Returns:
            The completed flashcards artifact id.
        """
        instructions = prompt or "Extract key vocabulary, core concepts, and biochemical mechanisms."
        async with self._client_factory() as client:
            status = await client.artifacts.generate_flashcards(
                notebook_id=notebook_id,
                source_ids=source_ids,
                instructions=instructions,
                **generation_kwargs("flashcards", options),
            )
            return await finish_generation(client, notebook_id, status, label="flashcards")

    @_translate_errors
    async def generate_mind_map(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, language: str = "zh-TW"
    ) -> str:
        """Generate a note-backed mind map (synchronous in Gemini Notebook).

        Args:
            notebook_id: The notebook identifier.
            source_ids: List of source identifiers to generate from.
            prompt: Optional instructional prompt for mind map generation.
            language: Course language ('zh-TW', 'en', 'bilingual').

        Returns:
            The id of the note the mind map was saved to.

        Raises:
            IncompleteArtifactError: When Gemini Notebook returned no mind map note.
        """
        instructions = prompt or "Create a detailed hierarchical mind map organizing concepts."
        async with self._client_factory() as client:
            result = await client.artifacts.generate_mind_map(
                notebook_id=notebook_id,
                source_ids=source_ids,
                language=to_nlm_language(language),
                instructions=instructions,
            )
        if not result.note_id:
            raise IncompleteArtifactError("Gemini Notebook returned no mind map note")
        logger.info("Mind map saved as note %s", result.note_id)
        return str(result.note_id)

    @_translate_errors
    async def generate_audio(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, **kwargs: Any
    ) -> str:
        """Generate a Deep Dive audio overview and wait for it to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: List of source identifiers to generate from.
            prompt: Optional customization prompt for audio discussion.
            **kwargs: Optional `language` ('zh-TW'/'en'/'bilingual') and `options` (`GenerationOptions`).

        Returns:
            The completed audio artifact id.
        """
        language = str(kwargs.get("language", "zh-TW"))
        options = kwargs.get("options")
        instructions = prompt or "Discuss key points, mechanisms, and exam takeaways."
        async with self._client_factory() as client:
            status = await client.artifacts.generate_audio(
                notebook_id=notebook_id,
                source_ids=source_ids,
                language=to_nlm_language(language),
                instructions=instructions,
                **generation_kwargs("audio", options),
            )
            return await finish_generation(client, notebook_id, status, label="audio")

    @_translate_errors
    async def generate_report(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, **kwargs: Any
    ) -> str:
        """Generate a report (briefing doc, study guide, blog post, or concept explanation).

        Args:
            notebook_id: The notebook identifier.
            source_ids: Selected source identifiers.
            prompt: Optional custom instructions.
            **kwargs: Optional `language` ('zh-TW'/'en'/'bilingual') and `report_format`.

        Returns:
            The completed report artifact id.
        """
        language = str(kwargs.get("language", "zh-TW"))
        report_format = str(kwargs.get("report_format", "briefing_doc"))
        instructions = build_language_instruction(prompt, language)
        fmt, fmt_kwargs = _report_format_and_kwargs(report_format, instructions)
        async with self._client_factory() as client:
            status = await client.artifacts.generate_report(
                notebook_id=notebook_id,
                report_format=fmt,
                source_ids=source_ids,
                language=to_nlm_language(language),
                **fmt_kwargs,
            )
            return await finish_generation(client, notebook_id, status, label=f"report ({report_format})")

    @_translate_errors
    async def generate_slide_deck(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, **kwargs: Any
    ) -> str:
        """Generate a slide deck and wait for it to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: Selected source identifiers.
            prompt: Optional custom instructions.
            **kwargs: Optional `language` and `options` (`GenerationOptions`).

        Returns:
            The completed slide deck artifact id.
        """
        language = str(kwargs.get("language", "zh-TW"))
        options = kwargs.get("options")
        async with self._client_factory() as client:
            status = await client.artifacts.generate_slide_deck(
                notebook_id=notebook_id,
                source_ids=source_ids,
                language=to_nlm_language(language),
                instructions=build_language_instruction(prompt, language),
                **generation_kwargs("slide_deck", options),
            )
            return await finish_generation(client, notebook_id, status, label="slide deck")

    @_translate_errors
    async def generate_infographic(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, **kwargs: Any
    ) -> str:
        """Generate an infographic and wait for it to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: Selected source identifiers.
            prompt: Optional custom instructions.
            **kwargs: Optional `language` and `options` (`GenerationOptions`).

        Returns:
            The completed infographic artifact id.
        """
        language = str(kwargs.get("language", "zh-TW"))
        options = kwargs.get("options")
        async with self._client_factory() as client:
            status = await client.artifacts.generate_infographic(
                notebook_id=notebook_id,
                source_ids=source_ids,
                language=to_nlm_language(language),
                instructions=build_language_instruction(prompt, language),
                **generation_kwargs("infographic", options),
            )
            return await finish_generation(client, notebook_id, status, label="infographic")

    @_translate_errors
    async def generate_data_table(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, language: str = "zh-TW"
    ) -> str:
        """Generate a comparison data table and wait for it to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: Selected source identifiers.
            prompt: Optional custom instructions.
            language: Course language ('zh-TW', 'en', 'bilingual').

        Returns:
            The completed data table artifact id.
        """
        async with self._client_factory() as client:
            status = await client.artifacts.generate_data_table(
                notebook_id=notebook_id,
                source_ids=source_ids,
                language=to_nlm_language(language),
                instructions=build_language_instruction(prompt, language),
            )
            return await finish_generation(client, notebook_id, status, label="data table")

    @_translate_errors
    async def generate_video(
        self, notebook_id: str, source_ids: list[str], prompt: str | None = None, **kwargs: Any
    ) -> str:
        """Generate a video overview and wait for it to complete.

        Args:
            notebook_id: The notebook identifier.
            source_ids: Selected source identifiers.
            prompt: Optional custom instructions.
            **kwargs: Optional `language` and `options` (`GenerationOptions`).

        Returns:
            The completed video artifact id.
        """
        language = str(kwargs.get("language", "zh-TW"))
        options = kwargs.get("options")
        async with self._client_factory() as client:
            status = await client.artifacts.generate_video(
                notebook_id=notebook_id,
                source_ids=source_ids,
                language=to_nlm_language(language),
                instructions=build_language_instruction(prompt, language),
                **generation_kwargs("video", options),
            )
            return await finish_generation(client, notebook_id, status, label="video", timeout=1800.0)

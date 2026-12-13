"""Chat and source query/deletion helpers composed by `NotebookLMAdapter`."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any

from notebooklm_batch_studio.adapters.notebooklm.errors import _translate_errors

logger = logging.getLogger(__name__)


class NotebookLMSources:
    """Notebook chat, listing, and source management operations."""

    def __init__(self, client_factory: Callable[[], Any]) -> None:
        """Initialize with a callable that opens a notebooklm-py client context.

        Args:
            client_factory: Zero-arg callable returning an async context manager.
        """
        self._client_factory = client_factory

    @_translate_errors
    async def ask(self, notebook_id: str, question: str, source_ids: list[str] | None = None) -> str:
        """Ask the notebook a question grounded in its sources (Gemini Notebook chat).

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Limit the answer to these sources (None = all).

        Returns:
            The answer text.
        """
        async with self._client_factory() as client:
            result = await client.chat.ask(notebook_id, question, source_ids=source_ids)
        return str(result.answer)

    @_translate_errors
    async def ask_in_conversation(
        self, notebook_id: str, question: str, source_ids: list[str] | None, conversation_id: str | None
    ) -> tuple[str, str | None]:
        """Ask a question that continues an earlier chat without changing notebook settings.

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Limit the answer to these sources (None = all).
            conversation_id: Conversation to continue, or None to start one.

        Returns:
            Tuple of `(answer_text, conversation_id)`.
        """
        async with self._client_factory() as client:
            result = await client.chat.ask(
                notebook_id, question, source_ids=source_ids, conversation_id=conversation_id
            )
        return str(result.answer), result.conversation_id

    @_translate_errors
    async def ask_qa(
        self,
        notebook_id: str,
        question: str,
        source_ids: list[str] | None = None,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        """Ask a question grounded in sources and return answer, conversation_id, and references.

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Limit to these sources (None = all).
            conversation_id: Conversation to continue, or None to start one.

        Returns:
            Dictionary containing `answer`, `conversation_id`, and `references`.
        """
        async with self._client_factory() as client:
            result = await client.chat.ask(
                notebook_id, question, source_ids=source_ids, conversation_id=conversation_id
            )
        refs: list[dict[str, Any]] = []
        for r in getattr(result, "references", None) or []:
            refs.append(
                {
                    "source_id": str(getattr(r, "source_id", "")),
                    "citation_number": getattr(r, "citation_number", None),
                    "cited_text": str(getattr(r, "cited_text", "") or ""),
                }
            )
        return {
            "answer": str(result.answer),
            "conversation_id": result.conversation_id,
            "references": refs,
        }

    @_translate_errors
    async def find_notebook_by_title(self, title: str) -> str | None:
        """Find an existing notebook whose title matches exactly.

        Args:
            title: Notebook title, e.g. "[115-1] 研究方法概論".

        Returns:
            The notebook id, or None when there is no such notebook.
        """
        async with self._client_factory() as client:
            notebooks = await client.notebooks.list()
        match = next((nb for nb in notebooks if nb.title == title), None)
        return str(match.id) if match else None

    @_translate_errors
    async def list_notebooks(self) -> list[dict[str, Any]]:
        """List all remote Gemini Notebooks accessible to the signed-in user.

        Returns:
            List of normalized notebook summary dictionaries.
        """
        async with self._client_factory() as client:
            notebooks = await client.notebooks.list()
        items: list[dict[str, Any]] = []
        for nb in notebooks:
            created = getattr(nb, "created_at", None)
            modified = getattr(nb, "modified_at", None)
            items.append(
                {
                    "id": str(nb.id),
                    "title": str(getattr(nb, "title", "") or ""),
                    "sources_count": int(getattr(nb, "sources_count", 0) or 0),
                    "is_owner": bool(getattr(nb, "is_owner", True)),
                    "created_at": created.isoformat() if isinstance(created, datetime) else None,
                    "modified_at": modified.isoformat() if isinstance(modified, datetime) else None,
                }
            )
        return items

    @_translate_errors
    async def get_source_fulltext(
        self, notebook_id: str, source_id: str, output_format: str = "markdown"
    ) -> dict[str, Any]:
        """Fetch the full text of a remote source in markdown or plain text format.

        Args:
            notebook_id: Notebook identifier.
            source_id: Source identifier.
            output_format: Desired format ('markdown' or 'text').

        Returns:
            Dictionary with source_id, title, content, url, and char_count.
        """
        fmt = "markdown" if output_format == "markdown" else "text"
        async with self._client_factory() as client:
            ft = await client.sources.get_fulltext(notebook_id, source_id, output_format=fmt)
        return {
            "source_id": str(getattr(ft, "source_id", source_id)),
            "title": str(getattr(ft, "title", "") or ""),
            "content": str(getattr(ft, "content", "") or ""),
            "url": getattr(ft, "url", None),
            "char_count": int(getattr(ft, "char_count", 0) or 0),
        }

    @_translate_errors
    async def list_ready_sources(self, notebook_id: str) -> dict[str, str]:
        """Map the titles of a notebook's ready sources to their ids.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            Source title to source id, for sources that finished processing.
        """
        async with self._client_factory() as client:
            sources = await client.sources.list(notebook_id)
        return {
            str(s.title): str(s.id) for s in sources if s.title and getattr(s.status, "name", "") == "READY"
        }

    @_translate_errors
    async def list_sources(self, notebook_id: str) -> list[dict[str, Any]]:
        """List all sources currently inside a Gemini Notebook with normalized metadata.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            List of dictionaries containing id, title, status, kind, word_count, and created_at.
        """
        async with self._client_factory() as client:
            sources = await client.sources.list(notebook_id)
        items: list[dict[str, Any]] = []
        for s in sources:
            raw_status = getattr(s.status, "name", str(getattr(s, "status", "UNKNOWN"))).lower()
            raw_kind = getattr(s, "kind", None)
            kind_str = getattr(raw_kind, "value", str(raw_kind)).lower() if raw_kind is not None else "pdf"
            created = getattr(s, "created_at", None)
            items.append(
                {
                    "id": str(s.id),
                    "title": str(s.title or ""),
                    "status": raw_status,
                    "kind": kind_str,
                    "word_count": getattr(s, "word_count", None),
                    "created_at": created.isoformat() if isinstance(created, datetime) else None,
                }
            )
        return items

    @_translate_errors
    async def delete_source(self, notebook_id: str, source_id: str) -> None:
        """Delete a source from an existing Gemini Notebook.

        Args:
            notebook_id: Notebook identifier.
            source_id: Source identifier to remove.
        """
        async with self._client_factory() as client:
            logger.info("Deleting source %s from notebook %s", source_id, notebook_id)
            await client.sources.delete(notebook_id, source_id)
            logger.info("Deleted source %s from notebook %s", source_id, notebook_id)

    @_translate_errors
    async def rename_notebook(self, notebook_id: str, title: str) -> None:
        """Rename a remote Gemini Notebook.

        Args:
            notebook_id: Notebook identifier.
            title: New notebook title.
        """
        async with self._client_factory() as client:
            logger.info("Renaming notebook %s to %s", notebook_id, title)
            await client.notebooks.rename(notebook_id, title)
            logger.info("Renamed notebook %s to %s", notebook_id, title)

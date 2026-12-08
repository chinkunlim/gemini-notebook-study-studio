"""Download, rename, list and delete Gemini Notebook Studio artifacts."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from notebooklm.types import MindMapKind

from notebooklm_batch_studio.adapters.notebooklm.artifact_rows import (
    downloader_name_for_kind,
    serialize_artifact,
)
from notebooklm_batch_studio.adapters.notebooklm.errors import (
    _translate_errors,
)

logger = logging.getLogger(__name__)


class ArtifactFiles:
    """Download, rename, list and delete Studio artifacts (composed by NotebookLMAdapter)."""

    def __init__(self, client_factory: Callable[[], Any]) -> None:
        """Initialize with a callable that opens a notebooklm-py client context.

        Args:
            client_factory: Zero-arg callable returning an async context manager.
        """
        self._client_factory = client_factory

    @_translate_errors
    async def download_artifact(self, kind: str, notebook_id: str, output_path: str, **extra: Any) -> None:
        """Download one specific artifact with the notebooklm-py downloader for its kind.

        Args:
            kind: Downloader suffix (quiz, flashcards, mind_map, audio, report, slide_deck,
                infographic, data_table, video).
            notebook_id: The notebook identifier.
            output_path: Local filesystem destination.
            **extra: Must include `artifact_id` plus any downloader keywords (e.g. `output_format`).
        """
        artifact_id = str(extra.pop("artifact_id", ""))
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        async with self._client_factory() as client:
            logger.info("Downloading %s %s from notebook %s to %s", kind, artifact_id, notebook_id, out)
            downloader = getattr(client.artifacts, f"download_{kind}")
            await downloader(notebook_id, str(out), artifact_id=artifact_id, **extra)

    @_translate_errors
    async def rename_artifact(self, notebook_id: str, artifact_id: str, title: str) -> None:
        """Rename an artifact within Gemini Notebook for readability.

        Args:
            notebook_id: The notebook identifier.
            artifact_id: The artifact identifier to rename.
            title: The new title string (e.g. '[03] Quiz 1-基礎').
        """
        async with self._client_factory() as client:
            logger.info("Renaming artifact %s to '%s' in notebook %s", artifact_id, title, notebook_id)
            try:
                await client.artifacts.rename(notebook_id, artifact_id, title)
            except Exception as err:
                logger.warning("Could not rename artifact %s on Gemini Notebook: %s", artifact_id, err)

    @_translate_errors
    async def rename_mind_map(self, notebook_id: str, note_id: str, title: str) -> None:
        """Rename a note-backed mind map within Gemini Notebook. Refs: ISSUE-011

        Args:
            notebook_id: The notebook identifier.
            note_id: The mind map note identifier.
            title: The new title string.
        """
        async with self._client_factory() as client:
            logger.info("Renaming mind map %s to '%s' in notebook %s", note_id, title, notebook_id)
            await client.mind_maps.rename(
                notebook_id, note_id, title, kind=MindMapKind.NOTE_BACKED, return_object=False
            )

    @_translate_errors
    async def list_artifacts(self, notebook_id: str) -> list[dict[str, Any]]:
        """List all remote artifacts present in a notebook.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            List of dictionary summaries of artifacts.
        """
        async with self._client_factory() as client:
            artifacts = await client.artifacts.list(notebook_id)
        return [serialize_artifact(artifact) for artifact in artifacts]

    @_translate_errors
    async def delete_artifact(self, notebook_id: str, artifact_id: str) -> None:
        """Delete a remote artifact from Gemini Notebook.

        Args:
            notebook_id: Notebook identifier.
            artifact_id: Remote artifact identifier.
        """
        async with self._client_factory() as client:
            logger.info("Deleting remote artifact %s in notebook %s", artifact_id, notebook_id)
            await client.artifacts.delete(notebook_id, artifact_id)

    @_translate_errors
    async def download_artifact_by_kind(
        self, notebook_id: str, artifact_id: str, kind: str, output_path: str
    ) -> str:
        """Download remote artifact using the method matching its kind.

        Args:
            notebook_id: Notebook identifier.
            artifact_id: Artifact identifier.
            kind: Artifact kind string.
            output_path: Target path.

        Returns:
            Target output path string.
        """
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        method_name = downloader_name_for_kind(kind)
        async with self._client_factory() as client:
            await getattr(client.artifacts, method_name)(notebook_id, str(out), artifact_id=artifact_id)
        return str(out)

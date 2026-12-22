"""Gemini Notebook API adapter: encapsulates Gemini Notebook client and maps exceptions to domain errors.

Provides resilient operations for uploading course PDFs, generating quizzes,
flashcards, mind maps, audio overviews, and downloading raw artifacts with
error translation for quota limits and authentication expiration.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from notebooklm import NotebookLMClient

from notebooklm_batch_studio.adapters.notebooklm.artifact_files import ArtifactFiles
from notebooklm_batch_studio.adapters.notebooklm.client_artifacts import ArtifactOperations
from notebooklm_batch_studio.adapters.notebooklm.client_remote_admin import NotebookLMRemoteAdmin
from notebooklm_batch_studio.adapters.notebooklm.client_sources import NotebookLMSources
from notebooklm_batch_studio.adapters.notebooklm.comics import ComicHelper
from notebooklm_batch_studio.adapters.notebooklm.downloads import ArtifactDownloads
from notebooklm_batch_studio.adapters.notebooklm.errors import (
    CONCEPT_EXPLANATION_DIRECTIVE as CONCEPT_EXPLANATION_DIRECTIVE,
)
from notebooklm_batch_studio.adapters.notebooklm.errors import (
    _translate_errors as _translate_errors,
)
from notebooklm_batch_studio.adapters.notebooklm.errors import (
    build_language_instruction as build_language_instruction,
)
from notebooklm_batch_studio.adapters.notebooklm.learning_sites import LearningSiteHelper
from notebooklm_batch_studio.adapters.notebooklm.quota import retry_after_from_usage, usage_to_dict
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.learning_site import SiteRow as SiteRow

logger = logging.getLogger(__name__)


class NotebookLMAdapter:
    """Adapter implementing NotebookLMClientProtocol using official notebooklm-py client.

    Every `generate_*` passes the course output language, checks the returned status, waits for
    completion, and returns the artifact id; downloads take that id so parallel workers never
    fetch another lecture's artifact. Refs: ADR-004
    """

    def __init__(self, config: AppConfig, storage_path: Path | None = None) -> None:
        """Initialize the Gemini Notebook adapter.

        Args:
            config: Application configuration.
            storage_path: Custom path to Playwright storage_state.json file.
        """
        self.config = config
        self.storage_path = storage_path or (
            self.config.notebooklm_home / "profiles" / "default" / "storage_state.json"
        )
        self.files = ArtifactFiles(lambda: self._client())
        self.artifacts = ArtifactOperations(
            lambda: self._client(), quota_retry_after_fn=self.quota_retry_after
        )
        self.downloads = ArtifactDownloads(self.files.download_artifact)
        self.remote_admin = NotebookLMRemoteAdmin(lambda: self._client())
        self.sites = LearningSiteHelper(lambda: self._client(), self.storage_path)
        self.comics = ComicHelper(lambda: self._client(), self.storage_path)
        self.sources = NotebookLMSources(lambda: self._client())

    def _client(self) -> Any:
        """Open a notebooklm-py client from the stored browser session.

        Returns:
            Async context manager yielding a `NotebookLMClient`.
        """
        return NotebookLMClient.from_storage(path=str(self.storage_path))

    def check_auth(self) -> bool:
        """Check whether local authentication credentials exist and are non-empty.

        Returns:
            True if credentials file exists and has content, False otherwise.
        """
        return self.storage_path.exists() and self.storage_path.stat().st_size > 0

    async def quota_retry_after(self) -> int | None:
        """Read the live usage meter and compute seconds until quota resets.

        Returns:
            Seconds until the exhausted window resets, or None if unknown (never raises).
        """
        try:
            async with self._client() as client:
                usage = await client.settings.get_usage()
            return retry_after_from_usage(usage, datetime.now(timezone.utc))
        except Exception as err:
            logger.warning("Could not read Gemini Notebook usage meter: %s", err)
            return None

    @_translate_errors
    async def get_quota_status(self) -> dict[str, Any]:
        """Return the live Gemini Notebook usage meter and account limits.

        Returns:
            Dictionary with usage windows, per-action availability, and notebook/source limits.
        """
        async with self._client() as client:
            usage = await client.settings.get_usage()
            limits = await client.settings.get_account_limits()
        summary = usage_to_dict(usage)
        summary["notebook_limit"] = limits.notebook_limit
        summary["source_limit"] = limits.source_limit
        return summary

    @_translate_errors
    async def get_source_limit(self) -> int | None:
        """Return the maximum number of sources allowed per notebook for this account.

        Returns:
            Source limit, or None when Gemini Notebook does not report it.
        """
        async with self._client() as client:
            limits = await client.settings.get_account_limits()
        return None if limits.source_limit is None else int(limits.source_limit)

    @_translate_errors
    async def create_notebook(self, title: str) -> str:
        """Create a new notebook in Gemini Notebook.

        Args:
            title: The title of the new notebook.

        Returns:
            The created notebook identifier string.
        """
        async with self._client() as client:
            logger.info("Creating notebook: %s", title)
            nb = await client.notebooks.create(title)
            logger.info("Created notebook with ID: %s", nb.id)
            return str(nb.id)

    @_translate_errors
    async def upload_source(self, notebook_id: str, file_path: str) -> str:
        """Upload a PDF source file to an existing notebook.

        Args:
            notebook_id: The notebook identifier.
            file_path: Filesystem path to the local PDF file.

        Returns:
            The uploaded source identifier string.
        """
        pdf_path = Path(file_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF source file does not exist: {file_path}")
        async with self._client() as client:
            logger.info("Uploading source %s to notebook %s", pdf_path.name, notebook_id)
            source = await client.sources.add_file(notebook_id, pdf_path)
            logger.info("Source uploaded: ID=%s", source.id)
            return str(source.id)

    @_translate_errors
    async def wait_source_ready(self, notebook_id: str, source_id: str, timeout_seconds: int = 180) -> None:
        """Wait until an uploaded source is fully processed by Gemini Notebook.

        Args:
            notebook_id: The notebook identifier.
            source_id: The source identifier.
            timeout_seconds: Maximum time to wait in seconds.
        """
        async with self._client() as client:
            logger.info("Waiting for source %s in notebook %s to be ready...", source_id, notebook_id)
            await asyncio.wait_for(
                client.sources.wait_until_ready(notebook_id, source_id), timeout=float(timeout_seconds)
            )
            logger.info("Source %s is ready.", source_id)

    async def ask(self, notebook_id: str, question: str, source_ids: list[str] | None = None) -> str:
        """Ask the notebook a question grounded in its sources.

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Optional source filter.

        Returns:
            Answer text.
        """
        return await self.sources.ask(notebook_id, question, source_ids=source_ids)

    async def ask_in_conversation(
        self,
        notebook_id: str,
        question: str,
        source_ids: list[str] | None = None,
        conversation_id: str | None = None,
    ) -> tuple[str, str | None]:
        """Ask a question within an existing or new conversation.

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Optional source filter.
            conversation_id: Optional conversation identifier.

        Returns:
            Tuple of (answer text, conversation identifier).
        """
        return await self.sources.ask_in_conversation(
            notebook_id, question, source_ids=source_ids, conversation_id=conversation_id
        )

    async def ask_qa(
        self,
        notebook_id: str,
        question: str,
        source_ids: list[str] | None = None,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        """Ask a grounded Q&A question with structured references.

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Optional source filter.
            conversation_id: Optional conversation identifier.

        Returns:
            Dictionary containing answer and references.
        """
        return await self.sources.ask_qa(
            notebook_id, question, source_ids=source_ids, conversation_id=conversation_id
        )

    async def find_notebook_by_title(self, title: str) -> str | None:
        """Find a notebook identifier matching the exact title.

        Args:
            title: Notebook title to search.

        Returns:
            Notebook identifier if found, else None.
        """
        return await self.sources.find_notebook_by_title(title)

    async def list_notebooks(self) -> list[dict[str, Any]]:
        """List all remote Gemini Notebooks.

        Returns:
            List of notebook metadata dictionaries.
        """
        return await self.sources.list_notebooks()

    async def get_source_fulltext(self, notebook_id: str, source_id: str) -> dict[str, Any]:
        """Retrieve full indexed text for a source.

        Args:
            notebook_id: Notebook identifier.
            source_id: Source identifier.

        Returns:
            Dictionary with source title and content.
        """
        return await self.sources.get_source_fulltext(notebook_id, source_id)

    async def list_ready_sources(self, notebook_id: str) -> dict[str, str]:
        """List ready sources keyed by title.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            Mapping from source title to source identifier.
        """
        return await self.sources.list_ready_sources(notebook_id)

    async def list_sources(self, notebook_id: str) -> list[dict[str, Any]]:
        """List all sources in a notebook.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            List of source metadata dictionaries.
        """
        return await self.sources.list_sources(notebook_id)

    async def delete_source(self, notebook_id: str, source_id: str) -> None:
        """Delete a source from a notebook.

        Args:
            notebook_id: Notebook identifier.
            source_id: Source identifier.
        """
        await self.sources.delete_source(notebook_id, source_id)

    async def rename_artifact(self, notebook_id: str, artifact_id: str, title: str) -> None:
        """Rename a generated artifact.

        Args:
            notebook_id: Notebook identifier.
            artifact_id: Artifact identifier.
            title: New artifact title.
        """
        await self.files.rename_artifact(notebook_id, artifact_id, title)

    async def rename_mind_map(self, notebook_id: str, note_id: str, title: str) -> None:
        """Rename a mind map note.

        Args:
            notebook_id: Notebook identifier.
            note_id: Note identifier.
            title: New title.
        """
        await self.files.rename_mind_map(notebook_id, note_id, title)

    async def list_artifacts(self, notebook_id: str) -> list[dict[str, Any]]:
        """List all artifacts in a notebook.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            List of artifact metadata dictionaries.
        """
        return await self.files.list_artifacts(notebook_id)

    async def delete_artifact(self, notebook_id: str, artifact_id: str) -> None:
        """Delete an artifact from a notebook.

        Args:
            notebook_id: Notebook identifier.
            artifact_id: Artifact identifier.
        """
        await self.files.delete_artifact(notebook_id, artifact_id)

    async def download_artifact_by_kind(
        self, notebook_id: str, artifact_id: str, kind: str, output_path: str
    ) -> str:
        """Download an artifact into output_path according to its kind.

        Args:
            notebook_id: Notebook identifier.
            artifact_id: Artifact identifier.
            kind: Artifact kind string.
            output_path: Destination file path.

        Returns:
            Path string to the downloaded file.
        """
        return await self.files.download_artifact_by_kind(notebook_id, artifact_id, kind, output_path)

    async def rename_notebook(self, notebook_id: str, title: str) -> None:
        """Rename a remote Gemini Notebook.

        Args:
            notebook_id: Notebook identifier.
            title: New notebook title.
        """
        await self.sources.rename_notebook(notebook_id, title)

"""Protocol for the Gemini Notebook client: what services may ask Gemini Notebook to do.

Split out of `repositories.py` to keep that file within the size limit; import it from either
module.
"""

from __future__ import annotations

from typing import Any, Protocol

from notebooklm_batch_studio.domain.notebooklm_artifact_protocol import NotebookLMArtifactsProtocol
from notebooklm_batch_studio.domain.qa_notes import NotebookLMRemoteAdminProtocol


class NotebookLMClientProtocol(NotebookLMRemoteAdminProtocol, NotebookLMArtifactsProtocol, Protocol):
    """Abstract interface for Google Gemini Notebook operations and artifact generation.

    Every `generate_*` waits for completion and returns the artifact id; callers pass that id
    to the matching `download_*` and to `rename_artifact`. Refs: ADR-004
    """

    def check_auth(self) -> bool:
        """Check whether local authentication session is valid.

        Returns:
            True if session is valid and active, False otherwise.
        """
        ...

    async def ask(self, notebook_id: str, question: str, source_ids: list[str] | None = None) -> str:
        """Ask the notebook a question grounded in its sources.

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Limit to these sources (None = all).

        Returns:
            Answer text.
        """
        ...

    async def ask_in_conversation(
        self, notebook_id: str, question: str, source_ids: list[str] | None, conversation_id: str | None
    ) -> tuple[str, str | None]:
        """Ask a question that continues an earlier chat (follow-ups keep the context).

        Args:
            notebook_id: Notebook identifier.
            question: Question text.
            source_ids: Limit to these sources (None = all).
            conversation_id: Conversation to continue, or None to start one.

        Returns:
            (answer text, conversation id).
        """
        ...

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
            Dictionary with `answer`, `conversation_id`, and `references` list.
        """
        ...

    async def find_notebook_by_title(self, title: str) -> str | None:
        """Find an existing notebook whose title matches exactly.

        Args:
            title: Notebook title.

        Returns:
            Notebook id, or None.
        """
        ...

    async def list_ready_sources(self, notebook_id: str) -> dict[str, str]:
        """Map ready source titles (PDF file names) to source ids.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            Title to id.
        """
        ...

    async def list_sources(self, notebook_id: str) -> list[dict[str, Any]]:
        """List all sources currently stored in a notebook with status metadata.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            List of source metadata dictionaries.
        """
        ...

    async def delete_source(self, notebook_id: str, source_id: str) -> None:
        """Delete a source from a notebook.

        Args:
            notebook_id: Notebook identifier.
            source_id: Source identifier to remove.
        """
        ...

    async def create_notebook(self, title: str) -> str:
        """Create a new notebook in Gemini Notebook.

        Args:
            title: The title of the new notebook.

        Returns:
            The created notebook identifier string.
        """
        ...

    async def upload_source(self, notebook_id: str, file_path: str) -> str:
        """Upload a PDF source file to a notebook.

        Args:
            notebook_id: The notebook identifier.
            file_path: Filesystem path to the local PDF file.

        Returns:
            The uploaded source identifier string.
        """
        ...

    async def wait_source_ready(self, notebook_id: str, source_id: str, timeout_seconds: int = 180) -> None:
        """Wait until an uploaded source is fully indexed and ready for generation.

        Args:
            notebook_id: The notebook identifier.
            source_id: The source identifier.
            timeout_seconds: Maximum time to wait in seconds.
        """
        ...

    async def get_source_limit(self) -> int | None:
        """Return the maximum number of sources allowed per notebook.

        Returns:
            Source limit, or None when unknown.
        """
        ...

    async def get_quota_status(self) -> dict[str, Any]:
        """Return the live usage meter and account limits.

        Returns:
            JSON-friendly quota summary.
        """
        ...

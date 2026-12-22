"""Gemini Notebook learning sites: chat request, Studio listing and guarded HTML download (SPEC-021).

notebooklm-py has no site API: the site is requested by sending a "make me a site" chat prompt,
appears in Studio as a type-10 item, and its HTML must be downloaded here because the library's
downloader rejects HTML bodies as sign-in pages (Refs: ISSUE-070). Only the library's public API is
used: the Studio listing is our own request (`studio_listing.py`) and download cookies are read by
`session_cookies.py` (ADR-020).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from notebooklm_batch_studio.adapters.notebooklm.errors import _translate_errors
from notebooklm_batch_studio.adapters.notebooklm.generation import to_nlm_language
from notebooklm_batch_studio.adapters.notebooklm.google_download import (
    MAX_REDIRECTS as MAX_REDIRECTS,
)
from notebooklm_batch_studio.adapters.notebooklm.google_download import (
    check_google_response,
    create_studio_artifact,
)
from notebooklm_batch_studio.adapters.notebooklm.google_download import (
    follow_google_redirects as _follow_google_redirects,
)
from notebooklm_batch_studio.adapters.notebooklm.google_download import (
    write_text_atomically as _write_atomically,
)
from notebooklm_batch_studio.adapters.notebooklm.session_cookies import load_session_cookies
from notebooklm_batch_studio.adapters.notebooklm.studio_listing import list_studio_rows
from notebooklm_batch_studio.domain.learning_site import SITE_TYPE_CODE, SiteRow, parse_site_row

logger = logging.getLogger(__name__)

_SITE_CONFIG_INDEX = 24


def _check_site_body(url: str, response: httpx.Response) -> str:
    """Validate a final site download response and return its HTML text.

    Args:
        url: Final URL that produced the response.
        response: The non-redirect response.

    Returns:
        The HTML text of the site.
    """
    text = check_google_response(url, response, expected_kind="html")
    assert isinstance(text, str)
    return text


class LearningSiteHelper:
    """`LearningSiteClientProtocol` implementation composed by NotebookLMAdapter."""

    def __init__(self, client_factory: Callable[[], Any], storage_path: Path) -> None:
        """Initialize with a client factory and Playwright storage path.

        Args:
            client_factory: Zero-arg callable returning an async context manager.
            storage_path: Path to Playwright storage_state.json file.
        """
        self._client_factory = client_factory
        self.storage_path = storage_path
        self._site_locks: dict[str, asyncio.Lock] = {}

    def site_lock(self, notebook_id: str) -> asyncio.Lock:
        """Return the lock that serialises site requests for one notebook.

        Studio does not say which request produced which site, so two site jobs for the same
        notebook must not overlap.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            The same Lock object for the same notebook.
        """
        locks: dict[str, asyncio.Lock] = self.__dict__.setdefault("_site_locks", {})
        if notebook_id not in locks:
            locks[notebook_id] = asyncio.Lock()
        return locks[notebook_id]

    @_translate_errors
    async def list_site_rows(self, notebook_id: str) -> list[SiteRow]:
        """List the learning sites in a notebook's Studio.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            Parsed site rows (any status).
        """
        async with self._client_factory() as client:
            raw = await list_studio_rows(client, notebook_id)
        sites = [site for row in raw if (site := parse_site_row(row)) is not None]
        logger.info("learning sites listed notebook=%s count=%d", notebook_id, len(sites))
        return sites

    @_translate_errors
    async def generate_site(
        self,
        notebook_id: str,
        prompt: str,
        source_ids: list[str] | None,
        *,
        language: str = "zh-TW",
    ) -> str:
        """Trigger native Studio Sites generation via `CREATE_ARTIFACT` (type 10).

        Args:
            notebook_id: Notebook identifier.
            prompt: Site description prompt.
            source_ids: Sources the site is built from.
            language: Course language code (`'zh-TW'`, `'en'`, `'bilingual'`).

        Returns:
            Artifact id of the queued site.
        """
        config = [None, None, None, None, None, [1, prompt, to_nlm_language(language)]]
        logger.info(
            "learning site Studio RPC requested notebook=%s sources=%d",
            notebook_id,
            len(source_ids or []),
        )
        async with self._client_factory() as client:
            return await create_studio_artifact(
                client,
                notebook_id,
                source_ids,
                SITE_TYPE_CODE,
                _SITE_CONFIG_INDEX,
                config,
            )

    @_translate_errors
    async def request_site(self, notebook_id: str, prompt: str, source_ids: list[str]) -> str:
        """Send the site prompt through chat with only the given sources ticked.

        Args:
            notebook_id: Notebook identifier.
            prompt: Prompt starting with `make me a site`.
            source_ids: Sources the site is built from.

        Returns:
            Gemini Notebook's chat answer text.
        """
        logger.info("learning site requested notebook=%s sources=%d", notebook_id, len(source_ids))
        async with self._client_factory() as client:
            result = await client.chat.ask(notebook_id, prompt, source_ids=source_ids or None)
        return str(getattr(result, "answer", "") or "")

    def _site_http_client(self) -> httpx.AsyncClient:
        """Build the HTTP client carrying the saved Google cookies (tests override this).

        Returns:
            httpx.AsyncClient that never follows redirects by itself.
        """
        cookies = load_session_cookies(self.storage_path)
        return httpx.AsyncClient(cookies=cookies, follow_redirects=False, timeout=120.0)

    async def download_site(self, row: SiteRow, output_path: str) -> None:
        """Download a finished site's HTML, following at most MAX_REDIRECTS Google-only redirects.

        Args:
            row: Finished site row.
            output_path: Local destination file.

        Raises:
            ValueError: When the URL or a redirect leaves Google, or the body is not HTML.
            AuthExpiredError: When Google answers with its sign-in page.
        """
        async with self._site_http_client() as http:
            url, response = await _follow_google_redirects(http, row.download_url)
        text = _check_site_body(url, response)
        _write_atomically(Path(output_path), text)
        logger.info("learning site downloaded id=%s bytes=%d", row.id, len(text.encode()))

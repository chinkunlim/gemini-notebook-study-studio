"""Gemini Notebook Studio Comics: RPC creation, Studio listing, and PDF download (SPEC-046)."""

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
    check_google_response,
    create_studio_artifact,
    follow_google_redirects,
    write_bytes_atomically,
)
from notebooklm_batch_studio.adapters.notebooklm.session_cookies import load_session_cookies
from notebooklm_batch_studio.adapters.notebooklm.studio_listing import list_studio_rows
from notebooklm_batch_studio.domain.comic import COMIC_TYPE_CODE, ComicRow, parse_comic_row

logger = logging.getLogger(__name__)

_COMIC_CONFIG_INDEX = 36
_COMIC_LENGTH_CODES: dict[str, int] = {"one_page": 1, "medium": 2, "long": 3}
_COMIC_FORMAT_CODES: dict[str, int] = {"landscape": 1, "portrait": 2}
_COMIC_STYLE_CODES: dict[str, int | None] = {
    "default": None,
    "watercolor": 1,
    "kawaii": 2,
    "fantasy": 3,
}


def build_comic_config(
    prompt: str,
    language: str,
    style: str,
    comic_format: str,
    length: str,
) -> list[Any]:
    """Build the `spec[36]` payload for a Studio Comic `CREATE_ARTIFACT` request.

    Args:
        prompt: Description of the comic to create.
        language: Course language code (`'zh-TW'`, `'en'`, `'bilingual'`).
        style: Visual style (`'default'`, `'watercolor'`, `'kawaii'`, `'fantasy'`).
        comic_format: Page orientation (`'landscape'`, `'portrait'`).
        length: Comic length (`'one_page'`, `'medium'`, `'long'`).

    Returns:
        Nested list matching NotebookLM's `R7cb6c` type-12 payload.
    """
    nlm_lang = to_nlm_language(language)
    length_code = _COMIC_LENGTH_CODES.get(length, 2)
    format_code = _COMIC_FORMAT_CODES.get(comic_format, 1)
    style_code = _COMIC_STYLE_CODES.get(style)
    inner: list[Any] = [prompt, nlm_lang, length_code, None, None, None, 0]
    if style_code is not None:
        inner.append(style_code)
    inner.append(format_code)
    return [inner]


class ComicHelper:
    """`ComicClientProtocol` implementation composed by NotebookLMAdapter."""

    def __init__(self, client_factory: Callable[[], Any], storage_path: Path) -> None:
        """Initialize with a client factory and Playwright storage path.

        Args:
            client_factory: Zero-arg callable returning an async context manager.
            storage_path: Path to Playwright storage_state.json file.
        """
        self._client_factory = client_factory
        self.storage_path = storage_path
        self._comic_locks: dict[str, asyncio.Lock] = {}

    def comic_lock(self, notebook_id: str) -> asyncio.Lock:
        """Return the lock that serialises comic requests for one notebook.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            The same Lock object for the same notebook.
        """
        locks: dict[str, asyncio.Lock] = self.__dict__.setdefault("_comic_locks", {})
        if notebook_id not in locks:
            locks[notebook_id] = asyncio.Lock()
        return locks[notebook_id]

    @_translate_errors
    async def generate_comic(
        self,
        notebook_id: str,
        prompt: str,
        source_ids: list[str] | None,
        *,
        language: str = "zh-TW",
        style: str = "default",
        comic_format: str = "landscape",
        length: str = "medium",
    ) -> str:
        """Trigger Studio Comic generation via `CREATE_ARTIFACT` (type 12).

        Args:
            notebook_id: Notebook identifier.
            prompt: Comic description prompt.
            source_ids: Source ids to scope the comic to.
            language: Course language code.
            style: Visual style option.
            comic_format: Orientation option.
            length: Length option.

        Returns:
            Artifact id of the queued comic.
        """
        config = build_comic_config(prompt, language, style, comic_format, length)
        async with self._client_factory() as client:
            return await create_studio_artifact(
                client,
                notebook_id,
                source_ids,
                COMIC_TYPE_CODE,
                _COMIC_CONFIG_INDEX,
                config,
            )

    @_translate_errors
    async def list_comic_rows(self, notebook_id: str) -> list[ComicRow]:
        """List the comics in a notebook's Studio.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            Parsed comic rows (any status).
        """
        async with self._client_factory() as client:
            raw = await list_studio_rows(client, notebook_id)
        comics = [comic for row in raw if (comic := parse_comic_row(row)) is not None]
        logger.info("comics listed notebook=%s count=%d", notebook_id, len(comics))
        return comics

    def _comic_http_client(self) -> httpx.AsyncClient:
        """Build the HTTP client carrying saved Google cookies.

        Returns:
            httpx.AsyncClient that never follows redirects automatically.
        """
        cookies = load_session_cookies(self.storage_path)
        return httpx.AsyncClient(cookies=cookies, follow_redirects=False, timeout=180.0)

    async def download_comic(self, row: ComicRow, output_path: str) -> None:
        """Download a finished comic's PDF, following Google-only redirects.

        Args:
            row: Finished comic row with `download_url`.
            output_path: Local destination PDF path.

        Raises:
            ValueError: When the URL or redirect leaves Google, or the body is not PDF.
            AuthExpiredError: When Google answers with its sign-in page.
        """
        if not row.download_url:
            raise ValueError(f"comic {row.id} has no download_url")
        async with self._comic_http_client() as http:
            url, response = await follow_google_redirects(http, row.download_url)
        raw = check_google_response(url, response, expected_kind="pdf")
        assert isinstance(raw, bytes)
        write_bytes_atomically(Path(output_path), raw)
        logger.info("comic downloaded id=%s bytes=%d", row.id, len(raw))

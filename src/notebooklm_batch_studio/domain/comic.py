"""Comic Studio rows and the client protocol the comic runner needs (SPEC-046)."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Protocol

from notebooklm_batch_studio.domain.learning_site import _cell, _created_seconds

logger = logging.getLogger(__name__)

COMIC_TYPE_CODE = 12
STATUS_GENERATING = 2
STATUS_DONE = 3

# Raw Studio row positions for type 12 (observed on 2026-12-20).
_ID, _TITLE, _TYPE, _STATUS, _CREATED, _COMIC_PAYLOAD = 0, 1, 2, 4, 15, 38


@dataclass(frozen=True)
class ComicRow:
    """One comic item in a notebook's Studio.

    Attributes:
        id: Studio artifact id.
        title: Title shown in Studio.
        status: Raw status code (2 generating, 3 done, anything else failed).
        created: Creation time in epoch seconds.
        download_url: Cookie-authenticated PDF download URL (empty while generating).
    """

    id: str
    title: str
    status: int
    created: float
    download_url: str


def parse_comic_row(row: list[Any]) -> ComicRow | None:
    """Parse a raw Studio row into a ComicRow when it is a type-12 comic.

    Args:
        row: Raw row from the notebook's Studio listing.

    Returns:
        ComicRow, or None when the row is not a type-12 comic item.
    """
    if not isinstance(row, list) or _cell(row, _TYPE) != COMIC_TYPE_CODE:
        return None
    status = _cell(row, _STATUS)
    if not isinstance(status, int):
        return None
    payload = _cell(row, _COMIC_PAYLOAD)
    download_url = ""
    if isinstance(payload, list) and len(payload) > 3 and isinstance(payload[3], str):
        download_url = payload[3]
    return ComicRow(
        id=str(_cell(row, _ID) or ""),
        title=str(_cell(row, _TITLE) or ""),
        status=status,
        created=_created_seconds(_cell(row, _CREATED)),
        download_url=download_url,
    )


class ComicClientProtocol(Protocol):
    """Methods the comic runner expects on the Gemini Notebook client."""

    def comic_lock(self, notebook_id: str) -> asyncio.Lock:
        """Per-notebook lock serialising comic requests.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            Lock object for the notebook.
        """
        ...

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
        """Start a Studio comic generation and return its artifact id.

        Args:
            notebook_id: Notebook identifier.
            prompt: Comic description prompt.
            source_ids: Source ids to scope generation to.
            language: Course language code.
            style: Visual style option.
            comic_format: Page orientation option.
            length: Comic length option.

        Returns:
            Created artifact id.
        """
        ...

    async def list_comic_rows(self, notebook_id: str) -> list[ComicRow]:
        """List Studio comics for one notebook.

        Args:
            notebook_id: Notebook identifier.

        Returns:
            List of parsed ComicRow items.
        """
        ...

    async def download_comic(self, comic: ComicRow, output_path: str) -> None:
        """Download a finished comic's PDF to `output_path`.

        Args:
            comic: Finished ComicRow with a download URL.
            output_path: Destination PDF file path.
        """
        ...

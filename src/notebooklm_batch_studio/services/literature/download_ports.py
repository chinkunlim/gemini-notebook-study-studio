"""Ports the literature downloader depends on (open-access finder, fetchers, PDF store and reader, book
finder) and the bundle of them (SPEC-012).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from notebooklm_batch_studio.domain.literature.literature import (
    BookInfo,
    OaLocation,
    Reference,
)

logger = logging.getLogger(__name__)


class OpenAccessFinder(Protocol):
    """Finds open-access PDF copies for a DOI."""

    def find_pdf_locations(self, doi: str) -> list[OaLocation]:
        """Look up OA PDF copies.

        Args:
            doi: DOI without prefix.

        Returns:
            Copies with their version, best first.
        """
        ...


class PdfFetcher(Protocol):
    """Downloads one URL without a browser."""

    def fetch(self, url: str) -> bytes | None:
        """Download a URL.

        Args:
            url: PDF or landing-page URL.

        Returns:
            PDF bytes, or None when the URL did not yield a PDF.
        """
        ...


class PublisherFetcher(Protocol):
    """Obtains a version-of-record PDF with institutional access (EBSCO, publisher site)."""

    def fetch_pdf(self, reference: Reference) -> tuple[bytes, str] | None:
        """Download the publisher PDF.

        Args:
            reference: Reference with a DOI.

        Returns:
            (PDF bytes, source URL), or None on failure.
        """
        ...


class PdfStore(Protocol):
    """Stores PDFs by reference key."""

    def existing(self, key: str) -> Path | None:
        """Find an already saved PDF.

        Args:
            key: Reference key.

        Returns:
            The saved path, or None.
        """
        ...

    def set_aside(self, key: str) -> Path | None:
        """Move an existing PDF out of the way before refreshing it.

        Args:
            key: Reference key.

        Returns:
            Where the old file now is, or None when there was none.
        """
        ...

    def restore(self, key: str, aside: Path) -> Path:
        """Put a set-aside file back.

        Args:
            key: Reference key.
            aside: Path returned by `set_aside`.

        Returns:
            The restored path.
        """
        ...

    def save(self, key: str, data: bytes) -> Path:
        """Save PDF bytes.

        Args:
            key: Reference key.
            data: PDF content.

        Returns:
            The saved path.
        """
        ...


class PdfTextReader(Protocol):
    """Extracts text from the first pages of a PDF."""

    def first_pages_text(self, data: bytes) -> str:
        """Extract text.

        Args:
            data: PDF content.

        Returns:
            Text of the first pages; empty when the PDF has no text layer or cannot be read.
        """
        ...


class BookFinder(Protocol):
    """Looks up books (latest edition and free scans)."""

    def find(self, title: str, author: str) -> BookInfo | None:
        """Look up a book.

        Args:
            title: Book title.
            author: First author's family name.

        Returns:
            Book information, or None when unknown.
        """
        ...


@dataclass(frozen=True)
class Sources:
    """Everything the download flow needs.

    Attributes:
        open_access: OA lookup (e.g. OpenAlex).
        http: Plain HTTP fetcher.
        publishers: Institutional routes tried in order (e.g. EBSCO, then the publisher site); empty = none.
        store: Where PDFs are saved.
        pdf_text: Text reader for the title check; None skips the check.
        site: Browser fetcher for listed URLs that plain HTTP cannot fetch; None skips that step.
        books: Book catalogue (latest edition, public-domain scans); None treats books as manual.
        progress: Called with (key, step) while a reference is processed (e.g. for the web page).
    """

    open_access: OpenAccessFinder
    http: PdfFetcher
    publishers: tuple[PublisherFetcher, ...]
    store: PdfStore
    pdf_text: PdfTextReader | None = None
    site: PdfFetcher | None = None
    books: BookFinder | None = None
    progress: Callable[[str, str], None] | None = None

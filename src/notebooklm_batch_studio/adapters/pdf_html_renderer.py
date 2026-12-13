"""Headless Chromium HTML-to-PDF adapter using Playwright (SPEC-043)."""

from __future__ import annotations

import logging
from pathlib import Path

from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)


class PlaywrightHtmlToPdfRenderer:
    """Render deterministic HTML documents into A4 PDF files via headless Chromium."""

    def render_pdf(self, html_content: str, output_pdf: Path) -> None:
        """Render `html_content` to `output_pdf`.

        Args:
            html_content: Complete HTML5 document string.
            output_pdf: Destination PDF file path.
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content(html_content, wait_until="load")
                page.pdf(path=str(output_pdf), format="A4", print_background=True)
            finally:
                browser.close()
        logger.info("Playwright rendered PDF: %s", output_pdf)

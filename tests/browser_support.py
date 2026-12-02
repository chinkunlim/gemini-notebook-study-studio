"""Shared check for tests that drive a real headless Chromium through Playwright (SPEC-031 R1).

CI installs Chromium (`playwright install --with-deps chromium`); a machine without it skips these
tests with a clear reason instead of failing.
"""

from __future__ import annotations

import functools
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

SKIP_REASON = "Playwright Chromium is not installed (uv run playwright install chromium)"


@functools.cache
def chromium_available() -> bool:
    """Tell whether Playwright's headless Chromium can be launched here.

    Returns:
        True when the browser executable Playwright expects exists.
    """
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            return Path(p.chromium.executable_path).exists()
    except Exception as exc:  # noqa: BLE001 - any failure means "cannot run browser tests"
        logger.info("Playwright Chromium unavailable: %s", type(exc).__name__)
        return False


WEBKIT_SKIP_REASON = "Playwright WebKit is not installed (uv run playwright install webkit)"


@functools.cache
def webkit_available() -> bool:
    """Tell whether Playwright's WebKit (Safari's engine) can be launched here (SPEC-036 R11).

    Returns:
        True when the browser executable Playwright expects exists.
    """
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            return Path(p.webkit.executable_path).exists()
    except Exception as exc:  # noqa: BLE001 - any failure means "cannot run WebKit tests"
        logger.info("Playwright WebKit unavailable: %s", type(exc).__name__)
        return False

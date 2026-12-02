"""Read the saved Google session for learning-site downloads (ADR-020, plan C).

Chrome sign-in (SPEC-022) saves a Playwright-style `storage_state.json` (`{"cookies": [...]}`).
The site download follows redirects across Google hosts, so cookies must keep their own domain and
path. This replaces notebooklm-py's `notebooklm.auth.load_httpx_cookies`, so the download no longer
depends on the library's auth internals. Cookie values are never logged.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx

from notebooklm_batch_studio.domain.exceptions import AuthExpiredError

logger = logging.getLogger(__name__)

_GOOGLE_DOMAINS = ("google.com", "googleusercontent.com")
# Without one of these the session cannot be signed in (Google's main session cookies)
_SESSION_COOKIES = ("SID", "__Secure-1PSID", "__Secure-3PSID", "OSID")


def _is_google_domain(domain: str) -> bool:
    """Tell whether a cookie domain belongs to Google.

    Args:
        domain: Cookie domain, possibly with a leading dot (e.g. `.google.com.tw`).

    Returns:
        True for google.com, googleusercontent.com, country variants and their subdomains.
    """
    host = domain.lstrip(".").lower()
    return any(host == d or host.endswith("." + d) for d in _GOOGLE_DOMAINS) or ".google." in "." + host


def load_session_cookies(storage_path: Path) -> httpx.Cookies:
    """Load the Google cookies of a saved session, keeping each cookie's domain and path.

    Args:
        storage_path: The `storage_state.json` written by the Chrome sign-in.

    Returns:
        httpx.Cookies holding only Google cookies.

    Raises:
        AuthExpiredError: When the file is missing or unreadable, or holds no Google session cookie.
    """
    try:
        state = json.loads(storage_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning(
            "saved Gemini Notebook session unreadable path=%s error=%s", storage_path, type(exc).__name__
        )
        raise AuthExpiredError("找不到 Gemini Notebook 的登入資訊，請重新登入") from exc
    jar = httpx.Cookies()
    names: set[str] = set()
    for cookie in state.get("cookies", []) if isinstance(state, dict) else []:
        domain = str(cookie.get("domain", ""))
        if not cookie.get("name") or not _is_google_domain(domain):
            continue
        jar.set(
            str(cookie["name"]),
            str(cookie.get("value", "")),
            domain=domain,
            path=str(cookie.get("path") or "/"),
        )
        names.add(str(cookie["name"]))
    if not names.intersection(_SESSION_COOKIES):
        logger.warning("saved Gemini Notebook session has no Google session cookie")
        raise AuthExpiredError("Gemini Notebook 登入已過期，請重新登入")
    logger.info("Gemini Notebook session cookies loaded count=%d", len(names))
    return jar

"""Shared Studio artifact RPC creation and Google-only cookie-authenticated download helpers."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx
from notebooklm.rpc import RPCMethod

from notebooklm_batch_studio.domain.exceptions import AuthExpiredError

logger = logging.getLogger(__name__)

MAX_REDIRECTS = 6
_ALLOWED_SUFFIXES = (".google.com", ".googleusercontent.com")
_SIGN_IN_MARKERS = ("accounts.google.com/ServiceLogin", "<title>Sign in")
_STUDIO_CLIENT_CONTEXT: list[Any] = [
    2,
    None,
    None,
    [1, None, None, None, None, None, None, None, None, None, [1]],
    [[1, 25, 4, 8, 10, 14, 2, 3, 6]],
]


def is_google_host(url: str) -> bool:
    """Tell whether a URL is https and on a Google or googleusercontent host.

    Args:
        url: Absolute URL.

    Returns:
        True for `https://*.google.com/...` and `https://*.googleusercontent.com/...`.
    """
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and (host == "google.com" or host.endswith(_ALLOWED_SUFFIXES))


async def follow_google_redirects(http: httpx.AsyncClient, url: str) -> tuple[str, httpx.Response]:
    """GET a URL, following at most MAX_REDIRECTS redirects that all stay on Google hosts.

    Args:
        http: Client that does not follow redirects by itself.
        url: Start URL.

    Returns:
        The final URL and its non-redirect response.

    Raises:
        ValueError: When any hop leaves Google or there are too many redirects.
    """
    for _hop in range(MAX_REDIRECTS + 1):
        if not is_google_host(url):
            raise ValueError(f"download refused non-Google URL host={urlsplit(url).hostname}")
        response = await http.get(url)
        if not response.is_redirect:
            return url, response
        url = urljoin(url, response.headers.get("location", ""))
    raise ValueError(f"download exceeded {MAX_REDIRECTS} redirects")


def check_google_response(url: str, response: httpx.Response, *, expected_kind: str) -> bytes | str:
    """Validate a final download response for HTML or PDF content.

    Args:
        url: Final URL that produced the response.
        response: The non-redirect response.
        expected_kind: Either `'html'` (returns str) or `'pdf'` (returns bytes).

    Returns:
        Decoded HTML text for `'html'`, or raw PDF bytes for `'pdf'`.

    Raises:
        AuthExpiredError: When the response is Google's sign-in page.
        ValueError: When the status is non-200 or content type does not match.
    """
    if (urlsplit(url).hostname or "") == "accounts.google.com":
        raise AuthExpiredError("Gemini Notebook 登入已過期：下載產出時被導向登入頁")
    if response.status_code != 200:
        raise ValueError(f"artifact download failed: HTTP {response.status_code}")
    if expected_kind == "html":
        text = response.text
        if any(marker in text for marker in _SIGN_IN_MARKERS):
            raise AuthExpiredError("Gemini Notebook 登入已過期：下載到的是 Google 登入頁")
        head = text.lstrip()[:200].lower()
        is_html = "text/html" in response.headers.get("content-type", "") or head.startswith(
            ("<!doctype html", "<html")
        )
        if not is_html:
            raise ValueError("learning-site download is not an HTML document")
        return text
    raw = response.content
    content_type = response.headers.get("content-type", "").lower()
    if "text/html" in content_type and any(m.encode() in raw[:4096] for m in _SIGN_IN_MARKERS):
        raise AuthExpiredError("Gemini Notebook 登入已過期：下載到的是 Google 登入頁")
    if "pdf" not in content_type and not raw.startswith(b"%PDF"):
        raise ValueError("comic download is not a PDF document")
    return raw


def write_text_atomically(path: Path, text: str) -> None:
    """Write UTF-8 text to `<path>.part`, then atomically replace `path`.

    Args:
        path: Destination file.
        text: File content.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def write_bytes_atomically(path: Path, data: bytes) -> None:
    """Write binary bytes to `<path>.part`, then atomically replace `path`.

    Args:
        path: Destination file.
        data: File bytes.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    os.replace(part, path)


def build_create_artifact_params(
    notebook_id: str,
    source_ids: list[str] | None,
    type_code: int,
    config_index: int,
    config_value: Any,
) -> list[Any]:
    """Build the `CREATE_ARTIFACT` (`R7cb6c`) RPC params list.

    Args:
        notebook_id: Target notebook identifier.
        source_ids: Source ids to include (None/empty produces empty list).
        type_code: Studio artifact type code (e.g. 10 for Sites, 12 for Comics).
        config_index: Index inside the artifact spec array where config lives.
        config_value: Config payload placed at `spec[config_index]`.

    Returns:
        Params list ready for `client.raw.call(RPCMethod.CREATE_ARTIFACT, params)`.
    """
    sources = [[[sid]] for sid in (source_ids or [])]
    spec: list[Any] = [None] * (config_index + 1)
    spec[2] = type_code
    spec[3] = sources
    spec[config_index] = config_value
    return [_STUDIO_CLIENT_CONTEXT, notebook_id, spec]


def extract_artifact_id(result: Any) -> str:
    """Extract the newly created artifact id from a `CREATE_ARTIFACT` response.

    Args:
        result: Decoded RPC response from `CREATE_ARTIFACT`.

    Returns:
        Artifact id string, or empty string if absent.
    """
    if isinstance(result, list) and result:
        first = result[0]
        if isinstance(first, list) and first and isinstance(first[0], str):
            return first[0]
        if isinstance(first, str):
            return first
    return ""


async def create_studio_artifact(
    client: Any,
    notebook_id: str,
    source_ids: list[str] | None,
    type_code: int,
    config_index: int,
    config_value: Any,
) -> str:
    """Call `RPCMethod.CREATE_ARTIFACT` directly via `client.raw.call`.

    Args:
        client: Open notebooklm-py client.
        notebook_id: Notebook identifier.
        source_ids: Source ids to scope generation to.
        type_code: Studio artifact type code.
        config_index: Index in the artifact spec array for `config_value`.
        config_value: Type-specific configuration payload.

    Returns:
        Created artifact id string.
    """
    params = build_create_artifact_params(notebook_id, source_ids, type_code, config_index, config_value)
    result = await client.raw.call(RPCMethod.CREATE_ARTIFACT, params, allow_null=True)
    art_id = extract_artifact_id(result)
    logger.info("studio artifact created notebook=%s type=%d id=%s", notebook_id, type_code, art_id)
    return art_id

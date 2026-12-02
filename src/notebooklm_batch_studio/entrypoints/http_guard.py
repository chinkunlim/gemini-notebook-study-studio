"""Request guards for every route (SPEC-032 R1, R5).

- CSRF: a request that changes data (POST, PUT, PATCH, DELETE) and carries browser provenance
  (`Origin` or `Sec-Fetch-Site`) must come from this page or from `HTTP_ALLOWED_ORIGINS`. Any other site
  — and `Origin: null` — gets 403 before the route runs. Clients without those headers (curl, Open WebUI's
  server side, MCP over HTTP, tests) are unaffected. CORS alone only hides the response; it does not stop
  a cross-site form post from running the action, which is what happened before (23 body-less POSTs).
- Size: JSON bodies over 2 MB and other bodies over 100 MB get 413 (checked on Content-Length and while
  streaming, so a chunked upload cannot bypass it).
"""

from __future__ import annotations

import json
import logging
from typing import Any
from urllib.parse import urlsplit

from notebooklm_batch_studio.entrypoints.http_conventions import error_body

logger = logging.getLogger(__name__)

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
SAME_SITE = frozenset({"same-origin", "same-site", "none"})
JSON_LIMIT = 2 * 1024 * 1024
UPLOAD_LIMIT = 100 * 1024 * 1024


class _TooLarge(Exception):
    """Raised inside receive() when the streamed body passes the limit."""


async def _send_error(send: Any, status: int, message: str) -> None:
    """Send a JSON error response in the shared shape.

    Args:
        send: ASGI send callable.
        status: HTTP status code.
        message: Detail text.
    """
    body = json.dumps(error_body(status, message), ensure_ascii=False).encode()
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


def _headers(scope: dict[str, Any]) -> dict[str, str]:
    """Request headers as a lower-case dict.

    Args:
        scope: ASGI scope.

    Returns:
        Header name -> value.
    """
    return {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}


def is_cross_site(headers: dict[str, str], allowed_origins: frozenset[str]) -> bool:
    """Tell whether a state-changing request comes from another web site.

    Args:
        headers: Lower-case request headers.
        allowed_origins: Origins allowed besides the page itself.

    Returns:
        True when the browser says it came from a foreign site.
    """
    origin = headers.get("origin")
    if origin is not None:
        if origin == "null":
            return True
        if origin in allowed_origins:
            return False
        return (urlsplit(origin).netloc or "").lower() != headers.get("host", "").lower()
    site = headers.get("sec-fetch-site")
    return site is not None and site not in SAME_SITE


class _BodyCounter:
    """Wrap ASGI receive/send: count request body bytes and remember whether the response started."""

    def __init__(self, receive: Any, send: Any, limit: int) -> None:
        """Keep the wrapped callables.

        Args:
            receive: ASGI receive.
            send: ASGI send.
            limit: Maximum body size.
        """
        self._receive, self._send, self.limit = receive, send, limit
        self.seen = 0
        self.started = False

    async def receive(self) -> Any:
        """Receive and count body bytes.

        Returns:
            The ASGI message.

        Raises:
            _TooLarge: When the body passes the limit.
        """
        message = await self._receive()
        if message.get("type") == "http.request":
            self.seen += len(message.get("body", b""))
            if self.seen > self.limit:
                raise _TooLarge
        return message

    async def send(self, message: Any) -> None:
        """Remember whether the response started, then pass the message on.

        Args:
            message: ASGI message.
        """
        self.started = self.started or message.get("type") == "http.response.start"
        await self._send(message)


class RequestGuardMiddleware:
    """Pure ASGI middleware: CSRF check and body size limits."""

    def __init__(self, app: Any, allowed_origins: tuple[str, ...]) -> None:
        """Wrap the app.

        Args:
            app: ASGI app.
            allowed_origins: `HTTP_ALLOWED_ORIGINS`.
        """
        self.app = app
        self.allowed = frozenset(o.rstrip("/") for o in allowed_origins)

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        """Refuse cross-site writes and oversized bodies; pass everything else through.

        Args:
            scope: ASGI scope.
            receive: ASGI receive.
            send: ASGI send.
        """
        if scope.get("type") != "http" or scope.get("method") not in UNSAFE_METHODS:
            await self.app(scope, receive, send)
            return
        headers = _headers(scope)
        if is_cross_site(headers, self.allowed):
            logger.warning(
                "Refused cross-site %s %s origin=%s", scope["method"], scope["path"], headers.get("origin")
            )
            await _send_error(send, 403, "拒絕來自其他網站的請求")
            return
        limit = JSON_LIMIT if "json" in headers.get("content-type", "") else UPLOAD_LIMIT
        if int(headers.get("content-length") or 0) > limit:
            await _send_error(send, 413, f"內容超過上限（{limit // (1024 * 1024)} MB）")
            return
        await self._guarded(scope, receive, send, limit)

    async def _guarded(self, scope: dict[str, Any], receive: Any, send: Any, limit: int) -> None:
        """Run the app while counting streamed body bytes.

        Args:
            scope: ASGI scope.
            receive: ASGI receive.
            send: ASGI send.
            limit: Maximum body size.
        """
        counter = _BodyCounter(receive, send, limit)
        try:
            await self.app(scope, counter.receive, counter.send)
        except _TooLarge:
            if not counter.started:
                await _send_error(send, 413, f"內容超過上限（{limit // (1024 * 1024)} MB）")

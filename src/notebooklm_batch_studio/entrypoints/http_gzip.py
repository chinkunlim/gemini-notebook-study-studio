"""Gzip for text responses only (SPEC-032 R12).

Pages, scripts, stylesheets and JSON shrink several times, which matters on a phone over Tailscale.
Audio, video, PDFs and range requests are never compressed: they are already compressed, and gzip
would break partial responses (206) that the audio player and the PDF reader rely on.
"""

from __future__ import annotations

import logging
from typing import Any

from starlette.middleware.gzip import GZipMiddleware

logger = logging.getLogger(__name__)

TEXT_SUFFIXES = (".js", ".mjs", ".css", ".html", ".json", ".svg", ".md", ".txt", ".webmanifest", ".opml")
BINARY_HINTS = ("/download/", "/source.pdf", "/pdf", ".m4a", ".mp4", ".pdf", ".png", ".jpg", ".zip", ".woff2")


def wants_gzip(scope: dict[str, Any]) -> bool:
    """Tell whether a request's answer should be gzip-compressed.

    Args:
        scope: ASGI scope.

    Returns:
        True for the page, text static files and API JSON; False for binaries and range requests.
    """
    path = str(scope.get("path", ""))
    if any(k.lower() == b"range" for k, _ in scope.get("headers", [])):
        return False
    if any(h in path for h in BINARY_HINTS):
        return False
    return (
        path == "/" or path.endswith(TEXT_SUFFIXES) or path.startswith("/api/") or path.startswith("/openapi")
    )


class SelectiveGZipMiddleware:
    """Route text requests through Starlette's GZipMiddleware, everything else around it."""

    def __init__(self, app: Any, minimum_size: int = 1024) -> None:
        """Wrap the app.

        Args:
            app: ASGI app.
            minimum_size: Smallest body worth compressing.
        """
        self.app = app
        self.gzip = GZipMiddleware(app, minimum_size=minimum_size)

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        """Compress when `wants_gzip`.

        Args:
            scope: ASGI scope.
            receive: ASGI receive.
            send: ASGI send.
        """
        if scope.get("type") == "http" and wants_gzip(scope):
            await self.gzip(scope, receive, send)
        else:
            await self.app(scope, receive, send)

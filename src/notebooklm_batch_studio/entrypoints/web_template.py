"""Embedded HTML dashboard loader for local web management.

Reads the dashboard page and gives every `/static/...` script and stylesheet link a content-hash
version (`?v=<sha256 prefix>`), so browsers may keep those files for a year (they are served as
immutable) and still pick up a change at once, because a changed file gets a new version (SPEC-032 R12).

The classic scripts between `<!-- bundle:start -->` and `<!-- bundle:end -->` are served as one
`/static/bundle.js` (the same source files joined in page order, no build step), so the page needs four
script requests instead of 61 (SPEC-033 R11). The bundle tag lists its files in `data-files`.
"""

from __future__ import annotations

import functools
import hashlib
import logging
import re
from pathlib import Path

from fastapi import Request
from fastapi.responses import Response

logger = logging.getLogger(__name__)

_STATIC_DIR = Path(__file__).resolve().parent / "static"
_STATIC_DASHBOARD = _STATIC_DIR / "index.html"
_LINK = re.compile(r'(?P<attr>src|href)="/static/(?P<path>[^"?#]+)(?:\?v=[^"]*)?"')
_BUNDLE_BLOCK = re.compile(r"<!-- bundle:start[^>]*-->(?P<body>.*?)<!-- bundle:end -->\n?", re.S)
_BUNDLE_SCRIPT = re.compile(r'<script src="/static/([\w.-]+\.js)"></script>')


def _file_version(rel: str) -> str:
    """Short content hash of a static file.

    Args:
        rel: Path under static/.

    Returns:
        First 12 hex digits of its SHA-256, or "missing".
    """
    path = _STATIC_DIR / rel
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.is_file() else "missing"


def bundle_files(html: str) -> list[str]:
    """Scripts listed between the bundle markers, in page order.

    Args:
        html: Page source.

    Returns:
        File names under static/.
    """
    block = _BUNDLE_BLOCK.search(html)
    return _BUNDLE_SCRIPT.findall(block["body"]) if block else []


def build_bundle(files: list[str]) -> str:
    """Join the scripts in order; each starts with a comment naming its file.

    Args:
        files: File names under static/.

    Returns:
        JavaScript text.
    """
    parts = [f"/* ---- {name} ---- */\n" + (_STATIC_DIR / name).read_text(encoding="utf-8") for name in files]
    return "\n;\n".join(parts) + "\n"


def minify(text: str) -> str:
    """Minify the bundle (comments and extra whitespace only; names stay), SPEC-036 R8.

    The file markers `/*! ---- name ---- */` survive, so errors can still be traced to a source file.

    Args:
        text: Joined scripts.

    Returns:
        Minified text, or the input when the minifier is not installed.
    """
    try:
        import rjsmin  # type: ignore[import-untyped]
    except ImportError:  # pragma: no cover - dependency is declared; keep serving if it is missing
        logger.warning("rjsmin not installed; serving the bundle unminified")
        return text
    marked = re.sub(r"/\* ---- ([\w.-]+) ---- \*/", r"/*! ---- \1 ---- */", text)
    return str(rjsmin.jsmin(marked, keep_bang_comments=True))


def versioned_html(html: str) -> str:
    """Replace the bundle block with one versioned bundle tag and version every other /static/ link.

    Args:
        html: Page source.

    Returns:
        Page with versioned links.
    """
    files = bundle_files(html)
    if files:
        version = hashlib.sha256(minify(build_bundle(files)).encode("utf-8")).hexdigest()[:12]
        tag = f'<script src="/static/bundle.js?v={version}" data-files="{" ".join(files)}"></script>\n'
        html = _BUNDLE_BLOCK.sub(lambda _m: tag, html, count=1)
    return _LINK.sub(
        lambda m: (
            m.group(0)
            if m["path"] == "bundle.js"
            else f'{m["attr"]}="/static/{m["path"]}?v={_file_version(m["path"])}"'
        ),
        html,
    )


@functools.cache
def _cached_page(key: tuple[int, ...]) -> str:
    """Versioned page for one set of source modification times (rebuilt when a file changes).

    Args:
        key: Modification times of index.html and the bundled scripts (cache key).

    Returns:
        Versioned page.
    """
    logger.info("Dashboard page versioned (sources=%d)", len(key))
    return versioned_html(_STATIC_DASHBOARD.read_text(encoding="utf-8"))


def _source_key() -> tuple[int, ...]:
    """Modification times of index.html and every bundled script (cache key).

    Returns:
        Tuple of mtimes in nanoseconds.
    """
    html = _STATIC_DASHBOARD.read_text(encoding="utf-8")
    files = [_STATIC_DASHBOARD, *(_STATIC_DIR / f for f in bundle_files(html))]
    return tuple(f.stat().st_mtime_ns for f in files if f.exists())


@functools.cache
def _cached_bundle(key: tuple[int, ...]) -> str:
    """Bundle text for one set of source modification times.

    Args:
        key: Source mtimes (cache key).

    Returns:
        JavaScript text.
    """
    files = bundle_files(_STATIC_DASHBOARD.read_text(encoding="utf-8"))
    logger.info("Script bundle built files=%d", len(files))
    return minify(build_bundle(files))


def get_bundle_js() -> str:
    """The current script bundle.

    Returns:
        JavaScript text.
    """
    return _cached_bundle(_source_key())


def get_dashboard_html() -> str:
    """Return the dashboard page with content-versioned static links.

    Returns:
        HTML string.
    """
    return _cached_page(_source_key())


def bundle_response(request: Request) -> Response:
    """Serve the script bundle; a versioned URL (`?v=`) may be cached for a year.

    Args:
        request: Incoming request.

    Returns:
        JavaScript response.
    """
    versioned = "v" in request.query_params
    headers = {"Cache-Control": "public, max-age=31536000, immutable" if versioned else "no-cache"}
    return Response(get_bundle_js(), media_type="text/javascript; charset=utf-8", headers=headers)

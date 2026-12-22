"""Lightweight raw Chrome DevTools Protocol (CDP) Page adapter (Refs: ISSUE-107).

Communicates directly with Google Chrome over its local debugging WebSocket
without enabling `Runtime.enable` or Playwright's utility-world hooks, avoiding
Gemini Web (`20261218+`) anti-automation stalls in `processSession`.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable

from notebooklm_batch_studio.adapters.gemini.cdp_locator import (
    CdpLocator as CdpLocator,
)
from notebooklm_batch_studio.adapters.gemini.cdp_locator import (
    _split_top_level_selectors as _split_top_level_selectors,
)
from notebooklm_batch_studio.adapters.gemini.cdp_transport import (
    CdpWebSocketTransport,
    _close_tab,
    _open_new_tab,
)
from notebooklm_batch_studio.adapters.gemini.cdp_transport import (
    _encode_ws_frame as _encode_ws_frame,
)

logger = logging.getLogger(__name__)

_KEY_CODES: dict[str, tuple[str, int]] = {
    "Enter": ("Enter", 13),
    "Escape": ("Escape", 27),
    "Tab": ("Tab", 9),
    "Backspace": ("Backspace", 8),
}


class CdpKeyboard:
    """Keyboard input helper compatible with Playwright's `page.keyboard` API."""

    def __init__(self, transport: Any) -> None:
        """Initialize keyboard helper with a CDP transport.

        Args:
            transport: Active CDP transport exposing `.send(method, params)`.
        """
        self._transport = transport

    def press(self, key: str) -> None:
        """Press and release a named key (e.g. `Enter`, `Escape`).

        Args:
            key: Key name.
        """
        code, vk = _KEY_CODES.get(key, (key, 0))
        base = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}
        self._transport.send("Input.dispatchKeyEvent", {"type": "keyDown", **base})
        self._transport.send("Input.dispatchKeyEvent", {"type": "keyUp", **base})

    def type(self, text: str) -> None:
        """Insert text into the currently focused element.

        Args:
            text: Text string to insert.
        """
        if text:
            self._transport.send("Input.insertText", {"text": text})


class CdpPage:
    """Playwright-compatible Page backed by raw CDP commands (no Runtime.enable)."""

    def __init__(
        self,
        transport: Any,
        target_id: str,
        close_fn: Callable[[str], None] | None = None,
    ) -> None:
        """Initialize a CDP page wrapper.

        Args:
            transport: Active CDP transport.
            target_id: Chrome target/tab ID.
            close_fn: Optional callback invoked when closing this tab.
        """
        self.transport = transport
        self.target_id = target_id
        self._close_fn = close_fn
        self._closed = False
        self.keyboard = CdpKeyboard(transport)

    @property
    def url(self) -> str:
        """Return the current document URL."""
        if self._closed:
            return ""
        val = self.evaluate("location.href")
        return "" if val is None else str(val)

    def is_closed(self) -> bool:
        """Return True if this page has been closed."""
        return self._closed

    def close(self) -> None:
        """Close this tab and its underlying WebSocket transport."""
        if self._closed:
            return
        self._closed = True
        try:
            if callable(self._close_fn):
                self._close_fn(self.target_id)
        finally:
            self.transport.close()

    def wait_for_timeout(self, timeout_ms: int) -> None:
        """Sleep for `timeout_ms` milliseconds.

        Args:
            timeout_ms: Duration in milliseconds.
        """
        time.sleep(max(timeout_ms, 0) / 1000.0)

    def goto(self, url: str, wait_until: str = "domcontentloaded", timeout: int = 30000) -> None:
        """Navigate the tab to `url` and wait for document readiness.

        Args:
            url: Target URL.
            wait_until: Unused compatibility parameter (`domcontentloaded` semantics).
            timeout: Maximum wait time in milliseconds.
        """
        _ = wait_until
        self.transport.send("Page.navigate", {"url": url})
        deadline = time.time() + max(timeout, 1000) / 1000.0
        while time.time() < deadline:
            state = self.evaluate("document.readyState")
            if state in ("interactive", "complete"):
                return
            time.sleep(0.15)

    def reload(self, timeout: int = 30000) -> None:
        """Reload the current page and wait for document readiness.

        Args:
            timeout: Maximum wait time in milliseconds.
        """
        self.transport.send("Page.reload", {})
        deadline = time.time() + max(timeout, 1000) / 1000.0
        while time.time() < deadline:
            if self.evaluate("document.readyState") in ("interactive", "complete"):
                return
            time.sleep(0.15)

    def evaluate(self, expression: str) -> Any:
        """Evaluate a JS expression or zero-arg arrow function on the page.

        Args:
            expression: JS expression or `() => ...` source string.

        Returns:
            Decoded JSON value from Chrome.
        """
        stripped = expression.strip()
        expr = f"({stripped})()" if stripped.startswith(("()", "async ()", "function")) else stripped
        res = self.transport.send(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        if "exceptionDetails" in res:
            desc = res["exceptionDetails"].get("text", "JS evaluation error")
            raise RuntimeError(f"CDP Runtime.evaluate failed: {desc}")
        return res.get("result", {}).get("value")

    def locator(self, selector: str) -> CdpLocator:
        """Create a CdpLocator for `selector`.

        Args:
            selector: CSS or Playwright `:has-text` selector string.

        Returns:
            CdpLocator instance.
        """
        step = {"kind": "css", "sel": selector, "parts": _split_top_level_selectors(selector), "index": None}
        return CdpLocator(self, [step])

    def query_selector(self, selector: str) -> CdpLocator | None:
        """Return the first matched CdpLocator or None (Playwright compatibility).

        Args:
            selector: CSS or Playwright selector string.

        Returns:
            First CdpLocator if matched, otherwise None.
        """
        loc = self.locator(selector)
        return loc.first if loc.count() > 0 else None

    def get_by_text(self, text: str, exact: bool = False) -> CdpLocator:
        """Create a CdpLocator matching elements by visible text.

        Args:
            text: Text substring or exact text.
            exact: Whether to require exact equality.

        Returns:
            CdpLocator instance.
        """
        step = {"kind": "text", "sel": text, "exact": exact, "index": None}
        return CdpLocator(self, [step])


class CdpBrowserContext:
    """Minimal BrowserContext shim holding open CdpPage objects and cookie export."""

    def __init__(self, pages: list[CdpPage] | None = None) -> None:
        """Initialize context with tracked pages.

        Args:
            pages: Initial list of CdpPage objects.
        """
        self.pages: list[CdpPage] = list(pages or [])

    def grant_permissions(self, permissions: list[str], origin: str = "") -> None:
        """Grant browser permissions (e.g. clipboard) via CDP `Browser.grantPermissions`.

        Args:
            permissions: Playwright-style or CDP permission names.
            origin: Target origin URL.
        """
        mapping = {
            "clipboard-read": "clipboardReadWrite",
            "clipboard-write": "clipboardSanitizedWrite",
        }
        cdp_perms = [mapping.get(p, p) for p in permissions]
        if not self.pages:
            return
        try:
            self.pages[0].transport.send(
                "Browser.grantPermissions",
                {"permissions": cdp_perms, **({"origin": origin} if origin else {})},
            )
        except Exception as exc:
            logger.debug("grant_permissions skipped: %s", exc)

    def storage_state(self, path: str | None = None) -> dict[str, Any]:
        """Export cookies via CDP `Network.getAllCookies` and optionally save JSON.

        Args:
            path: Optional file path to write storage state JSON.

        Returns:
            Playwright-compatible `{"cookies": [...], "origins": []}` dict.
        """
        open_pages = [pg for pg in self.pages if not pg.is_closed()]
        raw_cookies = (
            open_pages[0].transport.send("Network.getAllCookies", {}).get("cookies", []) if open_pages else []
        )
        cookies = [
            {
                "name": c.get("name", ""),
                "value": c.get("value", ""),
                "domain": c.get("domain", ""),
                "path": c.get("path", "/"),
                "expires": c.get("expires", -1),
                "httpOnly": bool(c.get("httpOnly", False)),
                "secure": bool(c.get("secure", False)),
                "sameSite": c.get("sameSite", "Lax"),
            }
            for c in raw_cookies
        ]
        state = {"cookies": cookies, "origins": []}
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(state, fh, indent=2)
        return state


class CdpBrowser:
    """Minimal Browser shim wrapping a Chrome debugging port and its contexts."""

    def __init__(self, port: int, pages: list[CdpPage] | None = None) -> None:
        """Initialize CDP browser wrapper.

        Args:
            port: Local Chrome debugging port.
            pages: Tracked CdpPage objects.
        """
        self.port = port
        self.contexts = [CdpBrowserContext(pages)]

    def close(self) -> None:
        """Close all tracked page transports and ask Chrome to quit via CDP."""
        pages = self.contexts[0].pages if self.contexts else []
        for pg in pages:
            if not pg.is_closed():
                try:
                    pg.transport.send("Browser.close", {})
                except Exception as exc:
                    logger.debug("Browser.close skipped: %s", exc)
                pg.transport.close()
                pg._closed = True


def connect_cdp_page(port: int, target_url: str) -> tuple[CdpBrowser, CdpBrowserContext, CdpPage]:
    """Open a new Chrome tab on `port`, attach a raw CDP transport, and navigate.

    Args:
        port: Local Chrome debugging port.
        target_url: Initial URL to open in the new tab.

    Returns:
        `(browser, context, page)` tuple compatible with `BrowserSessionManager`.
    """
    tab = _open_new_tab(port)
    target_id = str(tab["id"])
    ws_url = str(tab["webSocketDebuggerUrl"])
    transport = CdpWebSocketTransport(ws_url)
    page = CdpPage(
        transport=transport,
        target_id=target_id,
        close_fn=lambda tid: _close_tab(port, tid),
    )
    browser = CdpBrowser(port=port, pages=[page])
    context = browser.contexts[0]
    context.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://gemini.google.com")
    page.goto(target_url)
    return browser, context, page

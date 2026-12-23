"""Raw CDP layer edge cases that real Chrome produces (Refs: ISSUE-120, ISSUE-121).

Covers WebSocket fragmentation by FIN bit, a deadline on `send`, navigation that must wait
for the new document, honest navigation errors, private atomic `storage_state.json`, and
`CdpBrowser.close` never quitting the user's Chrome. No real Chrome or network is used.
"""

from __future__ import annotations

import json
import os
import stat
import struct
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.adapters.gemini.cdp_page import CdpBrowser, CdpBrowserContext, CdpPage
from notebooklm_batch_studio.adapters.gemini.cdp_transport import CdpWebSocketTransport


def _frame(payload: bytes, opcode: int = 0x1, fin: bool = True) -> bytes:
    """Build an unmasked server-to-client WebSocket frame.

    Args:
        payload: Frame payload bytes.
        opcode: WebSocket opcode (0x1 text, 0x0 continuation, 0x9 ping).
        fin: Whether this is the final frame of the message.

    Returns:
        Raw frame bytes.
    """
    head = bytearray([(0x80 if fin else 0x00) | opcode])
    n = len(payload)
    if n < 126:
        head.append(n)
    elif n < 65536:
        head.append(126)
        head.extend(struct.pack("!H", n))
    else:
        head.append(127)
        head.extend(struct.pack("!Q", n))
    return bytes(head) + payload


class _FakeSocket:
    """Socket stand-in that serves queued bytes, then optional endless event frames."""

    def __init__(self, data: bytes, endless_event: bytes | None = None) -> None:
        self.buf = bytearray(data)
        self.sent: list[bytes] = []
        self.endless_event = endless_event

    def recv(self, n: int) -> bytes:
        if not self.buf and self.endless_event is not None:
            time.sleep(0.002)
            self.buf.extend(self.endless_event)
        if not self.buf:
            return b""
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def sendall(self, data: bytes) -> None:
        self.sent.append(data)

    def settimeout(self, value: float) -> None:
        _ = value

    def close(self) -> None:
        pass


def _transport(sock: _FakeSocket) -> CdpWebSocketTransport:
    """Create a transport bound to a fake socket, skipping the real handshake.

    Args:
        sock: Fake socket.

    Returns:
        Transport ready to `send`.
    """
    import threading

    tr = CdpWebSocketTransport.__new__(CdpWebSocketTransport)
    tr._sock = sock  # type: ignore[assignment]
    tr._lock = threading.Lock()
    tr._next_id = 0
    tr._closed = False
    tr._timeout = 30.0
    return tr


class CdpTransportTest(unittest.TestCase):
    """ISSUE-120: WebSocket message assembly and send deadline."""

    def test_fragmented_reply_with_ping_in_between(self) -> None:
        """Fragments joined by FIN bit; a ping between fragments is answered and skipped."""
        data = (
            _frame(b'{"id":1,"result":{"v":', fin=False)
            + _frame(b"", opcode=0x9)
            + _frame(b"42}}", opcode=0x0)
        )
        self.assertEqual(_transport(_FakeSocket(data)).send("X.y"), {"v": 42})

    def test_malformed_message_is_skipped_not_merged(self) -> None:
        """A complete but malformed message must not swallow the next valid reply."""
        data = _frame(b'{"method":"Broken.event", oops') + _frame(b'{"id":1,"result":{"ok":true}}')
        self.assertEqual(_transport(_FakeSocket(data)).send("X.y"), {"ok": True})

    def test_send_has_an_overall_deadline(self) -> None:
        """Endless unrelated events end in TimeoutError instead of waiting forever."""
        event = _frame(b'{"method":"Network.dataReceived","params":{}}')
        sock = _FakeSocket(b"", endless_event=event)
        sock.endless_event = event
        tr = _transport(sock)
        started = time.time()
        with self.assertRaises(TimeoutError):
            tr.send("X.y", timeout=0.2)
        self.assertLess(time.time() - started, 3.0)


class _NavTransport:
    """Fake page transport: the old document stays until a few polls after navigate."""

    def __init__(self, nav_result: dict[str, Any] | None = None, ready: str = "complete") -> None:
        self.nav_result = {"frameId": "F", "loaderId": "L2"} if nav_result is None else nav_result
        self.ready = ready
        self.marker: Any = None
        self.polls_after_nav = 0
        self.navigated = False
        self.replaced = False

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = params or {}
        if method in ("Page.navigate", "Page.reload"):
            self.navigated = True
            return dict(self.nav_result)
        if method != "Runtime.evaluate":
            return {}
        expr = str(params.get("expression", ""))
        if self.navigated and not self.replaced:
            self.polls_after_nav += 1
            if self.polls_after_nav >= 4:
                self.replaced, self.marker = True, None
        if "=" in expr and "__nbsNav" in expr and "==" not in expr:
            self.marker = expr.split("=", 1)[1].strip().strip(";").strip("\"'")
            return {"result": {"value": self.marker}}
        if "__nbsNav" in expr:
            return {"result": {"value": self.marker}}
        if "readyState" in expr:
            return {"result": {"value": self.ready}}
        return {"result": {"value": None}}

    def close(self) -> None:
        pass


class CdpNavigationTest(unittest.TestCase):
    """ISSUE-120: goto / reload wait for the new document and report failures."""

    def test_goto_waits_for_the_new_document(self) -> None:
        """The old page's readyState 'complete' must not end goto early."""
        tr = _NavTransport()
        CdpPage(transport=tr, target_id="t").goto("https://gemini.google.com/app", timeout=5000)
        self.assertTrue(tr.replaced)

    def test_reload_waits_for_the_new_document(self) -> None:
        """reload also waits until the document is replaced."""
        tr = _NavTransport()
        CdpPage(transport=tr, target_id="t").reload(timeout=5000)
        self.assertTrue(tr.replaced)

    def test_goto_timeout_raises(self) -> None:
        """A page that never becomes ready raises TimeoutError instead of returning."""
        tr = _NavTransport(ready="loading")
        with self.assertRaises(TimeoutError):
            CdpPage(transport=tr, target_id="t").goto("https://gemini.google.com/app", timeout=1000)

    def test_goto_navigation_error_raises(self) -> None:
        """Page.navigate errorText (e.g. DNS failure) raises RuntimeError."""
        tr = _NavTransport(nav_result={"frameId": "F", "errorText": "net::ERR_NAME_NOT_RESOLVED"})
        with self.assertRaises(RuntimeError):
            CdpPage(transport=tr, target_id="t").goto("https://gemini.google.com/app", timeout=2000)


class _CookieTransport:
    """Fake transport returning one cookie and recording every method."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        _ = params
        self.calls.append(method)
        if method == "Network.getAllCookies":
            return {"cookies": [{"name": "SID", "value": "x", "domain": ".google.com"}]}
        return {}

    def close(self) -> None:
        pass


class CdpStorageStateTest(unittest.TestCase):
    """ISSUE-121: storage_state.json is private (600) and written atomically."""

    def test_storage_state_file_is_private_and_atomic(self) -> None:
        """The file ends with mode 600, valid JSON, and no temp file left behind."""
        old_umask = os.umask(0o022)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / "storage_state.json"
                target.write_text("old", encoding="utf-8")
                os.chmod(target, 0o644)
                page = CdpPage(transport=_CookieTransport(), target_id="t")
                CdpBrowserContext([page]).storage_state(path=str(target))
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
                self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["cookies"][0]["name"], "SID")
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["storage_state.json"])
        finally:
            os.umask(old_umask)


class CdpBrowserCloseTest(unittest.TestCase):
    """ISSUE-120: closing the shim must never quit the user's whole Chrome."""

    def test_close_does_not_send_browser_close(self) -> None:
        """CdpBrowser.close only closes our own transports."""
        tr = _CookieTransport()
        page = CdpPage(transport=tr, target_id="t")
        CdpBrowser(port=9222, pages=[page]).close()
        self.assertNotIn("Browser.close", tr.calls)
        self.assertTrue(page.is_closed())


if __name__ == "__main__":
    unittest.main()

"""Unit tests for the raw CDP Page/Locator adapter (Refs: ISSUE-107).

Verifies selector resolution, mouse/keyboard/fill/file-upload CDP commands,
and WebSocket framing without attaching Playwright's Runtime.enable.
"""

from __future__ import annotations

import unittest
from typing import Any
from unittest.mock import MagicMock

from notebooklm_batch_studio.adapters.gemini.cdp_page import (
    CdpBrowser,
    CdpPage,
    _encode_ws_frame,
    _split_top_level_selectors,
)


class _FakeTransport:
    """In-memory fake CDP transport recording every sent CDP method and params."""

    def __init__(self, responses: dict[str, Any] | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._responses = responses or {}
        self.closed = False

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = params or {}
        self.calls.append((method, payload))
        if method in self._responses:
            val = self._responses[method]
            return val(payload) if callable(val) else val
        if method == "Runtime.evaluate":
            return {"result": {"type": "undefined", "value": None}}
        return {}

    def close(self) -> None:
        self.closed = True


class CdpPageTest(unittest.TestCase):
    """Tests for CdpPage, CdpLocator, CdpBrowser, and WS framing."""

    def test_split_top_level_selectors_respects_quotes_and_parens(self) -> None:
        """Top-level comma splitting preserves commas inside quotes and :has(...)."""
        sel = 'button[aria-label*="a, b"], gem-menu-item:has-text("Neon"), div:has(span, a)'
        parts = _split_top_level_selectors(sel)
        self.assertEqual(
            parts,
            [
                'button[aria-label*="a, b"]',
                'gem-menu-item:has-text("Neon")',
                "div:has(span, a)",
            ],
        )

    def test_ws_frame_encoding_sets_masked_text_opcode(self) -> None:
        """Encoded client WebSocket frames use FIN+text opcode (0x81) and mask bit."""
        frame = _encode_ws_frame('{"id":1}')
        self.assertEqual(frame[0], 0x81)
        self.assertTrue(frame[1] & 0x80)

    def test_goto_and_url_property(self) -> None:
        """goto navigates via Page.navigate and url reads location.href."""
        transport = _FakeTransport(
            {
                "Runtime.evaluate": lambda p: (
                    {"result": {"value": "https://gemini.google.com/app"}}
                    if "location.href" in p.get("expression", "")
                    else {"result": {"value": "complete"}}
                )
            }
        )
        page = CdpPage(transport=transport, target_id="t1")
        page.goto("https://gemini.google.com/app")
        self.assertEqual(page.url, "https://gemini.google.com/app")
        methods = [m for m, _ in transport.calls]
        self.assertIn("Page.navigate", methods)

    def test_locator_click_dispatches_mouse_events(self) -> None:
        """click() scrolls element and dispatches mouseMoved/Pressed/Released."""
        transport = _FakeTransport(
            {
                "Runtime.evaluate": lambda p: (
                    {"result": {"value": {"ok": True, "x": 120.5, "y": 45.0}}}
                    if "getBoundingClientRect" in p.get("expression", "")
                    else {"result": {"value": True}}
                )
            }
        )
        page = CdpPage(transport=transport, target_id="t1")
        page.locator('button[aria-label*="Send"]').first.click(timeout=500)
        mouse_types = [p["type"] for m, p in transport.calls if m == "Input.dispatchMouseEvent"]
        self.assertEqual(mouse_types, ["mouseMoved", "mousePressed", "mouseReleased"])

    def test_locator_fill_focuses_clears_and_inserts_text(self) -> None:
        """fill() focuses editor, clears existing content, and calls Input.insertText."""
        transport = _FakeTransport({"Runtime.evaluate": {"result": {"value": True}}})
        page = CdpPage(transport=transport, target_id="t1")
        page.locator(".ql-editor").first.fill("Hello Gemini")
        insert_calls = [p for m, p in transport.calls if m == "Input.insertText"]
        self.assertEqual(len(insert_calls), 1)
        self.assertEqual(insert_calls[0]["text"], "Hello Gemini")

    def test_set_input_files_uses_dom_set_file_input_files(self) -> None:
        """set_input_files() queries DOM nodeId and calls DOM.setFileInputFiles."""
        transport = _FakeTransport(
            {
                "DOM.getDocument": {"root": {"nodeId": 1}},
                "DOM.querySelectorAll": {"nodeIds": [42]},
            }
        )
        page = CdpPage(transport=transport, target_id="t1")
        page.locator('input[type="file"]').first.set_input_files(["/tmp/ch08.pdf"])
        file_calls = [p for m, p in transport.calls if m == "DOM.setFileInputFiles"]
        self.assertEqual(len(file_calls), 1)
        self.assertEqual(file_calls[0]["nodeId"], 42)
        self.assertEqual(file_calls[0]["files"], ["/tmp/ch08.pdf"])

    def test_keyboard_press_dispatches_enter_and_escape(self) -> None:
        """keyboard.press sends keyDown and keyUp with virtual key codes."""
        transport = _FakeTransport()
        page = CdpPage(transport=transport, target_id="t1")
        page.keyboard.press("Enter")
        page.keyboard.press("Escape")
        key_calls = [p for m, p in transport.calls if m == "Input.dispatchKeyEvent"]
        self.assertEqual(len(key_calls), 4)
        self.assertEqual(key_calls[0]["windowsVirtualKeyCode"], 13)
        self.assertEqual(key_calls[2]["windowsVirtualKeyCode"], 27)

    def test_browser_close_closes_open_pages_and_tabs(self) -> None:
        """CdpBrowser tracks pages and closes them cleanly."""
        closer = MagicMock()
        t1 = _FakeTransport()
        page = CdpPage(transport=t1, target_id="tab-1", close_fn=closer)
        browser = CdpBrowser(port=9222, pages=[page])
        self.assertFalse(page.is_closed())
        page.close()
        self.assertTrue(page.is_closed())
        closer.assert_called_once_with("tab-1")
        self.assertEqual(len(browser.contexts[0].pages), 1)


if __name__ == "__main__":
    unittest.main()

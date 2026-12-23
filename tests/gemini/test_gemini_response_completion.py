"""Reading a Gemini reply: wait for the real end and never trust an unrelated clipboard.

Runs a real headless Chromium page that imitates Gemini (stop button while generating, a
copy button that appears before the text is finished, a page-level clipboard) instead of a
fake driver, because fake drivers never showed these behaviours (Refs: ISSUE-111, ISSUE-112,
ISSUE-115). The system clipboard (`pbpaste`) is always patched; tests never touch it.
"""

from __future__ import annotations

import subprocess
import unittest
from typing import Any
from unittest import mock

from playwright.sync_api import sync_playwright

from notebooklm_batch_studio.adapters.gemini import response_reader
from notebooklm_batch_studio.adapters.gemini.errors import GeminiAutomationError
from notebooklm_batch_studio.adapters.gemini.web_driver import GeminiWebDriver
from tests.browser_support import SKIP_REASON, chromium_available

_PAGE = """
<!DOCTYPE html>
<html><body>
  <div class="chat">
    <model-response id="r1">
      <div class="markdown" id="body">模組一 心智圖：第一段內容已經出現，後面還在生成中</div>
      <button aria-label="Copy" id="copy">Copy</button>
    </model-response>
  </div>
  <button aria-label="Stop response" id="stop">Stop</button>
  <script>
    window.__clip = "";
    window.__readFails = false;
    Object.defineProperty(navigator, "clipboard", { value: {
      readText: async () => {
        if (window.__readFails) throw new Error("Document is not focused");
        return window.__clip;
      },
      writeText: async (t) => { window.__clip = t; },
    }});
    document.getElementById("copy").addEventListener("click", () => {
      window.__clip = window.__markdownFor(document.getElementById("body").innerText);
    });
    window.__markdownFor = (text) => "## " + text.replace("：", "：\\n\\n**") + "**";
  </script>
</body></html>
"""

_FINISH_LATER = """() => {
  setTimeout(() => {
    document.getElementById("body").innerText += "，第二段補完全部內容 [END_OF_NOTE]";
  }, 900);
  setTimeout(() => document.getElementById("stop").remove(), 1300);
}"""


def _fast_driver(page: Any) -> GeminiWebDriver:
    """Build a driver with a short poll interval and stability window for tests.

    Args:
        page: Playwright page showing the fake Gemini chat.

    Returns:
        Driver whose baseline says no reply existed before the prompt.
    """
    driver = GeminiWebDriver(page=page)
    driver._baseline_response_count = 0
    driver._response_reader.poll_ms = 150
    driver._response_reader.stable_seconds = 0.6
    return driver


def _pbpaste(text: str) -> mock._patch[Any]:
    """Patch the `pbpaste` fallback so it returns `text` instead of the real clipboard.

    Args:
        text: What the fake system clipboard holds.

    Returns:
        An active-able `mock.patch` of `subprocess.run` inside `response_reader`.
    """
    done = subprocess.CompletedProcess(args=["pbpaste"], returncode=0, stdout=text, stderr="")
    return mock.patch.object(response_reader.subprocess, "run", return_value=done)


@unittest.skipUnless(chromium_available(), SKIP_REASON)
class GeminiResponseCompletionTest(unittest.TestCase):
    """ISSUE-111 / ISSUE-112 regression tests on a real Chromium page."""

    def _run(self, setup_js: str | None, pb_text: str = "") -> tuple[str, GeminiWebDriver]:
        """Open the fake chat, run `setup_js`, and read the reply.

        Args:
            setup_js: Script run on the page before reading, or None.
            pb_text: Fake system clipboard content for the `pbpaste` fallback.

        Returns:
            `(reply text, driver)`.
        """
        with (
            sync_playwright() as p,
            _pbpaste(pb_text),
            mock.patch.object(response_reader.sys, "platform", "darwin"),
        ):
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_content(_PAGE)
            if setup_js:
                page.evaluate(setup_js)
            driver = _fast_driver(page)
            try:
                text = driver.get_last_response_markdown(timeout_seconds=15)
            finally:
                browser.close()
        return text, driver

    def test_reply_is_read_only_after_generation_ends(self) -> None:
        """ISSUE-111: a copy button visible mid-generation must not end the wait early."""
        text, _ = self._run(_FINISH_LATER)
        self.assertIn("[END_OF_NOTE]", text)
        self.assertIn("第二段補完全部內容", text)

    def test_unrelated_system_clipboard_is_not_saved(self) -> None:
        """ISSUE-112: when the page clipboard fails, unrelated pbpaste text is rejected."""
        setup = "() => { window.__readFails = true; document.getElementById('stop').remove(); }"
        foreign = "使用者自己剛剛複製的一段無關文字，絕對不能被存成筆記內容"
        text, driver = self._run(setup, pb_text=foreign)
        self.assertNotIn("無關文字", text)
        self.assertIn("第一段內容已經出現", text)
        self.assertTrue(driver.was_dom_fallback)

    def test_matching_clipboard_markdown_is_kept(self) -> None:
        """ISSUE-112: clipboard Markdown that matches the page text is used as is."""
        text, driver = self._run("() => document.getElementById('stop').remove()")
        self.assertTrue(text.startswith("## 模組一"))
        self.assertIn("**", text)
        self.assertFalse(driver.was_dom_fallback)
        self.assertEqual(driver.last_read_source, "action_bar_button")


class ClipboardMatchTest(unittest.TestCase):
    """Pure checks for `clipboard_matches_dom` (Refs: ISSUE-112)."""

    def test_markdown_of_same_reply_matches(self) -> None:
        """Markdown symbols and line breaks do not stop a match."""
        dom = "Gemini said\n模組一 心智圖\n重點：細胞膜由磷脂雙層構成"
        self.assertTrue(
            response_reader.clipboard_matches_dom("## 模組一 心智圖\n\n**重點**：細胞膜由磷脂雙層構成", dom)
        )

    def test_other_text_or_partial_copy_does_not_match(self) -> None:
        """Unrelated text and a copy far shorter than the page are rejected."""
        dom = "模組二 詳細大綱：第一節介紹研究方法，第二節介紹資料分析，第三節總結" * 3
        self.assertFalse(response_reader.clipboard_matches_dom("使用者自己複製的一段無關文字內容", dom))
        self.assertFalse(response_reader.clipboard_matches_dom("模組二 詳細大綱：第一節", dom))


class SendBaselineTest(unittest.TestCase):
    """Baseline recording must not silently fall back to zero (Refs: ISSUE-111)."""

    def test_unreadable_reply_count_stops_the_send(self) -> None:
        """When the reply count cannot be read, sending stops instead of using 0."""
        page = mock.MagicMock()
        page.locator.return_value.count.side_effect = RuntimeError("target closed")
        driver = GeminiWebDriver(page=page)
        with self.assertRaises(GeminiAutomationError):
            response_reader.record_send_baselines(driver)


if __name__ == "__main__":
    unittest.main()

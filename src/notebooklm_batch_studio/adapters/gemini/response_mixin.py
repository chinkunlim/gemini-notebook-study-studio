"""Read the latest Gemini answer as Markdown via the copy buttons, with a DOM fallback."""

from __future__ import annotations

import logging
import time
from typing import Any

from notebooklm_batch_studio.adapters.gemini import response_reader
from notebooklm_batch_studio.adapters.gemini.errors import (
    GeminiAutomationError,
)

logger = logging.getLogger(__name__)


class GeminiResponseReader:
    """Read the latest Gemini answer as Markdown via copy buttons (composed by GeminiWebDriver)."""

    def __init__(self, driver: Any) -> None:
        """Initialize reader with its owning GeminiWebDriver instance.

        Args:
            driver: Owning GeminiWebDriver instance.
        """
        self._driver = driver
        # Poll interval and how long the reply text must stay unchanged after the stop
        # button disappears before it counts as finished (Refs: ISSUE-111).
        self.poll_ms = 2000
        self.stable_seconds = 3.0

    def click_and_read_clipboard(self, btn_locator: Any, source_name: str) -> str | None:
        """點擊指定複製按鈕並讀取剪貼簿文字。

        Args:
            btn_locator: 按鈕 Locator 實體。
            source_name: 來源標識（用於日誌與狀態追蹤）。

        Returns:
            若複製成功且長度足夠傳回字串，否則為 None。
        """
        return response_reader.click_and_read_clipboard(self._driver, btn_locator, source_name)

    def try_copy_action_bar(self, target_scope: Any) -> str | None:
        """嘗試透過最後一則回覆動作列之「複製」按鈕讀取內容。

        Args:
            target_scope: 鎖定之最後一則回覆 Locator 範圍。

        Returns:
            若成功傳回 Markdown，否則為 None。
        """
        return response_reader.try_copy_action_bar(self._driver, target_scope)

    def try_copy_code_block(self, target_scope: Any) -> str | None:
        """嘗試透過回覆內「Markdown」程式碼區塊之複製圖示讀取內容。

        Args:
            target_scope: 鎖定之最後一則回覆 Locator 範圍。

        Returns:
            若成功傳回 Markdown，否則為 None。
        """
        return response_reader.try_copy_code_block(self._driver, target_scope)

    def copy_via_button(self) -> str | None:
        """嘗試從最後一則回應的「複製」按鈕讀取剪貼簿文字 (Refs: note-studio ISSUE-058)。

        Returns:
            若複製成功傳回字串，否則為 None。
        """
        return response_reader.copy_via_button(self._driver)

    def read_response_fallback(self) -> str | None:
        """備援機制：直接讀取最後一則回應容器文字並寫入診斷檔。

        Returns:
            若成功傳回字串，否則為 None。
        """
        return response_reader.read_response_fallback(self._driver)

    def is_valid_new_response(self, text: str) -> bool:
        """檢驗擷取文字是否為本輪有效的新生成內容。

        Args:
            text: 擷取之候選文字。

        Returns:
            若為有效新內容則回傳 True，否則為 False。
        """
        if not text or len(text.strip()) < 15:
            return False
        if self._driver._last_sent_prompt and text.strip() == self._driver._last_sent_prompt.strip():
            return False
        baseline = self._driver._baseline_response_text
        if baseline and text.strip() == baseline.strip():
            return False
        return True

    def get_last_response_markdown(self, timeout_seconds: int = 360) -> str:
        """等待生成真正結束後讀取最後一則回覆的 Markdown（Refs: ISSUE-111、ISSUE-112）。

        完成條件：生成指示器（停止按鈕）不見，且頁面上的回覆文字連續 `stable_seconds`
        秒沒有變化。複製按鈕早在生成中就會出現，所以不能當成完成訊號。完成後才按複製；
        剪貼簿內容必須和頁面文字一致才採用，否則改用頁面文字（`was_dom_fallback=True`）。
        結束標記由 `step_validator` 檢查。

        Args:
            timeout_seconds: 最大等待生成時間（秒）。

        Returns:
            回覆的 Markdown（或頁面文字備援）。

        Raises:
            GeminiAutomationError: 等待超時仍沒有完成的新回覆時。
            GeminiQuotaExceededError: 當生成過程中達到配額上限時。
        """
        drv = self._driver
        gen_sel = drv.selectors.get("generating_indicator", "")
        start_t = last_log_t = time.time()
        seen_text: str | None = None
        seen_since = start_t
        while (time.time() - start_t) < timeout_seconds:
            drv.assert_quota_available()
            if time.time() - last_log_t >= 30:
                elapsed = int(time.time() - start_t)
                logger.info("Waiting for Gemini response... elapsed %ds / max %ds", elapsed, timeout_seconds)
                last_log_t = time.time()
            dom_text = None
            if not response_reader.is_response_generating(drv, gen_sel):
                dom_text = response_reader.read_last_response_text(drv)
            if dom_text is None or not self.is_valid_new_response(dom_text):
                seen_text = None
            elif dom_text != seen_text:
                seen_text, seen_since = dom_text, time.time()
            elif time.time() - seen_since >= self.stable_seconds:
                return self._finish_read(dom_text)
            drv._pause(self.poll_ms, "get_last_response_markdown", sleep_fallback=True)
        raise GeminiAutomationError(f"等待 Gemini 生成超時 ({timeout_seconds}s)")

    def _finish_read(self, dom_text: str) -> str:
        """Copy the finished reply; keep the clipboard text only if it matches the page.

        Args:
            dom_text: Settled rendered text of the newest reply.

        Returns:
            Markdown from the copy button, or the page text when the clipboard disagrees.
        """
        drv = self._driver
        copied = self.copy_via_button()
        if copied is not None and response_reader.clipboard_matches_dom(copied, dom_text):
            drv._baseline_response_text = copied
            return copied
        if copied is not None:
            logger.warning(
                "Clipboard text (%d chars) does not match the reply on the page (%d chars); "
                "using the page text (Refs: ISSUE-112)",
                len(copied),
                len(dom_text),
            )
        fallback = self.read_response_fallback()
        text = fallback if fallback and self.is_valid_new_response(fallback) else dom_text
        drv.was_dom_fallback = True
        drv.last_read_source = "dom"
        drv._baseline_response_text = text
        return text

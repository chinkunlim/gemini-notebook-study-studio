"""Contract tests ensuring GeminiWebDriver implements all NotePipelineService driver methods."""

from __future__ import annotations

import logging
import unittest
from pathlib import Path
from unittest import mock

from notebooklm_batch_studio.adapters.gemini.web_driver import GeminiWebDriver

logger = logging.getLogger(__name__)


class GeminiWebDriverContractTest(unittest.TestCase):
    """Verify GeminiWebDriver exposes the NotePipelineService driver interface."""

    def _make_driver(self) -> GeminiWebDriver:
        """Create a GeminiWebDriver bound to a mocked Playwright page.

        Returns:
            GeminiWebDriver instance.
        """
        page = mock.MagicMock()
        return GeminiWebDriver(page=page)

    def test_note_pipeline_methods_delegate_cleanly(self) -> None:
        """open_chapter_chat, set_model, rename_chat, and send_prompt_and_read exist and delegate."""
        drv = self._make_driver()
        with (
            mock.patch.object(drv, "start_new_chat") as mock_start,
            mock.patch.object(drv, "select_model") as mock_sel,
            mock.patch.object(drv, "rename_current_chat", return_value=True) as mock_ren,
            mock.patch.object(drv, "verify_pre_send_model") as mock_ver,
            mock.patch.object(drv, "send_prompt") as mock_send,
            mock.patch.object(drv, "get_last_response_markdown", return_value="# Note") as mock_read,
        ):
            drv.open_chapter_chat("Ch01")
            drv.set_model("4 Argon")
            renamed = drv.rename_chat("Ch01")
            reply = drv.send_prompt_and_read("hello", expected_model="4 Argon", timeout_seconds=120)

        mock_start.assert_called_once_with("Ch01")
        mock_sel.assert_called_once_with("4 Argon")
        mock_ren.assert_called_once_with("Ch01")
        self.assertTrue(renamed)
        mock_ver.assert_called_once_with("4 Argon")
        mock_send.assert_called_once_with("hello")
        mock_read.assert_called_once_with(timeout_seconds=120)
        self.assertEqual(reply, "# Note")
        self.assertTrue(callable(drv.upload_files))
        self.assertIsInstance(Path("x.pdf"), Path)

    def test_open_notebook_chat_clicks_sidebar_notebook(self) -> None:
        """open_notebook_chat locates the matching Notebook in the Gemini Web sidebar."""
        drv = self._make_driver()
        item = mock.MagicMock()
        item.is_visible.return_value = True
        loc = mock.MagicMock()
        loc.count.return_value = 1
        loc.nth.return_value = item
        drv.page.get_by_text.return_value = loc
        with mock.patch.object(drv, "_pause"):
            opened = drv.open_notebook_chat("社會心理學", "114-2_CP20100")
        self.assertTrue(opened)
        item.click.assert_called_once()

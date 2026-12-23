"""Uploading a PDF to Gemini must fail loudly when it never finishes (Refs: ISSUE-119).

`_wait_upload_chip_ready` used to return silently after 25 s, so the prompt was sent
without the PDF and Gemini answered from nothing.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from notebooklm_batch_studio.adapters.gemini import chat_actions
from notebooklm_batch_studio.adapters.gemini.errors import GeminiAutomationError


def _driver(chip_text: str, spinning: bool) -> MagicMock:
    """Build a fake driver whose page shows one upload chip.

    Args:
        chip_text: Text shown in the upload preview chip ("" while uploading).
        spinning: Whether the upload progress spinner is still shown.

    Returns:
        MagicMock driver with `page.locator` answering chip and spinner selectors.
    """
    chips = MagicMock()
    chips.count.return_value = 1
    chips.nth.return_value.inner_text.return_value = chip_text
    spinner = MagicMock()
    spinner.count.return_value = 1 if spinning else 0

    def _locator(sel: str) -> MagicMock:
        return spinner if "spinner" in sel or "progressbar" in sel else chips

    drv = MagicMock()
    drv.page.locator.side_effect = _locator
    return drv


class GeminiUploadWaitTest(unittest.TestCase):
    """ISSUE-119: the upload wait raises instead of sending without the file."""

    def test_upload_never_ready_raises(self) -> None:
        """A chip that keeps spinning until the deadline raises the given error class."""
        with self.assertRaises(GeminiAutomationError):
            chat_actions._wait_upload_chip_ready(_driver("", spinning=True), 3, GeminiAutomationError)

    def test_ready_chip_returns(self) -> None:
        """A chip showing the file name with no spinner returns normally."""
        chat_actions._wait_upload_chip_ready(_driver("ch01.pdf", spinning=False), 3, GeminiAutomationError)


if __name__ == "__main__":
    unittest.main()

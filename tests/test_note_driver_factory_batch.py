"""Batch note generation must close its Gemini tab right away (Refs: ISSUE-114).

`build_note_driver_factory` used `auto_close=False`, so every chapter (success or failure)
kept the Chrome tab for up to 180 seconds before the next chapter could start.
"""

from __future__ import annotations

import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from typing import Any, Generator
from unittest import mock

from notebooklm_batch_studio.adapters import note_driver_factory
from notebooklm_batch_studio.domain.note_pipeline import NoteBackend


class NoteDriverFactoryBatchTest(unittest.TestCase):
    """The Gemini Web factory opens drivers that close their tab on exit."""

    def test_gemini_web_driver_options_auto_close(self) -> None:
        """ISSUE-114: batch driver options use auto_close=True (no 180 s window hold)."""
        seen: list[Any] = []

        class _FakeManager:
            """Record the options passed to open_driver."""

            def __init__(self, config: Any) -> None:
                self.config = config

            @contextmanager
            def open_driver(self, options: Any = None) -> Generator[str, None, None]:
                seen.append(options)
                yield "driver"

        with mock.patch.object(note_driver_factory, "BrowserSessionManager", _FakeManager):
            factory = note_driver_factory.build_note_driver_factory(SimpleNamespace())
            with factory(SimpleNamespace(backend=NoteBackend.GEMINI_WEB)) as drv:
                self.assertEqual(drv, "driver")
        self.assertEqual(len(seen), 1)
        self.assertTrue(seen[0].auto_close)


if __name__ == "__main__":
    unittest.main()

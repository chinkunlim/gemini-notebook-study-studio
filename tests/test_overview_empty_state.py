"""SPEC-030 R11: with no course yet, 研讀總覽 offers a button that opens the add-course wizard."""

from __future__ import annotations

import logging
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"


class OverviewEmptyStateTest(unittest.TestCase):
    """The first screen a new user sees has one clear next step."""

    def test_no_course_state_has_add_course_button(self) -> None:
        """loadTodayPanel's no-course branch renders a button calling openAddModal()."""
        js = (STATIC / "studio.js").read_text(encoding="utf-8")
        body = js[js.index("async function loadTodayPanel") :]
        empty_branch = body[: body.index("return;")]
        self.assertIn('data-on-click="openAddModal()"', empty_branch)


if __name__ == "__main__":
    unittest.main()

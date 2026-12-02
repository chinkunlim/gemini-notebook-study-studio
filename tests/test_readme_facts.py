"""SPEC-035 R6 / S4: numbers and page names in the README match the code (feature inventory)."""

from __future__ import annotations

import importlib.util
import logging
import re
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("feature_inventory", ROOT / "scripts" / "feature_inventory.py")
assert _spec and _spec.loader
inventory = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inventory)


class ReadmeFactsTest(unittest.TestCase):
    """SPEC-035 S4."""

    def setUp(self) -> None:
        """Read the README."""
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_page_count_and_names(self) -> None:
        """「網頁有 N 個頁面」equals the dock pages, and every page is described by name."""
        views = inventory.web_views()
        m = re.search(r"網頁有 (\d+) 個頁面", self.readme)
        assert m is not None, "README must state how many pages the web app has"
        self.assertEqual(int(m.group(1)), len(views))
        for _view, label in views:
            self.assertIn(f"**{label}**", self.readme, label)

    def test_workbench_items_are_named(self) -> None:
        """Every workbench item appears in the 研讀工作室 description."""
        studio = next(line for line in self.readme.splitlines() if line.startswith("- **研讀工作室**"))
        for _item, name in inventory.workbench_items():
            self.assertIn(name, studio, name)


if __name__ == "__main__":
    unittest.main()

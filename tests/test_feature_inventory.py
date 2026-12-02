"""SPEC-032 R27: docs/product/FEATURE_INVENTORY.md matches the code (scripts/feature_inventory.py)."""

from __future__ import annotations

import logging
import subprocess
import sys
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


class FeatureInventoryTest(unittest.TestCase):
    """SPEC-032 R27."""

    def test_inventory_is_up_to_date(self) -> None:
        """The generated inventory equals the committed file."""
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "feature_inventory.py"), "--check"],
            capture_output=True,
            text=True,
            timeout=180,
            cwd=ROOT,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr[-1500:])

    def test_inventory_lists_counts_and_rules(self) -> None:
        """Counts, the usage source and the keep / merge / remove rules are in the file."""
        text = (ROOT / "docs" / "product" / "FEATURE_INVENTORY.md").read_text(encoding="utf-8")
        for needle in ("## 數量", "MCP 工具（完整）", "## 使用量從哪裡來", "## 去留規則", "`get_study_plan`"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()

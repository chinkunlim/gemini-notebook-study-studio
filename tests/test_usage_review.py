"""SPEC-033 R12 / S12: the feature review lists never-used and long-idle features from real code lists."""

from __future__ import annotations

import logging
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from notebooklm_batch_studio.services.feature_usage import usage_review

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 30, tzinfo=UTC)


class UsageReviewTest(unittest.TestCase):
    """SPEC-033 S12."""

    def test_never_used_and_idle_are_listed(self) -> None:
        """Never used comes first; recently used is left out; idle beyond the threshold is listed."""
        known = {"view": ["studio", "record"], "action": ["go", "oldThing", "newThing"]}
        used = {
            "view:studio": (40, NOW - timedelta(days=1)),
            "go": (300, NOW - timedelta(days=2)),
            "oldThing": (3, NOW - timedelta(days=40)),
        }
        review = usage_review(known, used, days=28, now=NOW)
        self.assertEqual([r["name"] for r in review["view"]], ["record"])
        self.assertEqual(
            [(r["name"], r["idle_days"]) for r in review["action"]], [("newThing", None), ("oldThing", 40)]
        )

    def test_script_reads_a_database(self) -> None:
        """scripts/usage_review.py reads a feature_usage table read-only and prints each kind."""
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "app.db"
            with sqlite3.connect(db) as con:
                con.execute(
                    "CREATE TABLE feature_usage (name TEXT, count INT, first_used_at TEXT, last_used_at TEXT)"
                )
                stamp = datetime.now(UTC).isoformat()
                con.execute("INSERT INTO feature_usage VALUES ('view:studio', 5, ?, ?)", (stamp, stamp))
            done = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "usage_review.py"), "--days", "28", "--db", str(db)],
                capture_output=True,
                text=True,
                timeout=120,
            )
        self.assertEqual(done.returncode, 0, done.stderr[-1500:])
        self.assertIn("## 頁面", done.stdout)
        self.assertIn("record：從未使用", done.stdout)
        self.assertNotIn("studio：", done.stdout.split("## 工作台項目")[0])


if __name__ == "__main__":
    unittest.main()

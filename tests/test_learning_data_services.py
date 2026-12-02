"""SPEC-031 R21–R24, R29: learning insights, local feature usage, deleted/ retention, learning data export."""

from __future__ import annotations

import csv
import io
import logging
import os
import tempfile
import time
import unittest
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from notebooklm_batch_studio.services.data_retention import list_expired, purge_expired
from notebooklm_batch_studio.services.feature_usage import unused_features
from notebooklm_batch_studio.services.learning_export import build_export_zip
from notebooklm_batch_studio.services.learning_insights import Activity, Attempt, compute_insights

logger = logging.getLogger(__name__)

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def _attempt(days_ago: float, lecture: int, score: int, variant: str = "quiz_1") -> Attempt:
    """Quiz attempt helper.

    Args:
        days_ago: How long ago.
        lecture: Lecture number.
        score: Correct answers out of 10.
        variant: Quiz variant.

    Returns:
        Attempt.
    """
    return Attempt("C1", lecture, variant, score, 10, NOW - timedelta(days=days_ago))


class InsightsTest(unittest.TestCase):
    """SPEC-031 R21."""

    def test_weekly_lectures_gain_and_streak(self) -> None:
        """Lectures touched this week, second-attempt gain, and consecutive days with activity."""
        attempts = [_attempt(10, 1, 4), _attempt(2, 1, 7), _attempt(1, 2, 5), _attempt(0, 3, 9, "quiz_2")]
        reviews = [Activity("C1", 4, NOW - timedelta(days=0.5)), Activity("C1", 1, NOW - timedelta(days=20))]
        out = compute_insights(attempts, reviews, now=NOW)
        self.assertEqual(out["weekly_reviewed_lectures"][-1]["lectures"], 4)  # L1, L2, L3, L4 this week
        self.assertEqual(out["second_attempt_gain"]["pairs"], 1)
        self.assertAlmostEqual(out["second_attempt_gain"]["average_points"], 30.0)
        self.assertEqual(out["streak_days"], 3)  # today, yesterday, 2 days ago
        self.assertEqual(len(out["weekly_reviewed_lectures"]), 4)

    def test_empty(self) -> None:
        """No data gives zeros, not errors."""
        out = compute_insights([], [], now=NOW)
        self.assertEqual(out["streak_days"], 0)
        self.assertIsNone(out["second_attempt_gain"]["average_points"])


class UsageTest(unittest.TestCase):
    """SPEC-031 R22 / R29."""

    def test_unused_only_after_30_days_of_tracking(self) -> None:
        """Nothing is suggested in the first 30 days; afterwards, features idle 30+ days are listed."""
        rows = {"go": NOW - timedelta(days=1), "openCramMode": NOW - timedelta(days=40)}
        self.assertEqual(unused_features(rows, tracking_since=NOW - timedelta(days=10), now=NOW), [])
        names = [r["name"] for r in unused_features(rows, tracking_since=NOW - timedelta(days=45), now=NOW)]
        self.assertEqual(names, ["openCramMode"])


class RetentionTest(unittest.TestCase):
    """SPEC-031 R23."""

    def setUp(self) -> None:
        """A deleted/ folder with one old and one recent entry."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.deleted = Path(self.tmp.name) / "deleted"
        old = self.deleted / "old-course"
        old.mkdir(parents=True)
        (old / "a.pdf").write_bytes(b"x" * 100)
        past = time.time() - 120 * 86400
        os.utime(old / "a.pdf", (past, past))
        os.utime(old, (past, past))
        (self.deleted / "new-course").mkdir()

    def test_lists_only_entries_older_than_90_days(self) -> None:
        """old-course (120 days) is listed with its size; new-course is not."""
        rows = list_expired(self.deleted, days=90)
        self.assertEqual([r["name"] for r in rows], ["old-course"])
        self.assertEqual(rows[0]["bytes"], 100)

    def test_purge_requires_confirm_and_only_expired(self) -> None:
        """Without confirm nothing is removed; with it only expired entries go."""
        self.assertFalse(purge_expired(self.deleted, ["old-course"], confirm=False)["removed"])
        result = purge_expired(self.deleted, ["old-course", "new-course", "../x"], confirm=True)
        self.assertEqual(result["removed"], ["old-course"])
        self.assertEqual(sorted(result["refused"]), ["../x", "new-course"])
        self.assertTrue((self.deleted / "new-course").exists())


class ExportTest(unittest.TestCase):
    """SPEC-031 R24."""

    def test_zip_holds_one_csv_per_table(self) -> None:
        """Each table becomes a UTF-8 CSV with a header row."""
        tables = {"quiz_attempts": [{"course_code": "C1", "score": 7}], "review_items": []}
        data = build_export_zip(tables)
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            self.assertEqual(sorted(zf.namelist()), ["quiz_attempts.csv", "review_items.csv"])
            rows = list(csv.DictReader(io.StringIO(zf.read("quiz_attempts.csv").decode("utf-8-sig"))))
        self.assertEqual(rows, [{"course_code": "C1", "score": "7"}])


if __name__ == "__main__":
    unittest.main()

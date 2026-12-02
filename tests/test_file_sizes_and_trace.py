"""SPEC-030 S7: every source file stays at or under 450 lines (room before the 500-line warning).
SPEC-031 S7: every acceptance scenario of SPEC-030 and later is covered by a test (scripts/spec_trace.py).
SPEC-032 S18: every Implemented spec before SPEC-030 is referenced by at least one test."""

from __future__ import annotations

import logging
import subprocess
import sys
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "notebooklm_batch_studio"
LIMIT = 450


class FileSizeTest(unittest.TestCase):
    """SPEC-030 S7."""

    def test_source_files_leave_room(self) -> None:
        """No .py or .js file outside vendor/ is longer than 450 lines."""
        too_long = [
            f"{p.relative_to(ROOT)}: {n}"
            for p in [*SRC.rglob("*.py"), *SRC.rglob("*.js")]
            if "vendor" not in p.parts and (n := len(p.read_text(encoding="utf-8").splitlines())) > LIMIT
        ]
        self.assertEqual(too_long, [], "split these by responsibility (PROJECT_RULES)")


class SpecTraceTest(unittest.TestCase):
    """SPEC-031 S7."""

    def test_enforced_specs_have_tests_for_every_scenario(self) -> None:
        """scripts/spec_trace.py exits 0."""
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "spec_trace.py")],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_old_implemented_specs_are_referenced(self) -> None:
        """SPEC-032 S18: no Implemented spec before SPEC-030 lacks a referencing test."""
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import spec_trace
        finally:
            sys.path.pop(0)
        self.assertEqual(spec_trace.spec_level_gaps(ROOT / "docs" / "specs", ROOT / "tests"), [])
        statuses = spec_trace.spec_status(ROOT / "docs" / "specs")
        self.assertEqual(statuses[24], "Draft")
        self.assertEqual(statuses[25], "Implemented")


if __name__ == "__main__":
    unittest.main()

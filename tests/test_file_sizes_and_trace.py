"""SPEC-030 S7: every source file stays at or under 450 lines (room before the 500-line warning).
SPEC-031 S7: every acceptance scenario of SPEC-030 and later is covered by a test (scripts/spec_trace.py).
SPEC-032 S18: every Implemented spec before SPEC-030 is referenced by at least one test."""

from __future__ import annotations

import logging
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "notebooklm_batch_studio"
LIMIT = 450


class FileSizeTest(unittest.TestCase):
    """SPEC-030 S7."""

    def test_source_files_leave_room(self) -> None:
        """@spec SPEC-030 S7: no .py or .js file outside vendor/ is longer than 450 lines."""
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


def _load_spec_trace():  # type: ignore[no-untyped-def]
    """Import scripts/spec_trace.py as a module.

    Returns:
        The spec_trace module.
    """
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import spec_trace
    finally:
        sys.path.pop(0)
    return spec_trace


class SupersededScenarioTest(unittest.TestCase):
    """Retired scenarios are read from a marker, not hidden from the regex."""

    SPEC = (
        "# SPEC-099\n\n## 5. 驗收標準\n\n"
        "- [x] **S1** Given a, Then b.\n"
        "- [x] **S2** [Superseded by ADR-027] Given c, Then d.\n"
        "- [x] ~~S3~~（由 ADR-026 取代）\n"
        "- [x] **S4** Given e, Then f.\n"
    )

    def _spec_dir(self, tmp: str) -> Path:
        """Write one sample spec into a temporary folder.

        Args:
            tmp: Temporary folder.

        Returns:
            The folder holding the spec.
        """
        folder = Path(tmp)
        (folder / "099-sample.md").write_text(self.SPEC, encoding="utf-8")
        return folder

    def test_superseded_scenarios_are_not_required(self) -> None:
        """A `[Superseded by ADR-NNN]` or struck-through id is left out of the required list."""
        trace = _load_spec_trace()
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(trace.spec_scenarios(self._spec_dir(tmp)), {99: ["S1", "S4"]})

    def test_superseded_scenarios_name_the_replacing_adr(self) -> None:
        """Each retired id is reported with the ADR that replaced it."""
        trace = _load_spec_trace()
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                trace.spec_retired(self._spec_dir(tmp)), {99: {"S2": "ADR-027", "S3": "ADR-026"}}
            )


class StructuredSpecTagTest(unittest.TestCase):
    """@spec SPEC-037 S3: structured `@spec SPEC-NNN S#` tags prevent false-positive scenario hits."""

    def test_structured_spec_tag_matches_only_tagged_scenarios(self) -> None:
        """A file with `@spec SPEC-099 S1, S3` covers S1 and S3, not an incidental S2 token."""
        trace = _load_spec_trace()
        with tempfile.TemporaryDirectory() as tmp:
            tests_dir = Path(tmp)
            (tests_dir / "test_sample.py").write_text(
                '"""@spec SPEC-099 S1, S3"""\n# S2 is mentioned in another context\n',
                encoding="utf-8",
            )
            hits = trace.covered(tests_dir, 99, ["S1", "S2", "S3"])
        self.assertTrue(hits["S1"])
        self.assertTrue(hits["S3"])
        self.assertEqual(hits["S2"], [])


if __name__ == "__main__":
    unittest.main()

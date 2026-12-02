"""SPEC-033 S5: per-module coverage floors are configured for the literature modules and enforced."""

from __future__ import annotations

import importlib.util
import logging
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("coverage_floors", ROOT / "scripts" / "coverage_floors.py")
assert _spec and _spec.loader
floors_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(floors_mod)


class CoverageFloorsTest(unittest.TestCase):
    """SPEC-033 S5."""

    def test_literature_modules_have_floors_of_at_least_60(self) -> None:
        """The four weakly tested modules each have a floor of 60% or more."""
        wanted = floors_mod.floors()
        names = ("notebook_service.py", "literature/manager.py", "http/literature.py", "model_controls.py")
        for name in names:
            match = [v for k, v in wanted.items() if k.endswith(name)]
            self.assertTrue(match and match[0] >= 60, name)

    def test_below_reports_missing_and_low_modules(self) -> None:
        """A module under its floor, or with no data at all, is reported."""
        problems = floors_mod.below({"a.py": 90.0, "b.py": 40.0}, {"a.py": 80, "b.py": 60, "c.py": 50})
        self.assertEqual(problems, ["b.py: 40% < 60%", "c.py: 0% < 50%"])

    def test_ci_runs_the_floor_check(self) -> None:
        """CI runs scripts/coverage_floors.py after the tests."""
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("scripts/coverage_floors.py", ci)


if __name__ == "__main__":
    unittest.main()

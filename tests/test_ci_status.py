"""SPEC-031 R3: the CI status script picks each workflow's newest run and flags failures.
SPEC-033 S1/S2: only runs of the current branch count; Dependabot skips majors; push CI only on main."""

from __future__ import annotations

import importlib.util
import logging
import re
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
DEPENDABOT = ROOT / ".github" / "dependabot.yml"
_spec = importlib.util.spec_from_file_location("ci_status", ROOT / "scripts" / "ci_status.py")
assert _spec and _spec.loader
ci_status = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ci_status)

RUNS = [
    {"workflowName": "CI", "status": "completed", "conclusion": "failure", "headSha": "bbb"},
    {"workflowName": "pages", "status": "completed", "conclusion": "success", "headSha": "bbb"},
    {"workflowName": "CI", "status": "completed", "conclusion": "success", "headSha": "aaa"},
]


class CiStatusTest(unittest.TestCase):
    """SPEC-031 S1 (visibility part)."""

    def test_newest_run_per_workflow(self) -> None:
        """The older green CI run does not hide the newer red one."""
        latest = ci_status.latest_per_workflow(RUNS)
        self.assertEqual([r["headSha"] for r in latest], ["bbb", "bbb"])
        self.assertTrue(ci_status.any_failed(latest))

    def test_description_marks_failure(self) -> None:
        """Failures are marked with a cross."""
        self.assertTrue(ci_status.describe(RUNS[0]).startswith("❌ CI"))

    def test_ci_installs_chromium_and_buffers_output(self) -> None:
        """CI installs the browser for the Playwright tests and runs unittest with -b; Pages skips Jekyll."""
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("playwright install --with-deps chromium", ci)
        self.assertIn("discover -s tests/e2e -t . -b", ci)
        self.assertTrue((ROOT / "docs" / ".nojekyll").exists())


class BranchScopeTest(unittest.TestCase):
    """SPEC-033 S1 / S2."""

    def test_other_branch_runs_are_ignored(self) -> None:
        """A newer run on a Dependabot branch does not stand in for main."""
        runs = [
            {"workflowName": "CI", "status": "in_progress", "headSha": "ddd", "headBranch": "dependabot/x"},
            {
                "workflowName": "CI",
                "status": "completed",
                "conclusion": "success",
                "headSha": "bbb",
                "headBranch": "main",
            },
        ]
        latest = ci_status.latest_per_workflow(ci_status.on_branch(runs, "main"))
        self.assertEqual([r["headSha"] for r in latest], ["bbb"])

    def test_waits_until_head_runs_exist_and_finish(self) -> None:
        """Waiting continues while HEAD has no run yet or one is still running."""
        done = {"workflowName": "CI", "status": "completed", "conclusion": "success", "headSha": "h"}
        self.assertTrue(ci_status.still_waiting([], "h"))
        self.assertTrue(ci_status.still_waiting([{**done, "status": "in_progress"}], "h"))
        self.assertFalse(ci_status.still_waiting([done], "h"))

    @unittest.skipUnless(DEPENDABOT.is_file(), "no dependabot.yml in the public copy")
    def test_dependabot_skips_majors_and_pinned_httpx(self) -> None:
        """Major updates and httpx >= 0.29 (capped by notebooklm-py) are ignored."""
        cfg = DEPENDABOT.read_text(encoding="utf-8")
        self.assertIn("version-update:semver-major", cfg)
        self.assertIn('dependency-name: "httpx"', cfg)

    def test_push_ci_only_on_main(self) -> None:
        """Branch pushes are covered by their pull request, so a commit is tested once."""
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("push:\n    branches: [main]", ci)


class SupplyChainTest(unittest.TestCase):
    """SPEC-034 S3."""

    def test_read_only_token_and_sha_pinned_actions(self) -> None:
        """The workflow token is read-only and every action is pinned to a 40-character commit SHA."""
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("permissions:\n  contents: read", ci)
        uses = re.findall(r"uses:\s*(\S+)", ci)
        self.assertTrue(uses)
        self.assertEqual([u for u in uses if not re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u)], [])


if __name__ == "__main__":
    unittest.main()

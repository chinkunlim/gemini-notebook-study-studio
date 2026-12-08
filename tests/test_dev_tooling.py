"""Developer tooling: the quick test run and the Pages deploy retry (2026-12 audit follow-up)."""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


class FastSuiteTest(unittest.TestCase):
    """scripts/test_fast.py leaves out tests/e2e and keeps everything else."""

    def test_fast_suite_skips_only_e2e(self) -> None:
        """No test id under tests.e2e; this very test is still included."""
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import test_fast
        finally:
            sys.path.pop(0)
        ids = [case.id() for case in test_fast._flatten(test_fast.fast_suite())]
        self.assertFalse([i for i in ids if i.startswith("tests.e2e.")])
        self.assertIn("tests.test_dev_tooling.FastSuiteTest.test_fast_suite_skips_only_e2e", ids)


class PagesRetryTest(unittest.TestCase):
    """A one-off `deploy-pages` failure is retried once instead of failing the run."""

    def test_deploy_step_is_retried_once(self) -> None:
        """The first deploy may fail; a second deploy runs only when it did."""
        text = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        self.assertEqual(text.count("uses: actions/deploy-pages@"), 2)
        self.assertIn("continue-on-error: true", text)
        self.assertIn("if: steps.deployment.outcome == 'failure'", text)


class CiParallelE2eAndAuditTest(unittest.TestCase):
    """@spec SPEC-037 S4: CI runs E2E in a parallel job and audits pnpm dependencies."""

    def test_ci_has_parallel_e2e_job_and_pnpm_audit(self) -> None:
        """ci.yml defines both `check:` and `e2e:` jobs and runs `pnpm audit`."""
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("\n  check:\n", text)
        self.assertIn("\n  e2e:\n", text)
        self.assertIn("tests/e2e", text)
        self.assertIn("pnpm audit", text)


if __name__ == "__main__":
    unittest.main()

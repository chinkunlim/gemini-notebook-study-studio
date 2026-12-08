"""SPEC-034 R1/R2 (S1, S2): tests never reach the network, the real sign-in folder or the real DATA_DIR.

Found in the fifth review: 55 of 79 test files built configs whose sign-in folder defaulted to the
user's real `~/.config/gemini-notebook-study-studio`, and the add-course preview test tried Google 12 times.
"""

from __future__ import annotations

import logging
import os
import re
import socket
import unittest
from pathlib import Path

from notebooklm_batch_studio.config.settings import AppConfig

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
REAL_HOME = Path("~/.config/gemini-notebook-study-studio").expanduser()


class TestIsolationTest(unittest.TestCase):
    """SPEC-034 S1 / S2."""

    def test_outbound_connections_are_blocked(self) -> None:
        """S1: connecting to a public address fails with an explanation; 127.0.0.1 stays allowed."""
        with socket.socket() as s, self.assertRaises(OSError) as ctx:
            s.connect(("93.184.216.34", 443))
        self.assertIn("tests must not reach the network", str(ctx.exception))

    def test_default_paths_are_temporary(self) -> None:
        """S2: a bare AppConfig points at the test folders, never at the user's real ones."""
        cfg = AppConfig()
        self.assertNotEqual(cfg.notebooklm_home.resolve(), REAL_HOME.resolve())
        self.assertEqual(str(cfg.notebooklm_home), os.environ["NOTEBOOKLM_HOME"])
        self.assertEqual(str(cfg.data_dir), os.environ["DATA_DIR"])
        self.assertIn("nbs-tests-", str(cfg.data_dir))

    def test_no_test_hard_codes_the_real_sign_in_folder(self) -> None:
        """S2: no test file names the real sign-in folder (except this check)."""
        pattern = re.compile(r"\.config/gemini-notebook-study-studio")
        offenders = [
            str(p.relative_to(ROOT))
            for p in (ROOT / "tests").rglob("*.py")
            if p.name != Path(__file__).name and pattern.search(p.read_text(encoding="utf-8"))
        ]
        self.assertEqual(offenders, [])

    def test_test_command_imports_the_tests_package(self) -> None:
        """The configured test command loads tests as the `tests` package, so the guard always runs."""
        toml = (ROOT / ".agents" / "project.toml").read_text(encoding="utf-8")
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("discover -s tests -t .", toml)
        self.assertIn("scripts/test_fast.py", ci)
        self.assertIn("discover -s tests/e2e -t .", ci)


if __name__ == "__main__":
    unittest.main()

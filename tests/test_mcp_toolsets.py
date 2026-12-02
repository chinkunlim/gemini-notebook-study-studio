"""SPEC-032 R20 / S13: `mcp --toolset study` registers only the study tools."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server
from notebooklm_batch_studio.entrypoints.mcp_toolsets import STUDY_TOOLS, apply_toolset

logger = logging.getLogger(__name__)


class ToolsetTest(unittest.TestCase):
    """SPEC-032 S13."""

    def setUp(self) -> None:
        """Build the full server on a temp folder."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.cfg = AppConfig(data_dir=d, database_url=f"sqlite:///{d / 'a.db'}", log_to_file=False)

    def test_study_set_keeps_only_listed_tools(self) -> None:
        """Every study tool exists in the full server, and nothing else is left."""
        server = build_mcp_server(config=self.cfg)
        full = {t.name for t in server._tool_manager.list_tools()}
        self.assertTrue(STUDY_TOOLS <= full, STUDY_TOOLS - full)
        kept = apply_toolset(server, "study")
        self.assertEqual(set(kept), set(STUDY_TOOLS))
        self.assertLess(len(kept), 30)

    def test_full_and_unknown(self) -> None:
        """full keeps everything; an unknown name is refused."""
        server = build_mcp_server(config=self.cfg)
        self.assertGreater(len(apply_toolset(server, "full")), 100)
        with self.assertRaises(ValueError):
            apply_toolset(server, "nope")


if __name__ == "__main__":
    unittest.main()

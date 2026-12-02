"""SPEC-032 R11: every learning-data MCP tool is exercised with real data (export file, retention,
purge with confirm, database check, usage)."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.learning_data_repository import LearningDataRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine, make_session_factory
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.mcp_insights import register_insights_tools

logger = logging.getLogger(__name__)


class _FakeMCP:
    """Collects tools registered with @mcp.tool(name=...)."""

    def __init__(self) -> None:
        """Start empty."""
        self.tools: dict[str, object] = {}

    def tool(self, name: str):  # type: ignore[no-untyped-def]
        """Decorator storing the function.

        Args:
            name: Tool name.

        Returns:
            Decorator.
        """

        def deco(fn):  # type: ignore[no-untyped-def]
            """Store and return the tool.

            Args:
                fn: Tool function.

            Returns:
                The same function.
            """
            self.tools[name] = fn
            return fn

        return deco


class McpInsightsTest(unittest.TestCase):
    """All six tools."""

    def setUp(self) -> None:
        """Temp data folder, database, an old entry in deleted/ and one usage report."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data = Path(self.tmp.name) / "data"
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
        )
        self.cfg.ensure_data_dirs()
        engine = create_db_engine(self.cfg.database_url)
        Base.metadata.create_all(engine)
        factory = make_session_factory(engine)
        with factory() as db:
            LearningDataRepository(db).record_usage({"go": 3})
        old = self.cfg.deleted_dir / "old-course"
        old.mkdir(parents=True)
        (old / "a.pdf").write_bytes(b"x" * 10)
        past = time.time() - 200 * 86400
        for p in (old / "a.pdf", old):
            os.utime(p, (past, past))
        mcp = _FakeMCP()
        register_insights_tools(mcp, self.cfg, factory)  # type: ignore[arg-type]
        self.t = mcp.tools

    def call(self, name: str, **kwargs: object) -> dict[str, object]:
        """Call a tool and parse its JSON.

        Args:
            name: Tool name.
            **kwargs: Arguments.

        Returns:
            Parsed result.
        """
        return dict(json.loads(self.t[name](**kwargs)))  # type: ignore[operator]

    def test_insights_and_usage(self) -> None:
        """get_insights returns the three measures; get_feature_usage lists the recorded action."""
        self.assertIn("weekly_reviewed_lectures", self.call("get_insights"))
        usage = self.call("get_feature_usage")
        self.assertEqual([f["name"] for f in usage["features"]], ["go"])  # type: ignore[index]

    def test_export_writes_a_zip_into_scratch_outputs(self) -> None:
        """export_learning_data writes a readable zip under scratch/outputs/."""
        path = Path(str(self.call("export_learning_data")["path"]))
        self.assertTrue(path.is_relative_to(self.cfg.scratch_kind_dir("outputs")))
        with zipfile.ZipFile(path) as zf:
            self.assertIn("quiz_attempts.csv", zf.namelist())

    def test_retention_list_and_confirmed_purge(self) -> None:
        """The old entry is listed; purge needs confirm and then removes it."""
        listed = self.call("list_expired_deleted")
        self.assertEqual([r["name"] for r in listed["expired"]], ["old-course"])  # type: ignore[index]
        self.assertFalse(self.call("purge_expired_deleted", names=["old-course"])["confirmed"])
        done = self.call("purge_expired_deleted", names=["old-course"], confirm=True)
        self.assertEqual(done["removed"], ["old-course"])
        self.assertFalse((self.cfg.deleted_dir / "old-course").exists())

    def test_check_database(self) -> None:
        """check_database passes and writes a backup."""
        result = self.call("check_database")
        self.assertTrue(result["ok"])
        self.assertTrue(Path(str(result["backup"])).is_file())


if __name__ == "__main__":
    unittest.main()

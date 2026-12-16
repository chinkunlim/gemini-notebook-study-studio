"""SPEC-044: focus rounds finished on the ESP32 Companion are stored and summarised (service, HTTP, MCP)."""

from __future__ import annotations

import json
import logging
import tempfile
import unittest
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.focus_repository import FocusRepository
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import InvalidInputError
from notebooklm_batch_studio.entrypoints.api import create_app
from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server
from notebooklm_batch_studio.services import focus_log

logger = logging.getLogger(__name__)

TAIPEI = timezone(timedelta(hours=8))


class FocusLogServiceTest(unittest.TestCase):
    """@spec SPEC-044 S1, S2, S3, S4"""

    def setUp(self) -> None:
        """Repository on a temp database."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        engine = create_db_engine(f"sqlite:///{Path(self.tmp.name) / 'app.db'}")
        Base.metadata.create_all(engine)
        from sqlalchemy.orm import sessionmaker

        self.db = sessionmaker(bind=engine)()
        self.addCleanup(self.db.close)
        self.repo = FocusRepository(self.db)

    def test_s1_record_one_round(self) -> None:
        """S1: a new key is stored with its minutes and source."""
        out = focus_log.record_session(self.repo, {"key": "k1", "source": "esp32", "minutes": 25})
        self.assertEqual(out, {"recorded": True})
        rows = self.repo.sessions_since(datetime(2000, 1, 1, tzinfo=UTC))
        self.assertEqual([(r.minutes, r.source) for r in rows], [(25, "esp32")])

    def test_s2_same_key_counts_once(self) -> None:
        """S2: a retried key is not stored twice."""
        focus_log.record_session(self.repo, {"key": "k1", "source": "esp32", "minutes": 25})
        out = focus_log.record_session(self.repo, {"key": "k1", "source": "esp32", "minutes": 25})
        self.assertEqual(out, {"recorded": False})
        self.assertEqual(len(self.repo.sessions_since(datetime(2000, 1, 1, tzinfo=UTC))), 1)

    def test_s3_invalid_input_is_rejected(self) -> None:
        """S3: minutes out of range, an unknown source or a bad key raise and store nothing."""
        bad = [
            {"key": "k1", "source": "esp32", "minutes": 0},
            {"key": "k1", "source": "esp32", "minutes": 181},
            {"key": "k1", "source": "web", "minutes": 25},
            {"key": "k 1", "source": "esp32", "minutes": 25},
            {"key": "", "source": "esp32", "minutes": 25},
        ]
        for body in bad:
            with self.subTest(body=body), self.assertRaises(InvalidInputError):
                focus_log.record_session(self.repo, body)
        self.assertEqual(self.repo.sessions_since(datetime(2000, 1, 1, tzinfo=UTC)), [])

    def test_s4_summary_today_and_last_seven_days(self) -> None:
        """S4: today, the 7-day total and one entry per day (oldest first, empty days 0)."""
        now = datetime(2026, 12, 16, 20, 0, tzinfo=TAIPEI)
        for key, minutes, ago in (("a", 25, 0), ("b", 50, 0), ("c", 30, 3), ("d", 40, 8)):
            ended = (now - timedelta(days=ago, hours=1)).astimezone(UTC)
            focus_log.record_session(
                self.repo, {"key": key, "source": "esp32", "minutes": minutes}, ended_at=ended
            )
        out = focus_log.summary_payload(self.repo, now=now)
        self.assertEqual(out["today"], {"minutes": 75, "rounds": 2})
        self.assertEqual(out["week"], {"minutes": 105, "rounds": 3})
        self.assertEqual(len(out["days"]), 7)
        self.assertEqual(out["days"][-1], {"date": "2026-12-16", "minutes": 75})
        self.assertEqual(out["days"][-4], {"date": "2026-12-13", "minutes": 30})
        self.assertEqual(out["days"][0], {"date": "2026-12-10", "minutes": 0})


class FocusLogEntrypointsTest(unittest.TestCase):
    """@spec SPEC-044 S5, S6"""

    def setUp(self) -> None:
        """App and MCP server on a temp database."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        data = Path(self.tmp.name) / "data"
        self.cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
        )
        self.cfg.ensure_data_dirs()
        self.cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(self.cfg.database_url))
        self.http = TestClient(create_app(config=self.cfg))
        self.tools = build_mcp_server(config=self.cfg)._tool_manager._tools  # type: ignore[attr-defined]

    def test_s5_http_record_then_summary(self) -> None:
        """S5: a posted round shows up in today's summary; bad input is a 400."""
        res = self.http.post("/api/focus-sessions", json={"key": "h1", "source": "esp32", "minutes": 25})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"recorded": True})
        self.assertEqual(
            self.http.get("/api/focus-sessions/summary").json()["today"], {"minutes": 25, "rounds": 1}
        )
        bad = self.http.post("/api/focus-sessions", json={"key": "h2", "source": "esp32", "minutes": 0})
        self.assertEqual(bad.status_code, 400)

    def test_s6_mcp_needs_confirm_and_matches_http(self) -> None:
        """S6: recording needs confirm=True; the MCP summary equals the HTTP one."""
        tool = self.tools["record_focus_session"].fn
        out = json.loads(tool(minutes=30, key="m1"))
        self.assertFalse(out["confirmed"])
        self.assertEqual(self.http.get("/api/focus-sessions/summary").json()["today"]["rounds"], 0)
        out = json.loads(tool(minutes=30, key="m1", confirm=True))
        self.assertEqual(out, {"recorded": True})
        mcp_summary = json.loads(self.tools["get_focus_summary"].fn())
        self.assertEqual(mcp_summary, self.http.get("/api/focus-sessions/summary").json())
        self.assertEqual(mcp_summary["today"], {"minutes": 30, "rounds": 1})


if __name__ == "__main__":
    unittest.main()

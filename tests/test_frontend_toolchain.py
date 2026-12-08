"""SPEC-031 R16 / R17 / R19 / R26: dashboard type check, JS unit tests, offline worker and media
controls are wired in; the Node-based checks run when Node / pnpm are installed (CI installs them)."""

from __future__ import annotations

import glob
import logging
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"


# @spec SPEC-037 S6
class FrontendToolchainTest(unittest.TestCase):
    """Node-based checks."""

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_js_unit_tests_pass(self) -> None:
        """SPEC-031 R17: node --test tests/js/*.test.mjs."""
        files = sorted(glob.glob(str(ROOT / "tests" / "js" / "*.test.mjs")))
        self.assertTrue(files)
        done = subprocess.run(
            ["node", "--test", *files], capture_output=True, text=True, timeout=120, cwd=ROOT
        )
        self.assertEqual(done.returncode, 0, done.stdout[-2000:] + done.stderr[-1000:])

    @unittest.skipUnless((ROOT / "node_modules" / ".bin" / "tsc").exists(), "run `pnpm install` for tsc")
    def test_type_check_passes(self) -> None:
        """SPEC-031 R16: every // @ts-check script listed in jsconfig.json type-checks."""
        done = subprocess.run(
            [str(ROOT / "node_modules" / ".bin" / "tsc"), "-p", "jsconfig.json"],
            capture_output=True,
            text=True,
            timeout=180,
            cwd=ROOT,
        )
        self.assertEqual(done.returncode, 0, done.stdout[-3000:])

    def test_checked_scripts_start_with_ts_check(self) -> None:
        """Every script in jsconfig.json opts in with // @ts-check."""
        import json

        files = json.loads((ROOT / "jsconfig.json").read_text(encoding="utf-8"))["files"]
        for rel in files:
            if rel.endswith(".js"):
                self.assertTrue((ROOT / rel).read_text(encoding="utf-8").startswith("// @ts-check"), rel)


class OfflineAndMediaTest(unittest.TestCase):
    """SPEC-031 R19 / R26."""

    def test_service_worker_served_from_root(self) -> None:
        """/sw.js is JavaScript, not cached by the HTTP cache, and registered by the page."""
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            cfg = AppConfig(
                app_env="test",
                log_to_file=False,
                data_dir=data,
                database_url=f"sqlite:///{data / 'db' / 'app.db'}",
                http_allowed_hosts=("127.0.0.1", "localhost", "testserver"),
            )
            res = TestClient(create_app(config=cfg)).get("/sw.js")
        self.assertEqual(res.status_code, 200)
        self.assertIn("javascript", res.headers["content-type"])
        self.assertEqual(res.headers["cache-control"], "no-cache")
        self.assertIn("register('/sw.js')", (STATIC / "studio-offline.js").read_text(encoding="utf-8"))

    def test_player_publishes_media_session(self) -> None:
        """The player updates the lock screen controls on every track change."""
        self.assertIn("updateMediaSession(info)", (STATIC / "studio-player.js").read_text(encoding="utf-8"))
        self.assertIn("setActionHandler", (STATIC / "studio-media-session.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

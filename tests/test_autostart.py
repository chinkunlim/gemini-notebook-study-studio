"""SPEC-036 S12: the optional LaunchAgent starts the web server on 127.0.0.1 from this project."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import logging
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("autostart", ROOT / "scripts" / "autostart.py")
assert _spec and _spec.loader
autostart = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(autostart)


class AutostartTest(unittest.TestCase):
    """SPEC-036 S12."""

    def test_plist_runs_the_project_web_server_on_localhost(self) -> None:
        """The agent runs the project web server through uv, with HTTP_HOST=127.0.0.1."""
        data = autostart.build_plist(Path("/p/app"), uv="/opt/uv", log_dir=Path("/p/logs"))
        self.assertEqual(
            data["ProgramArguments"],
            ["/opt/uv", "run", "--project", "/p/app", "notebooklm-batch-studio", "web"],
        )
        self.assertEqual(data["EnvironmentVariables"]["HTTP_HOST"], "127.0.0.1")
        self.assertTrue(data["RunAtLoad"])
        self.assertEqual(data["KeepAlive"], {"SuccessfulExit": False})
        self.assertEqual(data["Label"], "local.app.web")

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("plutil"), "macOS plutil needed")
    def test_plist_is_valid_for_launchd(self) -> None:
        """plutil accepts the generated file."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.plist"
            path.write_bytes(plistlib.dumps(autostart.build_plist(Path(tmp), uv="/opt/uv")))
            done = subprocess.run(["plutil", "-lint", str(path)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_install_prints_configured_http_port(self) -> None:
        """install() prints the configured HTTP port rather than a hardcoded 8768."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            agent_path = tmp_path / "LaunchAgents" / "local.app.web.plist"
            plist_data = autostart.build_plist(tmp_path, uv="/opt/uv", log_dir=tmp_path / "logs")
            buf = io.StringIO()
            ok = subprocess.CompletedProcess(["launchctl"], 0, "", "")
            fake_cfg = SimpleNamespace(http_port=8778)
            with (
                mock.patch.object(autostart, "AGENT", agent_path),
                mock.patch.object(autostart, "build_plist", return_value=plist_data),
                mock.patch.object(autostart, "_launchctl", return_value=ok),
                mock.patch("notebooklm_batch_studio.config.settings.load_config", return_value=fake_cfg),
                contextlib.redirect_stdout(buf),
            ):
                rc = autostart.install()
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("http://127.0.0.1:8778/", out)
        self.assertNotIn("8768", out)


if __name__ == "__main__":
    unittest.main()

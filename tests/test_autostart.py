"""SPEC-036 S12: the optional LaunchAgent starts the web server on 127.0.0.1 from this project."""

from __future__ import annotations

import importlib.util
import logging
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()

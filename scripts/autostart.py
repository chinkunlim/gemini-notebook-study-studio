#!/usr/bin/env python3
"""Start the web server when you log in to macOS (optional; SPEC-036 R12).

Background work — watching study/, the weekly database check and backup, the note schedule, resuming
after the quota resets — only runs while the web server runs. This installs a per-user LaunchAgent that
starts `notebooklm-batch-studio web` at login (bound to 127.0.0.1) and restarts it if it crashes.
Nothing is installed until you run `install`; `uninstall` removes it completely.

Usage:
    python3 scripts/autostart.py status
    python3 scripts/autostart.py print       # show the LaunchAgent without installing
    python3 scripts/autostart.py install
    python3 scripts/autostart.py uninstall
"""

from __future__ import annotations

import logging
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
LABEL = f"local.{ROOT.name}.web"
AGENT = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def build_plist(project: Path = ROOT, uv: str | None = None, log_dir: Path | None = None) -> dict[str, Any]:
    """The LaunchAgent definition.

    Args:
        project: Project folder.
        uv: Absolute path of `uv` (found on PATH when None).
        log_dir: Where launchd writes stdout/stderr (default: the project's `.launchd-logs`).

    Returns:
        Plist dictionary.

    Raises:
        SystemExit: When `uv` cannot be found.
    """
    uv_path = uv or shutil.which("uv")
    if not uv_path:
        raise SystemExit("找不到 uv，請先安裝 uv")
    logs = log_dir or project / ".launchd-logs"
    return {
        "Label": f"local.{project.name}.web",
        "ProgramArguments": [uv_path, "run", "--project", str(project), "notebooklm-batch-studio", "web"],
        "WorkingDirectory": str(project),
        "EnvironmentVariables": {"HTTP_HOST": "127.0.0.1", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
        "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False},
        "ThrottleInterval": 30,
        "StandardOutPath": str(logs / "web.out.log"),
        "StandardErrorPath": str(logs / "web.err.log"),
    }


def _launchctl(*args: str) -> subprocess.CompletedProcess[str]:
    """Run launchctl for the current user session.

    Args:
        *args: launchctl arguments.

    Returns:
        Finished process.
    """
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def install() -> int:
    """Write and load the LaunchAgent.

    Returns:
        Exit code.
    """
    data = build_plist()
    Path(data["StandardOutPath"]).parent.mkdir(parents=True, exist_ok=True)
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    AGENT.write_bytes(plistlib.dumps(data))
    domain = f"gui/{os.getuid()}"
    _launchctl("bootout", domain, str(AGENT))
    done = _launchctl("bootstrap", domain, str(AGENT))
    if done.returncode != 0:
        print(f"❌ 載入失敗：{done.stderr.strip()}")
        return 1
    from notebooklm_batch_studio.config.settings import load_config

    port = load_config().http_port
    print(f"✅ 已設定登入時自動啟動：{AGENT}")
    print(f"   網頁：http://127.0.0.1:{port}/（關閉自動啟動：python3 scripts/autostart.py uninstall）")
    return 0


def uninstall() -> int:
    """Unload and delete the LaunchAgent.

    Returns:
        Exit code.
    """
    _launchctl("bootout", f"gui/{os.getuid()}", str(AGENT))
    if AGENT.exists():
        AGENT.unlink()
        print("✅ 已移除自動啟動")
    else:
        print("ℹ️ 沒有設定自動啟動")
    return 0


def status() -> int:
    """Report whether the LaunchAgent is installed and running.

    Returns:
        Exit code.
    """
    if not AGENT.exists():
        print("自動啟動：未設定（python3 scripts/autostart.py install）")
        return 0
    running = _launchctl("print", f"gui/{os.getuid()}/{LABEL}").returncode == 0
    print(f"自動啟動：已設定（{AGENT}）；{'執行中' if running else '未執行'}")
    return 0


def main() -> int:
    """Run a sub-command.

    Returns:
        Exit code.
    """
    if sys.platform != "darwin":
        print("自動啟動只支援 macOS")
        return 1
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "print":
        print(plistlib.dumps(build_plist()).decode())
        return 0
    actions = {"install": install, "uninstall": uninstall, "status": status}
    if cmd not in actions:
        print(__doc__)
        return 2
    return actions[cmd]()


if __name__ == "__main__":
    sys.exit(main())

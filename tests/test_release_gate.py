"""SPEC-033 S3: deferred tasks never block a release; waiting_user tasks block minor/major only.
SPEC-035 (release fix): the lock file records the same project version as pyproject.toml, so CI's
`uv sync --locked` passes on release commits (v0.1.1 failed CI because the release step skipped uv.lock)."""

from __future__ import annotations

import importlib.util
import json
import logging
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


def framework_dir() -> Path:
    """The framework's `.agents` folder: the project's own copy, or the shared one (external mode, SPEC-009).

    Returns:
        The folder holding `bin/` and `lib/`.
    """
    own = ROOT / ".agents"
    if (own / "bin").is_dir():
        return own
    found = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "agentctl.py"), "framework", "path"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return Path(found.stdout.strip())


FW = framework_dir()
sys.path.insert(0, str(FW / "bin"))
sys.path.insert(0, str(FW / "lib"))
_spec = importlib.util.spec_from_file_location("finish_gate", FW / "bin" / "finish.py")
assert _spec and _spec.loader
finish = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(finish)


def _cards(folder: Path, statuses: dict[str, str]) -> None:
    """Write task cards.

    Args:
        folder: Task folder.
        statuses: Task id -> status.
    """
    for tid, status in statuses.items():
        (folder / f"{tid}-x.json").write_text(json.dumps({"id": tid, "status": status}), encoding="utf-8")


class ReleaseGateTest(unittest.TestCase):
    """SPEC-033 S3."""

    def test_patch_release_passes_with_parked_tasks(self) -> None:
        """Only deferred and waiting_user cards left: a patch release is not blocked, a minor one is."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            _cards(folder, {"TASK-001": "done", "TASK-002": "deferred", "TASK-003": "waiting_user"})
            self.assertEqual(finish.open_tasks("patch", folder), [])
            self.assertEqual(finish.open_tasks("minor", folder), ["TASK-003 (waiting_user)"])
            self.assertEqual(finish.open_tasks(None, folder), ["TASK-003 (waiting_user)"])
            self.assertEqual(len(finish.parked_tasks(folder)), 2)

    def test_open_work_always_blocks(self) -> None:
        """An open or in-progress card blocks even a patch release."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            _cards(folder, {"TASK-001": "open", "TASK-002": "in_progress"})
            self.assertEqual(len(finish.open_tasks("patch", folder)), 2)


class LockVersionTest(unittest.TestCase):
    """The release keeps uv.lock in step with the project version."""

    def test_lock_records_the_project_version(self) -> None:
        """pyproject.toml and uv.lock agree on the project version."""
        import tomllib

        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
        locked = next(p["version"] for p in lock["package"] if p["name"] == project["name"])
        self.assertEqual(locked, project["version"])

    def test_release_step_updates_the_lock(self) -> None:
        """finish.release() runs `uv lock` and commits uv.lock with the version files."""
        source = (FW / "bin" / "finish.py").read_text(encoding="utf-8")
        release = source[source.index("def release(") : source.index("def main(")]
        self.assertIn('sh(["uv", "lock", "--quiet"])', release)
        self.assertIn('written.append("uv.lock")', release)


if __name__ == "__main__":
    unittest.main()

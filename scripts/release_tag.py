#!/usr/bin/env python3
"""Release tags for updates and release notes (SPEC-034 R4).

`latest` prints the newest `vX.Y.Z` tag (semantic order, pre-releases ignored), which `scripts/update.sh`
fast-forwards to by default. `notes vX.Y.Z` prints that version's section of CHANGELOG.md for the GitHub
Release page.

Usage:
    python3 scripts/release_tag.py latest
    python3 scripts/release_tag.py notes v0.1.1
"""

from __future__ import annotations

import logging
import re
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def latest_tag(tags: list[str]) -> str | None:
    """Newest release tag.

    Args:
        tags: Tag names.

    Returns:
        e.g. `v0.10.0`, or None when there is none.
    """
    releases = [(tuple(int(x) for x in m.groups()), t) for t in tags if (m := SEMVER.match(t.strip()))]
    return max(releases)[1] if releases else None


def release_notes(changelog: str, tag: str) -> str:
    """The CHANGELOG section of one version.

    Args:
        changelog: CHANGELOG.md text.
        tag: e.g. `v0.1.1`.

    Returns:
        Section text without its heading (empty when the version is missing).
    """
    version = re.escape(tag.removeprefix("v"))
    m = re.search(rf"^## \[{version}\][^\n]*\n(.*?)(?=^## \[|\Z)", changelog, re.S | re.M)
    return m.group(1).strip() + "\n" if m else ""


def main() -> int:
    """Run a sub-command.

    Returns:
        Exit code (1 when nothing was found).
    """
    if len(sys.argv) >= 2 and sys.argv[1] == "latest":
        tags = subprocess.run(["git", "tag"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        tag = latest_tag(tags)
        print(tag or "")
        return 0 if tag else 1
    if len(sys.argv) == 3 and sys.argv[1] == "notes":
        notes = release_notes((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), sys.argv[2])
        print(notes, end="")
        return 0 if notes else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Fail when a listed module's test coverage falls below its own floor (SPEC-033 R6).

The overall `fail_under` can hide one module with almost no tests. Floors are listed in
`pyproject.toml` under `[tool.coverage_floors]` as `"path" = percent`. Run after `coverage run`.

Usage:
    uv run coverage run -m unittest discover -s tests -t . -b && uv run python scripts/coverage_floors.py
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


def floors() -> dict[str, float]:
    """Floors from pyproject.toml.

    Returns:
        Repo-relative path -> minimum percent.
    """
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return {str(k): float(v) for k, v in data.get("tool", {}).get("coverage_floors", {}).items()}


def below(percent_by_file: dict[str, float], wanted: dict[str, float]) -> list[str]:
    """Modules under their floor (a listed module with no data counts as 0%).

    Args:
        percent_by_file: Repo-relative path -> measured percent.
        wanted: Repo-relative path -> floor.

    Returns:
        Readable lines, empty when all pass.
    """
    out = []
    for path, floor in sorted(wanted.items()):
        got = percent_by_file.get(path, 0.0)
        if got < floor:
            out.append(f"{path}: {got:.0f}% < {floor:.0f}%")
    return out


def measured() -> dict[str, float]:
    """Per-file percent from the current .coverage data.

    Returns:
        Repo-relative path -> percent covered.
    """
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "coverage.json"
        subprocess.run(
            [sys.executable, "-m", "coverage", "json", "-q", "--fail-under=0", "-o", str(out)],
            cwd=ROOT,
            check=True,
        )
        files = json.loads(out.read_text(encoding="utf-8"))["files"]
    result = {}
    for name, info in files.items():
        rel = Path(name).resolve().relative_to(ROOT).as_posix() if Path(name).is_absolute() else name
        result[rel] = float(info["summary"]["percent_covered"])
    return result


def main() -> int:
    """Check every floor.

    Returns:
        0 when all pass, 1 otherwise.
    """
    problems = below(measured(), floors())
    for line in problems:
        print(f"❌ {line}")
    if not problems:
        print(f"✅ {len(floors())} module coverage floors met")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

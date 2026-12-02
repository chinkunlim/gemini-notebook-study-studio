#!/usr/bin/env python3
"""Check that every acceptance scenario of a spec is covered by a test (SPEC-031 R9).

A spec's scenarios are the bold ids in its acceptance list (`**S1**`, `**S2**`, ...). A test covers a
scenario when a test file (Python under tests/, or tests/js/*.mjs) mentions the spec number
(`SPEC-031`) and the scenario id (`S4`) as a word. From SPEC-030 on, every scenario must be covered;
an Implemented spec before SPEC-030 must be referenced by at least one test (spec level, SPEC-032
R28). Draft and Approved specs are reported only.

Usage:
    uv run python scripts/spec_trace.py          # report, exit 1 when an enforced spec has a gap
    uv run python scripts/spec_trace.py --all    # also list covered scenarios
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
ENFORCED_FROM = 30
SCENARIO = re.compile(r"\*\*(S\d+)\*\*")
SPEC_FILE = re.compile(r"^(\d{3})-.+\.md$")
STATUS = re.compile(r"\*\*狀態\*\*：\s*([A-Za-z]+)")


def spec_scenarios(spec_dir: Path) -> dict[int, list[str]]:
    """Scenario ids per spec number.

    Args:
        spec_dir: docs/specs.

    Returns:
        Spec number -> scenario ids in order (specs without ids are left out).
    """
    out: dict[int, list[str]] = {}
    for path in sorted(spec_dir.glob("*.md")):
        m = SPEC_FILE.match(path.name)
        if not m:
            continue
        ids = list(dict.fromkeys(SCENARIO.findall(path.read_text(encoding="utf-8"))))
        if ids:
            out[int(m.group(1))] = ids
    return out


def spec_status(spec_dir: Path) -> dict[int, str]:
    """Status word of every numbered spec.

    Args:
        spec_dir: docs/specs.

    Returns:
        Spec number -> status (`Implemented`, `Draft`, ...; empty when not stated).
    """
    out: dict[int, str] = {}
    for path in sorted(spec_dir.glob("*.md")):
        m = SPEC_FILE.match(path.name)
        if m:
            found = STATUS.search(path.read_text(encoding="utf-8"))
            out[int(m.group(1))] = found.group(1) if found else ""
    return out


def referencing_tests(tests_dir: Path, number: int) -> list[str]:
    """Test files that mention a spec number.

    Args:
        tests_dir: tests/.
        number: Spec number.

    Returns:
        Relative paths of the test files.
    """
    tag = f"SPEC-{number:03d}"
    return [
        str(path.relative_to(ROOT))
        for path in sorted([*tests_dir.rglob("*.py"), *tests_dir.rglob("*.mjs")])
        if tag in path.read_text(encoding="utf-8", errors="ignore")
    ]


def spec_level_gaps(spec_dir: Path, tests_dir: Path) -> list[int]:
    """Implemented specs before SPEC-030 that no test mentions.

    Args:
        spec_dir: docs/specs.
        tests_dir: tests/.

    Returns:
        Spec numbers without any referencing test.
    """
    return [
        n
        for n, status in spec_status(spec_dir).items()
        if n < ENFORCED_FROM and status == "Implemented" and not referencing_tests(tests_dir, n)
    ]


def covered(tests_dir: Path, number: int, ids: list[str]) -> dict[str, list[str]]:
    """Which test files cover each scenario of one spec.

    Args:
        tests_dir: tests/.
        number: Spec number.
        ids: Scenario ids.

    Returns:
        Scenario id -> test files (relative paths) that mention it.
    """
    tag = f"SPEC-{number:03d}"
    hits: dict[str, list[str]] = {s: [] for s in ids}
    for path in sorted([*tests_dir.rglob("*.py"), *tests_dir.rglob("*.mjs")]):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if tag not in text:
            continue
        for s in ids:
            if re.search(rf"\b{s}\b", text):
                hits[s].append(str(path.relative_to(ROOT)))
    return hits


def main() -> int:
    """Print the trace and fail when an enforced spec has an uncovered scenario.

    Returns:
        Exit code (0 ok, 1 gaps in enforced specs).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="also list covered scenarios")
    args = parser.parse_args()
    gaps = 0
    for number, ids in spec_scenarios(ROOT / "docs" / "specs").items():
        hits = covered(ROOT / "tests", number, ids)
        missing = [s for s in ids if not hits[s]]
        enforced = number >= ENFORCED_FROM
        if enforced:
            gaps += len(missing)
        if enforced:
            mark = "✅" if not missing else "❌"
            print(
                f"{mark} SPEC-{number:03d}: {len(ids) - len(missing)}/{len(ids)} scenarios have tests"
                + (f"; missing {', '.join(missing)}" if missing else "")
            )
        else:
            refs = len(referencing_tests(ROOT / "tests", number))
            print(
                f"{'✅' if refs else '⚪'} SPEC-{number:03d}: referenced by {refs} test file(s) (spec level)"
            )
        if args.all:
            for s in ids:
                print(f"    {s}: {', '.join(hits[s]) or '—'}")
    unlinked = spec_level_gaps(ROOT / "docs" / "specs", ROOT / "tests")
    for number in unlinked:
        print(f"❌ SPEC-{number:03d}: Implemented but no test mentions it")
    return 1 if gaps or unlinked else 0


if __name__ == "__main__":
    sys.exit(main())

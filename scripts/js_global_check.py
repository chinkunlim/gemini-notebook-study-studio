#!/usr/bin/env python3
"""Check every dashboard script for calls to names that do not exist (SPEC-032 R13).

Runs TypeScript over all static/*.js as one program (jsconfig.all.json) and fails on the errors that
mean a real bug: an unknown name (TS2304 / TS2552), an unknown module (TS2307) or a wrong number of
arguments (TS2554 / TS2555). This found four real bugs (a font drop-down that threw, pencil notes
always saved to page 1, a course refresh and a lecture switch that never ran). Other type errors
(mostly DOM element types in untyped scripts) are only counted; the // @ts-check files are checked
strictly by jsconfig.json.

Usage:
    uv run python scripts/js_global_check.py
"""

from __future__ import annotations

import logging
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

logger = logging.getLogger(__name__)

# Ceiling for the remaining type notes in untyped scripts (2026-12-02: 670). Lower it when notes are fixed.
MAX_OTHER_NOTES = 670

ROOT = Path(__file__).resolve().parents[1]
FATAL = {"TS2304", "TS2552", "TS2307", "TS2554", "TS2555"}


def main() -> int:
    """Run tsc and report.

    Returns:
        1 when a fatal error is found or tsc is missing, else 0.
    """
    tsc = ROOT / "node_modules" / ".bin" / "tsc"
    if not tsc.exists():
        print("找不到 tsc：請先執行 pnpm install")
        return 1
    out = subprocess.run(
        [str(tsc), "-p", "jsconfig.all.json"], cwd=ROOT, capture_output=True, text=True
    ).stdout
    errors = re.findall(r"^(\S+)\(\d+,\d+\): error (TS\d+): (.*)$", out, re.MULTILINE)
    fatal = [e for e in errors if e[1] in FATAL]
    for path, code, msg in fatal:
        print(f"❌ {path}: {code} {msg}")
    others = Counter(code for _, code, _ in errors if code not in FATAL)
    notes = sum(others.values())
    print(
        f"{'✅' if not fatal else '❌'} {len(fatal)} missing names / modules / wrong argument counts; "
        f"{notes} other type notes in untyped scripts ({dict(others.most_common(4))})"
    )
    if notes > MAX_OTHER_NOTES:  # SPEC-033 R10: the count may only go down
        print(
            f"❌ type notes rose to {notes} (ceiling {MAX_OTHER_NOTES}); type the new code or fix old notes"
        )
        return 1
    return 1 if fatal else 0


if __name__ == "__main__":
    sys.exit(main())

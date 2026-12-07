#!/usr/bin/env python3
"""Quick test run for the edit loop: every test except the browser end-to-end ones (tests/e2e).

Loads tests exactly like the full command (`unittest discover -s tests -t .`), so the isolation guard
in tests/__init__.py still runs first (ADR-024), then drops the tests under tests/e2e. Run the full
suite (`[commands] test` in .agents/project.toml) before committing; CI always runs everything.

Usage:
    uv run python scripts/test_fast.py        # quiet, failures printed
    uv run python scripts/test_fast.py -v     # one line per test
"""

from __future__ import annotations

import argparse
import logging
import sys
import unittest
from collections.abc import Iterator
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
SKIPPED_PACKAGE = "tests.e2e."


def _flatten(suite: unittest.TestSuite) -> Iterator[unittest.TestCase]:
    """Every test case inside a (nested) suite.

    Args:
        suite: Suite from discovery.

    Yields:
        Test cases, including the placeholders unittest makes for modules that fail to import.
    """
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten(item)
        else:
            yield item


def fast_suite(root: Path = ROOT) -> unittest.TestSuite:
    """Discover the project's tests and leave out tests/e2e.

    Args:
        root: Project root (holds the tests package).

    Returns:
        Suite without the end-to-end tests.
    """
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    found = unittest.defaultTestLoader.discover(str(root / "tests"), top_level_dir=str(root))
    kept = [case for case in _flatten(found) if not case.id().startswith(SKIPPED_PACKAGE)]
    return unittest.TestSuite(kept)


def main() -> int:
    """Run the quick suite.

    Returns:
        Exit code (0 when every test passed).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-v", "--verbose", action="store_true", help="one line per test")
    args = parser.parse_args()
    logger.info("Quick test run started (skipping %s*)", SKIPPED_PACKAGE)
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1, buffer=True).run(fast_suite())
    logger.info("Quick test run finished ok=%s ran=%d", result.wasSuccessful(), result.testsRun)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())

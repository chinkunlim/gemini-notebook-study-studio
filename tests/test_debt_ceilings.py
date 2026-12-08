"""SPEC-033 R10 / S10: technical debt may only go down.

Ceilings recorded on 2026-12-02: mixin classes 29, `except Exception` in services 34, untyped-script type
notes 625 (updated 2026-12-08, checked by scripts/js_global_check.py). Lower a ceiling when you remove debt;
new code uses composition (PROJECT_RULES) and specific exceptions. Engines are shared per database URL.
"""

from __future__ import annotations

import logging
import re
import tempfile
import unittest
from pathlib import Path

from notebooklm_batch_studio.adapters.db.session import create_db_engine

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "notebooklm_batch_studio"
# @spec SPEC-037 S5
MAX_MIXINS = 0
MAX_SERVICE_BROAD_EXCEPTS = 34


def _count(pattern: str, folder: Path) -> int:
    """Lines matching a pattern in the Python files of a folder.

    Args:
        pattern: Regular expression.
        folder: Folder to scan.

    Returns:
        Match count.
    """
    rx = re.compile(pattern)
    return sum(len(rx.findall(p.read_text(encoding="utf-8"))) for p in folder.rglob("*.py"))


class DebtCeilingTest(unittest.TestCase):
    """SPEC-033 S10."""

    def test_mixins_do_not_grow(self) -> None:
        """No new mixin classes."""
        self.assertLessEqual(_count(r"(?m)^class \w*Mixin\b", SRC), MAX_MIXINS)

    def test_service_broad_excepts_do_not_grow(self) -> None:
        """No new `except Exception` in the services layer."""
        self.assertLessEqual(_count(r"except Exception\b", SRC / "services"), MAX_SERVICE_BROAD_EXCEPTS)

    def test_no_silent_broad_except(self) -> None:
        """`except Exception:` followed directly by `pass` is gone everywhere."""
        self.assertEqual(_count(r"except Exception(?: as \w+)?:\s*\n\s*pass\b", SRC), 0)

    def test_one_engine_per_database_url(self) -> None:
        """The same file URL gives the same engine; in-memory databases stay separate."""
        with tempfile.TemporaryDirectory() as tmp:
            url = f"sqlite:///{Path(tmp) / 'a.db'}"
            self.assertIs(create_db_engine(url), create_db_engine(url))
        self.assertIsNot(create_db_engine("sqlite://"), create_db_engine("sqlite://"))


if __name__ == "__main__":
    unittest.main()

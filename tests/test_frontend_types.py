"""SPEC-032 R13: no dashboard script calls a name that does not exist, the API types match the
OpenAPI schema, and every operation id is unique."""

from __future__ import annotations

import logging
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "node_modules" / ".bin"


class FrontendTypesTest(unittest.TestCase):
    """Type checks that guard against calling functions that do not exist."""

    @unittest.skipUnless((BIN / "tsc").exists(), "run `pnpm install` for tsc")
    def test_no_missing_names_in_any_script(self) -> None:
        """scripts/js_global_check.py passes (it once found four real bugs)."""
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "js_global_check.py")],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=ROOT,
        )
        self.assertEqual(done.returncode, 0, done.stdout[-3000:])

    @unittest.skipUnless((BIN / "openapi-typescript").exists(), "run `pnpm install` for openapi-typescript")
    def test_api_types_are_current(self) -> None:
        """static/types/api.d.ts matches the current OpenAPI schema."""
        done = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "gen_api_types.py"), "--check"],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=ROOT,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr[-1500:])

    def test_operation_ids_are_unique(self) -> None:
        """Building the schema raises no duplicate-operation-id warning."""
        with tempfile.TemporaryDirectory() as tmp, warnings.catch_warnings():
            warnings.simplefilter("error")
            data = Path(tmp) / "data"
            create_app(
                config=AppConfig(data_dir=data, database_url=f"sqlite:///{data / 'a.db'}", log_to_file=False)
            ).openapi()


if __name__ == "__main__":
    unittest.main()

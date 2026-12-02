"""SPEC-030 R11 / ISSUE-079: the folder picker's start screen never lists ~/Desktop, ~/Documents or
~/Downloads, and the page gives up waiting with a clear message instead of hanging.

macOS asks the user before a program may list those folders; listing them just to count PDFs on the
start screen froze the add-course wizard until the prompt was answered.
"""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.services import folder_browser
from notebooklm_batch_studio.services.folder_browser import browse_folders

logger = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parents[1] / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"


class StartScreenTest(unittest.TestCase):
    """Home shortcuts are shown without opening them."""

    def setUp(self) -> None:
        """Fake home with the three shortcut folders (one holding a PDF) and a data dir."""
        self.tmpdir = tempfile.TemporaryDirectory()
        base = Path(self.tmpdir.name)
        for name in ("Desktop", "Documents", "Downloads"):
            (base / "home" / name).mkdir(parents=True)
        self.home = (base / "home").resolve()  # macOS: /var is /private/var
        (self.home / "Documents" / "a.pdf").write_bytes(b"%PDF-1.4")
        self.cfg = AppConfig(data_dir=base / "data", database_url="sqlite://")
        self.cfg.ensure_data_dirs()

    def tearDown(self) -> None:
        """Remove temporary files."""
        self.tmpdir.cleanup()

    def test_home_shortcuts_are_not_listed(self) -> None:
        """No home shortcut folder is opened; their PDF count is unknown (None)."""
        opened: list[Path] = []
        real = folder_browser._pdf_count

        def spy(folder: Path) -> int:
            opened.append(folder)
            return real(folder)

        with mock.patch.object(folder_browser, "_pdf_count", side_effect=spy):
            top = browse_folders(None, self.cfg, home=self.home)
        self.assertFalse([f for f in opened if f.parent == self.home], opened)
        home_rows = [f for f in top["folders"] if Path(f["path"]).parent == self.home]
        self.assertEqual(sorted(f["name"] for f in home_rows), ["Desktop", "Documents", "Downloads"])
        self.assertTrue(all(f["pdf_count"] is None for f in home_rows))

    def test_opening_a_home_folder_still_counts_its_pdfs(self) -> None:
        """Clicking into Documents lists it as before (the user asked for it)."""
        docs = browse_folders(str(self.home / "Documents"), self.cfg, home=self.home)
        self.assertEqual(docs["pdf_count"], 1)

    def test_page_shows_loading_and_gives_up_after_a_timeout(self) -> None:
        """browseFolder shows 讀取中 at once and aborts a request that does not answer."""
        js = (STATIC / "studio-wizard.js").read_text(encoding="utf-8")
        body = js[js.index("async function browseFolder") :]
        body = body[: body.index("\n}\n")]
        self.assertIn("讀取中", body)
        self.assertIn("AbortController", body)
        self.assertIn("FOLDER_BROWSE_TIMEOUT_MS", body)


if __name__ == "__main__":
    unittest.main()

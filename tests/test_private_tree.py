"""SPEC-035 R5 / S3: the sign-in folder ends up with folders 700 and files 600 (symlinks untouched)."""

from __future__ import annotations

import logging
import os
import stat
import tempfile
import unittest
from pathlib import Path

from notebooklm_batch_studio.adapters.private_dir import secure_tree

logger = logging.getLogger(__name__)


def _mode(path: Path) -> int:
    """Permission bits.

    Args:
        path: Path.

    Returns:
        Mode bits.
    """
    return stat.S_IMODE(path.lstat().st_mode)


class SecureTreeTest(unittest.TestCase):
    """SPEC-035 S3."""

    def test_open_folders_and_files_are_tightened(self) -> None:
        """755 folders become 700, 644 files become 600; a second run changes nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "home"
            profile = root / "profiles" / "default" / "browser_profile" / "Default"
            profile.mkdir(parents=True)
            cookie = profile / "Cookies"
            cookie.write_text("x")
            for d in (root, root / "profiles", profile):
                os.chmod(d, 0o755)
            os.chmod(cookie, 0o644)
            os.symlink(cookie, profile / "SingletonLock")
            changed = secure_tree(root)
            self.assertGreaterEqual(changed, 4)
            self.assertEqual({_mode(root), _mode(root / "profiles"), _mode(profile)}, {0o700})
            self.assertEqual(_mode(cookie), 0o600)
            self.assertTrue((profile / "SingletonLock").is_symlink())
            self.assertEqual(secure_tree(root), 0)
            self.assertEqual(secure_tree(Path(tmp) / "missing"), 0)


if __name__ == "__main__":
    unittest.main()

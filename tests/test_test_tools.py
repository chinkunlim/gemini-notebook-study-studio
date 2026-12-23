"""Tests for scripts/test_tools.py: project-local k6, OWASP ZAP and Java downloads (TEMPLATE_FEEDBACK F10).

Offline only: archives are built in a temporary folder. Covers the checksum check, safe extraction
(no `..`, no absolute paths, no links that leave the folder) and the pinned download list.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import logging
import re
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]


def _load_script():
    """Import scripts/test_tools.py as a module.

    Returns:
        The loaded module.
    """
    spec = importlib.util.spec_from_file_location("test_tools_script", ROOT / "scripts" / "test_tools.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


tools = _load_script()


class ChecksumTest(unittest.TestCase):
    """A file whose SHA-256 does not match is refused and removed."""

    def test_mismatch_is_refused_and_file_removed(self) -> None:
        """Wrong checksum raises and deletes the file."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.bin"
            path.write_bytes(b"hello")
            with self.assertRaises(ValueError):
                tools.verify_sha256(path, "0" * 64)
            self.assertFalse(path.exists())

    def test_match_is_accepted(self) -> None:
        """Right checksum passes and keeps the file."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.bin"
            path.write_bytes(b"hello")
            tools.verify_sha256(path, hashlib.sha256(b"hello").hexdigest())
            self.assertTrue(path.exists())


class SafeExtractTest(unittest.TestCase):
    """Archives cannot write outside the target folder."""

    def test_zip_with_parent_path_is_refused(self) -> None:
        """A zip member named ../evil is rejected before anything is written."""
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "bad.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../evil.txt", "x")
            dest = Path(tmp) / "out"
            with self.assertRaises(ValueError):
                tools.safe_extract(archive, dest, "zip")
            self.assertFalse((Path(tmp) / "evil.txt").exists())

    def test_tar_with_outside_symlink_is_refused(self) -> None:
        """A tar symlink pointing outside the folder is rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "bad.tar.gz"
            with tarfile.open(archive, "w:gz") as tf:
                info = tarfile.TarInfo("pkg/link")
                info.type = tarfile.SYMTYPE
                info.linkname = "../../outside"
                tf.addfile(info)
            with self.assertRaises(ValueError):
                tools.safe_extract(archive, Path(tmp) / "out", "tar.gz")

    def test_normal_tar_and_inner_symlink_extract(self) -> None:
        """Regular files and links that stay inside the folder are extracted."""
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "ok.tar.gz"
            with tarfile.open(archive, "w:gz") as tf:
                data = b"java"
                info = tarfile.TarInfo("pkg/bin/java")
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
                link = tarfile.TarInfo("pkg/java-link")
                link.type = tarfile.SYMTYPE
                link.linkname = "bin/java"
                tf.addfile(link)
            dest = Path(tmp) / "out"
            tools.safe_extract(archive, dest, "tar.gz")
            self.assertEqual((dest / "pkg" / "bin" / "java").read_bytes(), b"java")


class ManifestTest(unittest.TestCase):
    """The pinned downloads come from official hosts with a full SHA-256."""

    def test_every_tool_is_pinned_to_an_official_https_url(self) -> None:
        """Each entry has an https URL on an allowed host and a 64-hex checksum."""
        self.assertEqual(set(tools.TOOLS), {"k6", "zap", "jre"})
        for name, tool in tools.TOOLS.items():
            with self.subTest(name=name):
                self.assertTrue(tool.url.startswith("https://github.com/"), tool.url)
                self.assertRegex(tool.sha256, re.compile(r"^[0-9a-f]{64}$"))

    def test_zap_keeps_its_home_inside_tools(self) -> None:
        """ZAP gets `-dir .tools/zap-home` so it never writes to the user's home folder (ISSUE-110)."""
        args = tools.tool_args("zap", ["-cmd", "-version"])
        self.assertEqual(args[:2], ["-dir", str(tools.TOOLS_DIR / "zap-home")])
        self.assertEqual(args[2:], ["-cmd", "-version"])
        self.assertEqual(tools.tool_args("zap", ["-dir", "/tmp/x"]), ["-dir", "/tmp/x"])
        self.assertEqual(tools.tool_args("k6", ["version"]), ["version"])

    def test_zap_runs_with_the_project_java(self) -> None:
        """ZAP's environment points JAVA_HOME at the downloaded runtime."""
        env = tools.tool_env("zap", {"PATH": "/usr/bin"})
        self.assertTrue(env["JAVA_HOME"].startswith(str(tools.TOOLS_DIR)))
        self.assertTrue(env["PATH"].startswith(env["JAVA_HOME"]))


if __name__ == "__main__":
    unittest.main()

"""SPEC-034 R4 / S4: updates follow release tags; release notes come from the CHANGELOG."""

from __future__ import annotations

import importlib.util
import logging
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("release_tag", ROOT / "scripts" / "release_tag.py")
assert _spec and _spec.loader
release_tag = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_tag)


class ReleaseTagTest(unittest.TestCase):
    """SPEC-034 S4."""

    def test_latest_tag_is_semantic(self) -> None:
        """v0.10.0 beats v0.9.9; pre-releases and other tags are ignored."""
        tags = ["v0.1.1", "v0.10.0", "v0.9.9", "v1.0.0-rc1", "demo"]
        self.assertEqual(release_tag.latest_tag(tags), "v0.10.0")
        self.assertIsNone(release_tag.latest_tag(["demo"]))

    def test_release_notes_section(self) -> None:
        """The section of the asked version, without the next version's text."""
        changelog = (
            "# Changelog\n\n## [0.1.1] - 2026-12-02\n\n### Fixed\n- a\n\n## [0.1.0] - 2026-10-21\n- b\n"
        )
        self.assertEqual(release_tag.release_notes(changelog, "v0.1.1"), "### Fixed\n- a\n")
        self.assertEqual(release_tag.release_notes(changelog, "v9.9.9"), "")

    def test_update_script_defaults_to_the_latest_tag(self) -> None:
        """update.sh fast-forwards to the latest tag; --main keeps the old pull."""
        text = (ROOT / "scripts" / "update.sh").read_text(encoding="utf-8")
        self.assertIn("release_tag.py latest", text)
        self.assertIn('git merge --ff-only "$TAG"', text)
        self.assertIn("--main)", text)

    def test_current_changelog_has_notes_for_v0_1_1(self) -> None:
        """The released version has notes to publish."""
        notes = release_tag.release_notes((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), "v0.1.1")
        self.assertIn("SPEC-033", notes)


if __name__ == "__main__":
    unittest.main()

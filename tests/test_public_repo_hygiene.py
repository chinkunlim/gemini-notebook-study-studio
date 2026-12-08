"""Public repository hygiene and release checks (SPEC-035 S1, S7; SPEC-036 S6)."""

from __future__ import annotations

import logging
import re
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.com\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")


class PublicRepoHygieneTest(unittest.TestCase):
    """Verify de-identification, workflows, defaults, and README links."""

    def test_env_example_and_static_have_no_personal_email_or_initials(self) -> None:
        """SPEC-035 S1: .env.example and static web sources contain no personal email or 'LK'."""
        env_text = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIsNone(_EMAIL_RE.search(env_text))
        self.assertNotIn('"LK"', env_text)

        static_dir = ROOT / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"
        for path in sorted(static_dir.rglob("*")):
            if not path.is_file() or path.suffix not in {".html", ".js", ".css"}:
                continue
            if "vendor" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(_EMAIL_RE.search(text), f"email found in {path.relative_to(ROOT)}")
            self.assertNotIn('"LK"', text, f"'LK' found in {path.relative_to(ROOT)}")

    def test_pages_workflow_and_license_exist(self) -> None:
        """SPEC-035 S7: public repo includes the GitHub Pages workflow and MIT LICENSE."""
        pages = ROOT / ".github" / "workflows" / "pages.yml"
        self.assertTrue(pages.is_file(), "missing .github/workflows/pages.yml")
        self.assertIn("build_demo.py", pages.read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "LICENSE").is_file(), "missing LICENSE")

    def test_public_defaults_and_readme_links(self) -> None:
        """SPEC-036 S6: public defaults use gemini-notebook-study-studio and README links resolve."""
        config_dir = ROOT / "src" / "notebooklm_batch_studio" / "config"
        settings_text = (config_dir / "settings.py").read_text(encoding="utf-8") + (
            config_dir / "data_paths.py"
        ).read_text(encoding="utf-8")
        self.assertIn("gemini-notebook-study-studio", settings_text)

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("gemini-notebook-study-studio", readme)
        for target in _MD_LINK_RE.findall(readme):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            self.assertTrue(
                (ROOT / target).exists(),
                f"broken README link: {target}",
            )


if __name__ == "__main__":
    unittest.main()

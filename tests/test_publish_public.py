"""SPEC-035 S1, S5, S6, S7: the public copy holds no personal data, is tested before it is pushed, and its
demo page is built by CI."""

from __future__ import annotations

import importlib.util
import logging
import re
import tempfile
import unittest
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"
_spec = importlib.util.spec_from_file_location("publish_public", ROOT / "scripts" / "publish_public.py")
assert _spec and _spec.loader
pp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pp)


class NoPersonalDefaultsTest(unittest.TestCase):
    """SPEC-035 S1."""

    def test_example_env_and_page_have_no_personal_data(self) -> None:
        """.env.example uses example.com; the page and scripts never hard-code the LK initials."""
        env = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"[\w.+-]+@(?!example\.com)[A-Za-z][\w.-]*\.[A-Za-z]{2,}", env), [])
        for path in [STATIC / "index.html", *STATIC.glob("*.js")]:
            self.assertIsNone(
                re.search(r"['\">]LK['\"<]|\bLK 的學習", path.read_text(encoding="utf-8")), path.name
            )


class PublicCopyTest(unittest.TestCase):
    """SPEC-035 S5 / S6."""

    def test_replacements_and_scan_on_a_sample(self) -> None:
        """Rules replace names consistently; generic rules still catch an e-mail address (made-up names)."""
        rules = [(r"(XX_{0,2})12345", r"\g<1>99999"), ("真實課名", "虛構課名")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("115-1_XX12345 真實課名 與 XX__12345-真實課名", encoding="utf-8")
            (root / "b.py").write_text("nothing to change", encoding="utf-8")
            self.assertEqual(pp.sanitize(root, rules), 1)
            expected = "115-1_XX99999 虛構課名 與 XX__99999-虛構課名"
            self.assertEqual((root / "a.md").read_text(encoding="utf-8"), expected)
            self.assertEqual(pp.scan(root, ["12345", "真實課名"]), [])
            (root / "c.txt").write_text("me" + "@" + "gmail.com", encoding="utf-8")
            self.assertEqual(len(pp.scan(root, list(pp.BASE_FORBIDDEN))), 1)

    def test_private_rules_stay_private(self) -> None:
        """The real-name rules file is excluded from the public copy, and the script holds no real names."""
        self.assertIn(".agents/public_release.json", pp.EXCLUDE)
        source = (ROOT / "scripts" / "publish_public.py").read_text(encoding="utf-8")
        private = ROOT / ".agents" / "public_release.json"
        if private.is_file():  # only in the private repository
            for pattern in pp.load_rules(private)[1]:
                self.assertIsNone(re.search(pattern, source), pattern)

    def test_exported_head_is_clean(self) -> None:
        """The committed tree, pruned and sanitized, has no hits, no internal files, and a LICENSE."""
        with tempfile.TemporaryDirectory() as tmp:
            summary = pp.prepare("HEAD", Path(tmp))
            self.assertEqual(summary["hits"], [])
            for rel in (
                ".agents/tasks",
                ".agents/handoff",
                "CLAUDE.md",
                "docs/superpowers",
                ".github/dependabot.yml",
            ):
                self.assertFalse((Path(tmp) / rel).exists(), rel)
            self.assertIn("MIT License", (Path(tmp) / "LICENSE").read_text(encoding="utf-8"))
            ignored = (Path(tmp) / ".gitignore").read_text(encoding="utf-8")
            for rel in (".agents/tasks/", ".agents/handoff/", ".agents/conversations/"):
                self.assertIn(rel, ignored)  # personal records never committed in the public copy
            self.assertTrue((Path(tmp) / "docs" / "ROADMAP.md").is_file())

    @unittest.skipUnless(
        (ROOT / ".agents" / "public_release.json").is_file(), "only meaningful in the private repository"
    )
    def test_public_copy_has_its_own_folders_name_and_no_broken_links(self) -> None:
        """SPEC-036 S6: separate data and sign-in folders, the public name, and no links to removed files."""
        # names are built from parts so the publishing rename does not rewrite this test itself
        public, private = "gemini-notebook-study-studio", "notebooklm-batch" + "-studio"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pp.prepare("HEAD", root)
            env = (root / ".env.example").read_text(encoding="utf-8")
            self.assertIn("projects-data/" + public, env)
            self.assertIn(".config/" + public, env)
            settings = (root / "src" / "notebooklm_batch_studio" / "config" / "settings.py").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("projects-data/" + private, settings)
            readme = (root / "README.md").read_text(encoding="utf-8")
            self.assertTrue(readme.startswith("# " + public))
            self.assertIn("cd " + public, readme)
            broken = []
            for md in root.rglob("*.md"):
                for m in pp.LINK.finditer(md.read_text(encoding="utf-8")):
                    target = m.group(2)
                    if (
                        not target.startswith(("http", "mailto:", "javascript:"))
                        and not (md.parent / target).exists()
                    ):
                        broken.append(f"{md.relative_to(root)} -> {target}")
            self.assertEqual(broken, [])

    def test_tests_run_before_anything_is_pushed(self) -> None:
        """S6: main() verifies the copy (full tests) before publishing, and verify runs the test suite."""
        source = (ROOT / "scripts" / "publish_public.py").read_text(encoding="utf-8")
        main = source[source.index("def main(") :]
        self.assertLess(main.index("verify(tree)"), main.index("publish(args.tag"))
        verify = source[source.index("def verify(") : source.index("def prepare(")]
        self.assertIn('"unittest", "discover", "-s", "tests", "-t", "."', verify)


class AlreadyPublishedTest(unittest.TestCase):
    """Running the same release again ends cleanly instead of failing at `git commit`."""

    def test_existing_tag_is_reported_as_done(self) -> None:
        """When the public repository already has the tag, main() returns 0 before building anything."""
        from unittest import mock

        with (
            mock.patch.object(pp, "published_tags", return_value={"v9.9.9"}),
            mock.patch.object(pp, "prepare") as prepare,
            mock.patch("sys.argv", ["publish_public.py", "v9.9.9", "--yes"]),
        ):
            self.assertEqual(pp.main(), 0)
        prepare.assert_not_called()


class PagesWorkflowTest(unittest.TestCase):
    """SPEC-035 S7."""

    def test_pages_workflow_builds_and_deploys_the_demo(self) -> None:
        """The Pages workflow builds the demo, deploys it, runs only on the public repo, and pins SHAs."""
        wf = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        self.assertIn("scripts/build_demo.py", wf)
        self.assertIn("actions/deploy-pages@", wf)
        self.assertIn("github.event.repository.visibility == 'public'", wf)
        uses = re.findall(r"uses:\s*(\S+)", wf)
        self.assertEqual([u for u in uses if not re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u)], [])


if __name__ == "__main__":
    unittest.main()

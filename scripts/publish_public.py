#!/usr/bin/env python3
"""Publish a release to the public repository, without personal data (SPEC-035 R7).

The development repository is private and keeps its full history. For each release tag this script
builds a clean copy and pushes it, as one commit with the same tag, to the public repository
`chinkunlim/gemini-notebook-study-studio`:

1. export the tag with `git archive` (only committed files);
2. remove internal files (task cards, hand-off board, agent entry files, plans, template notes, the
   generated demo page — CI builds that);
3. replace real course data with fictional examples and point URLs at the public repository;
4. scan for anything personal (e-mail addresses, the user's account name, real course codes and names);
5. regenerate the directory tree, then run the framework checks and the full test suite inside the copy;
6. only when all of that passes: commit, tag, push, and create the GitHub Release from the CHANGELOG.

Usage:
    uv run python scripts/publish_public.py v0.1.2 --dry-run   # build and check, push nothing
    uv run python scripts/publish_public.py v0.1.2             # publish (asks before pushing)
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from io import BytesIO
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_REPO = "chinkunlim/gemini-notebook-study-studio"
PRIVATE_SLUG = "chinkunlim/gemini-notebook-study-studio"

EXCLUDE = (
    ".agents/public_release.json",
    ".agents/tasks",
    ".agents/handoff",
    ".agents/conversations",
    ".claude",
    ".cursor",
    ".windsurf",
    ".github/copilot-instructions.md",
    # version-update PRs belong to the private repository: every publish replaces the public files, so a
    # PR merged there would be overwritten; the public repository keeps Dependabot security alerts
    ".github/dependabot.yml",
    "CLAUDE.md",
    "GEMINI.md",
    "docs/superpowers",
    "docs/TEMPLATE_FEEDBACK.md",
    "docs/demo/index.html",
)

# Generic rules live here; the real names to replace or refuse are in the private file
# `.agents/public_release.json`, which is never exported (otherwise the lists would publish them).
PRIVATE_MAP = ROOT / ".agents" / "public_release.json"
BASE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    # the public version keeps its own data and sign-in folders, so a clone next to the private
    # project never reads or writes the private project's data (SPEC-036 R5)
    (r"projects-data/gemini-notebook-study-studio", "projects-data/gemini-notebook-study-studio"),
    (r"\.config/gemini-notebook-study-studio", ".config/gemini-notebook-study-studio"),
    (r"(?m)^# notebooklm-batch-studio$", "# gemini-notebook-study-studio"),
    (
        r"git clone https://github.com/chinkunlim/gemini-notebook-study-studio.git && cd gemini-notebook-study-studio",
        f"git clone https://github.com/{PUBLIC_REPO}.git && cd gemini-notebook-study-studio",
    ),
    (re.escape(PRIVATE_SLUG), PUBLIC_REPO),
    (r"chinkunlim\.github\.io/notebooklm-batch-studio", "chinkunlim.github.io/gemini-notebook-study-studio"),
)
BASE_FORBIDDEN: tuple[str, ...] = (
    r"[A-Za-z0-9._%+-]+@gmail\.com",
    r"/Users/(?!username|me\b)\w+",
)


def load_rules(path: Path = PRIVATE_MAP) -> tuple[list[tuple[str, str]], list[str]]:
    """Replacement and refusal rules: the generic ones plus the private ones when the file exists.

    Args:
        path: Private rules file.

    Returns:
        (replacements, forbidden patterns).
    """
    extra = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    repl = [*(tuple(r) for r in extra.get("replacements", [])), *BASE_REPLACEMENTS]
    return [(str(a), str(b)) for a, b in repl], [*extra.get("forbidden", []), *BASE_FORBIDDEN]


TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".toml",
    ".json",
    ".js",
    ".mjs",
    ".css",
    ".html",
    ".txt",
    ".yml",
    ".yaml",
    ".ini",
    ".cfg",
    ".sh",
    ".example",
    ".lock",
    ".mako",
    ".csv",
    ".ts",
    ".opml",
    ".webmanifest",
    "",
}


def export_tree(tag: str, dest: Path) -> None:
    """Extract the files of a tag (committed content only).

    Args:
        tag: Tag or commit.
        dest: Empty folder.
    """
    data = subprocess.run(
        ["git", "archive", "--format=tar", tag], cwd=ROOT, capture_output=True, check=True
    ).stdout
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")


def prune(dest: Path) -> list[str]:
    """Remove internal files.

    Args:
        dest: Exported tree.

    Returns:
        Removed relative paths.
    """
    removed = []
    for rel in EXCLUDE:
        target = dest / rel
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
        else:
            continue
        removed.append(rel)
    return removed


LINK = re.compile(r"\[([^\]]+)\]\(([^)#\s]+)(#[^)]*)?\)")


def unlink_missing(dest: Path) -> int:
    """Turn Markdown links to files that are not in the public copy into plain text.

    Args:
        dest: Exported tree (after pruning).

    Returns:
        Number of links removed.
    """
    removed = 0
    for path in dest.rglob("*.md"):
        text = path.read_text(encoding="utf-8")

        def keep_or_text(m: re.Match[str], base: Path = path.parent) -> str:
            """Keep a link whose target exists (or is external); otherwise keep only its text.

            Args:
                m: Link match.
                base: Folder of the Markdown file.

            Returns:
                Replacement text.
            """
            nonlocal removed
            target = m.group(2)
            if target.startswith(("http:", "https:", "mailto:", "javascript:")) or (base / target).exists():
                return m.group(0)
            removed += 1
            return m.group(1)

        new = LINK.sub(keep_or_text, text)
        if new != text:
            path.write_text(new, encoding="utf-8")
    return removed


def _text_files(dest: Path) -> list[Path]:
    """Text files of the tree (by suffix, and only when they decode as UTF-8).

    Args:
        dest: Exported tree.

    Returns:
        File paths.
    """
    out = []
    for path in dest.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix.lower() in TEXT_SUFFIXES:
            try:
                path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            out.append(path)
    return out


def sanitize(dest: Path, replacements: list[tuple[str, str]] | None = None) -> int:
    """Apply the replacements to every text file.

    Args:
        dest: Exported tree.
        replacements: (pattern, replacement) pairs; default from `load_rules()`.

    Returns:
        Number of files changed.
    """
    replacements = load_rules()[0] if replacements is None else replacements
    changed = 0
    for path in _text_files(dest):
        text = path.read_text(encoding="utf-8")
        new = text
        for pattern, repl in replacements:
            new = re.sub(pattern, repl, new)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def scan(dest: Path, forbidden: list[str] | None = None) -> list[str]:
    """Find anything personal left in the tree.

    Args:
        dest: Exported tree.
        forbidden: Regular expressions; default from `load_rules()`.

    Returns:
        `relative/path: pattern` lines (empty when clean).
    """
    forbidden = load_rules()[1] if forbidden is None else forbidden
    hits = []
    for path in _text_files(dest):
        text = path.read_text(encoding="utf-8")
        for pattern in forbidden:
            if re.search(pattern, text):
                hits.append(f"{path.relative_to(dest)}: {pattern}")
    return hits


def _run(cmd: list[str], cwd: Path) -> None:
    """Run a command and stop on failure, showing its output tail.

    Args:
        cmd: Command.
        cwd: Folder.

    Raises:
        SystemExit: When the command fails.
    """
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if done.returncode != 0:
        print(done.stdout[-3000:] + done.stderr[-3000:])
        raise SystemExit(f"❌ failed: {' '.join(cmd)}")


def verify(dest: Path) -> None:
    """Regenerate the tree, then run the framework checks and the full tests inside the copy.

    Args:
        dest: Exported tree (a git repository with one commit is created for the checks).
    """
    _run(["git", "init", "-q", "-b", "main"], dest)
    _run(["git", "add", "-A"], dest)
    _run(
        ["git", "-c", "user.name=release", "-c", "user.email=release@example.com", "commit", "-qm", "export"],
        dest,
    )
    _run([sys.executable, "scripts/agentctl.py", "tree"], dest)
    _run(["uv", "sync", "--locked", "--quiet"], dest)
    _run(["uv", "run", "python", "scripts/agentctl.py", "check"], dest)  # the same checks as the public CI
    _run(["uv", "run", "python", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-b"], dest)
    shutil.rmtree(dest / ".git")
    shutil.rmtree(dest / ".venv", ignore_errors=True)


PUBLIC_GITIGNORE = """
# Personal working records stay out of the public repository (SPEC-035 follow-up): the agent framework
# writes task cards, the hand-off board and conversation notes; in this public copy they are local only.
.agents/tasks/
.agents/handoff/
.agents/conversations/
"""


def protect_personal_records(dest: Path) -> None:
    """Make git ignore task cards, hand-off notes and conversations in the public copy.

    Args:
        dest: Exported tree.
    """
    ignore = dest / ".gitignore"
    text = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    if ".agents/tasks/" not in text:
        ignore.write_text(text.rstrip("\n") + "\n" + PUBLIC_GITIGNORE, encoding="utf-8")


def prepare(tag: str, dest: Path) -> dict[str, object]:
    """Export, prune, sanitize and scan (no tests, no push).

    Args:
        tag: Tag or commit.
        dest: Empty folder.

    Returns:
        Summary with `removed`, `changed`, `hits`.
    """
    export_tree(tag, dest)
    removed = prune(dest)
    changed = sanitize(dest)
    unlinked = unlink_missing(dest)
    protect_personal_records(dest)
    return {"removed": removed, "changed": changed, "unlinked": unlinked, "hits": scan(dest)}


def publish(tag: str, tree: Path, work: Path) -> None:
    """Commit the clean tree to the public repository, tag it, push, and create the Release.

    Args:
        tag: Release tag.
        tree: Verified clean tree.
        work: Scratch folder for the clone.
    """
    clone = work / "public"
    _run(["gh", "repo", "clone", PUBLIC_REPO, str(clone), "--", "-q"], work)
    for item in clone.iterdir():
        if item.name != ".git":
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.copytree(tree, clone, dirs_exist_ok=True)
    _run(["git", "checkout", "-q", "-B", "main"], clone)
    _run(["git", "add", "-A"], clone)
    _run(["git", "commit", "-qm", f"Release {tag}"], clone)
    _run(["git", "tag", "-a", tag, "-m", f"Release {tag}"], clone)
    _run(["git", "push", "-q", "-u", "origin", "main", "--follow-tags"], clone)
    notes = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "release_tag.py"), "notes", tag],
        capture_output=True,
        text=True,
    ).stdout
    notes_file = work / "notes.md"
    notes_file.write_text(notes or f"Release {tag}", encoding="utf-8")
    _run(["gh", "release", "create", tag, "--repo", PUBLIC_REPO, "--notes-file", str(notes_file)], work)


def published_tags(repo: str = PUBLIC_REPO) -> set[str]:
    """Tags that already exist on the public repository.

    Args:
        repo: owner/name.

    Returns:
        Tag names (empty when the list cannot be read).
    """
    done = subprocess.run(
        ["gh", "api", f"repos/{repo}/tags", "--paginate", "--jq", ".[].name"], capture_output=True, text=True
    )
    return set(done.stdout.split()) if done.returncode == 0 else set()


def main() -> int:
    """Build, check and (unless --dry-run) publish.

    Returns:
        Exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tag", help="release tag, e.g. v0.1.2")
    parser.add_argument("--dry-run", action="store_true", help="build and check only; push nothing")
    parser.add_argument("--yes", action="store_true", help="do not ask before pushing")
    args = parser.parse_args()
    if not args.dry_run and args.tag in published_tags():
        print(f"✅ {args.tag} is already published at https://github.com/{PUBLIC_REPO}; nothing to do")
        return 0
    with tempfile.TemporaryDirectory(prefix="public-release-") as tmp:
        tree = Path(tmp) / "tree"
        tree.mkdir()
        summary = prepare(args.tag, tree)
        print(f"removed: {', '.join(summary['removed'])}")  # type: ignore[arg-type]
        print(f"files with replacements: {summary['changed']}")
        if summary["hits"]:
            print("❌ personal data left:\n  " + "\n  ".join(summary["hits"]))  # type: ignore[arg-type]
            return 1
        print("✅ no personal data found")
        verify(tree)
        print("✅ tree regenerated, framework checks and full tests passed in the clean copy")
        if args.dry_run:
            return 0
        if not args.yes and input(f"Push {args.tag} to {PUBLIC_REPO}? type yes: ").strip() != "yes":
            print("cancelled")
            return 1
        publish(args.tag, tree, Path(tmp))
        print(f"✅ published {args.tag} to https://github.com/{PUBLIC_REPO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

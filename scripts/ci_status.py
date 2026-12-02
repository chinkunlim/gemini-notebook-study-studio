#!/usr/bin/env python3
"""Show the latest GitHub CI and Pages results so a red build never goes unnoticed (SPEC-031 R3).

Usage:
    uv run python scripts/ci_status.py           # latest result of each workflow
    uv run python scripts/ci_status.py --wait    # wait for runs of the current commit to finish
    uv run python scripts/ci_status.py --branch main

Only runs of the current branch count (SPEC-033 R1): a newer run on a Dependabot branch must not stand
in for the commit that was just pushed.

Exit code 1 when the latest run of any workflow failed, 2 when `gh` is missing or not signed in.
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import subprocess
import sys
import time
from typing import Any

logger = logging.getLogger(__name__)

FIELDS = "databaseId,workflowName,status,conclusion,headSha,headBranch,displayTitle,createdAt,url"


def latest_per_workflow(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the newest run of each workflow (runs come newest first from `gh`).

    Args:
        runs: Rows from `gh run list --json`.

    Returns:
        One row per workflow name, in first-seen order.
    """
    seen: dict[str, dict[str, Any]] = {}
    for run in runs:
        seen.setdefault(str(run.get("workflowName")), run)
    return list(seen.values())


def on_branch(runs: list[dict[str, Any]], branch: str) -> list[dict[str, Any]]:
    """Keep the runs of one branch.

    Args:
        runs: Rows from `gh run list --json`.
        branch: Branch name.

    Returns:
        Matching rows, order kept.
    """
    return [r for r in runs if r.get("headBranch") == branch]


def still_waiting(runs: list[dict[str, Any]], head: str) -> bool:
    """Tell whether HEAD has no run yet or one that is not finished.

    Args:
        runs: Latest run per workflow of the branch.
        head: Commit id of HEAD.

    Returns:
        True while waiting makes sense.
    """
    mine = [r for r in runs if r.get("headSha") == head]
    return not mine or any(r.get("status") != "completed" for r in mine)


def describe(run: dict[str, Any]) -> str:
    """One readable line for a run.

    Args:
        run: Row from `gh run list --json`.

    Returns:
        e.g. `❌ CI  failure  2ba78ef  refactor(...)`.
    """
    state = run.get("conclusion") or run.get("status")
    icon = {"success": "✅", "failure": "❌", "cancelled": "⚪"}.get(str(state), "⏳")
    sha = str(run.get("headSha", ""))[:7]
    return f"{icon} {run.get('workflowName')}  {state}  {sha}  {str(run.get('displayTitle', ''))[:70]}"


def any_failed(runs: list[dict[str, Any]]) -> bool:
    """Tell whether the latest run of any workflow failed.

    Args:
        runs: Latest run per workflow.

    Returns:
        True when one concluded with failure.
    """
    return any(r.get("conclusion") == "failure" for r in runs)


def _gh_runs(branch: str, limit: int = 30) -> list[dict[str, Any]]:
    """Read recent runs of one branch with the GitHub CLI.

    Args:
        branch: Branch name.
        limit: How many runs to read.

    Returns:
        Parsed rows.
    """
    out = subprocess.run(
        ["gh", "run", "list", "-b", branch, "-L", str(limit), "--json", FIELDS],
        capture_output=True,
        text=True,
        check=True,
    )
    return list(json.loads(out.stdout))


def main() -> int:
    """Print the latest results; optionally wait for the current commit's runs.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wait", action="store_true", help="wait until runs of HEAD finish (max 15 min)")
    parser.add_argument("--branch", help="branch to report (default: the current branch)")
    args = parser.parse_args()
    if not shutil.which("gh"):
        print("找不到 GitHub CLI（gh），無法讀取 CI 結果。")
        return 2
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    branch = (
        args.branch
        or subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True
        ).stdout.strip()
    )
    deadline = time.monotonic() + 900
    while True:
        try:
            latest = latest_per_workflow(on_branch(_gh_runs(branch), branch))
        except subprocess.CalledProcessError as exc:
            print(f"讀不到 CI 結果（gh 是否已登入？）：{exc.stderr.strip()[:200]}")
            return 2
        if not (args.wait and still_waiting(latest, head) and time.monotonic() < deadline):
            break
        time.sleep(20)
    print(f"branch {branch}, HEAD {head[:7]}")
    for run in latest:
        print(describe(run))
    if any_failed(latest):
        print("有工作流程失敗：用 `gh run view <id> --log-failed` 看原因。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""List features nobody used, for the feature review before a release (SPEC-033 R12).

Compares every page, workbench item and page action in the code (the same lists as
`docs/product/FEATURE_INVENTORY.md`) with the local usage counts (`feature_usage` table, read-only) and
prints the ones never used or idle for `--days` days. Removing anything is the user's decision; follow
the keep / merge / remove rules in the inventory.

Usage:
    uv run python scripts/usage_review.py --days 28
    uv run python scripts/usage_review.py --days 28 --db /path/to/app.db
"""

from __future__ import annotations

import argparse
import logging
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"view": "頁面", "tool": "工作台項目", "action": "頁面動作"}


def known_features() -> dict[str, list[str]]:
    """Every feature name in the code.

    Returns:
        Kind -> names.
    """
    sys.path.insert(0, str(ROOT / "scripts"))
    import feature_inventory as inv

    return {
        "view": [v for v, _ in inv.web_views()],
        "tool": [t for t, _ in inv.workbench_items()],
        "action": inv.page_actions(),
    }


def read_usage(db: Path) -> dict[str, tuple[int, datetime]]:
    """Usage counts from the database, opened read-only.

    Args:
        db: SQLite file.

    Returns:
        Name -> (count, last used, UTC).
    """
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as con:
        has = con.execute("SELECT 1 FROM sqlite_master WHERE name='feature_usage'").fetchone()
        rows = con.execute("SELECT name, count, last_used_at FROM feature_usage").fetchall() if has else []
    out = {}
    for name, count, last in rows:
        at = datetime.fromisoformat(str(last))
        out[str(name)] = (int(count), at if at.tzinfo else at.replace(tzinfo=UTC))
    return out


def _default_db() -> Path:
    """The configured database file.

    Returns:
        Path from the app configuration.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from notebooklm_batch_studio.config.settings import load_config

    return Path(load_config().database_url.removeprefix("sqlite:///"))


def main() -> int:
    """Print the review.

    Returns:
        Exit code (0; 2 when the database is missing).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=28, help="idle threshold in days (default 28)")
    parser.add_argument("--db", type=Path, help="SQLite file (default: the configured database)")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "src"))
    from notebooklm_batch_studio.services.feature_usage import usage_review

    db = args.db or _default_db()
    if not db.is_file():
        print(f"找不到資料庫：{db}")
        return 2
    review = usage_review(known_features(), read_usage(db), args.days)
    for kind, rows in review.items():
        print(f"\n## {LABELS[kind]}：{len(rows)} 個沒用過或 {args.days} 天以上沒用")
        for r in rows:
            when = "從未使用" if r["idle_days"] is None else f"{r['idle_days']} 天前（共 {r['count']} 次）"
            print(f"- {r['name']}：{when}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

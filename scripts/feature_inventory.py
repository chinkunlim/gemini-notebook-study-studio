#!/usr/bin/env python3
"""Generate the feature inventory `docs/product/FEATURE_INVENTORY.md` (SPEC-032 R27).

Lists every feature entry point from the code itself — MCP tools (and whether the `study` tool set keeps
them), HTTP operations by tag, the dashboard pages, workbench items and page actions — with counts, where
usage numbers come from, and the keep / merge / remove rules. `tests/test_feature_inventory.py` fails
when the file is out of date, so the counts in each release note match the code.

Usage:
    uv run python scripts/feature_inventory.py            # regenerate
    uv run python scripts/feature_inventory.py --check    # exit 1 when the file is out of date
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "docs" / "product" / "FEATURE_INVENTORY.md"
STATIC = ROOT / "src" / "notebooklm_batch_studio" / "entrypoints" / "static"
HTTP_METHODS = ("get", "post", "put", "patch", "delete")

RULES = """## 去留規則

功能數量只增不減會讓介面與 AI 工具越來越難選。每次發版前看一次本表與使用統計（設定 →「使用統計」，
或 `GET /api/usage`；只存在這台電腦的資料庫，名稱與次數，不含內容）：

| 情況 | 判斷 | 做法 |
|---|---|---|
| 頁面動作或工作台項目 90 天內 0 次使用，且沒有 MCP／HTTP 使用者 | 移除候選 | 寫進 CHANGELOG「Deprecated」，下一版移除；先問使用者 |
| 兩個功能做同一件事（例如兩個入口開同一個面板） | 合併 | 留使用次數多的入口，另一個改成捷徑或移除 |
| MCP 工具只有完整工具組用到、`study` 工具組沒有 | 保留 | AI 用戶端改用 `--toolset study` 時不受影響 |
| 會修改或刪除資料的 MCP 工具 | 保留但要 `confirm` | 核心規則 13 |
| 新功能 | 三個入口一起接 | HTTP、MCP、網頁（核心規則 13），本表重新產生 |

每次發版在 CHANGELOG 寫「功能數量：MCP n、HTTP n、頁面 n、工作台 n、頁面動作 n」與上一版的差。
"""


def _app_config(tmp: str) -> Any:
    """Configuration on a throw-away data folder.

    Args:
        tmp: Temporary folder.

    Returns:
        AppConfig.
    """
    from notebooklm_batch_studio.config.settings import AppConfig

    data = Path(tmp) / "data"
    return AppConfig(
        app_env="test", log_to_file=False, data_dir=data, database_url=f"sqlite:///{data / 'db' / 'app.db'}"
    )


def mcp_tools() -> list[tuple[str, str]]:
    """Every MCP tool of the full server with the first line of its description.

    Returns:
        Sorted (name, summary) pairs.
    """
    from notebooklm_batch_studio.entrypoints.mcp_server import build_mcp_server

    with tempfile.TemporaryDirectory() as tmp:
        server = build_mcp_server(config=_app_config(tmp))
        tools = server._tool_manager.list_tools()
    return sorted((t.name, (t.description or "").strip().split("\n")[0]) for t in tools)


def http_operations() -> dict[str, list[tuple[str, str, str]]]:
    """HTTP operations of the OpenAPI schema grouped by tag.

    Returns:
        Tag -> sorted (METHOD, path, operationId).
    """
    from notebooklm_batch_studio.entrypoints.api import create_app

    with tempfile.TemporaryDirectory() as tmp:
        schema = create_app(config=_app_config(tmp)).openapi()
    groups: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for path, item in schema["paths"].items():
        for method in HTTP_METHODS:
            op = item.get(method)
            if op:
                tag = (op.get("tags") or ["Other"])[0]
                groups[tag].append((method.upper(), path, op.get("operationId", "")))
    return {tag: sorted(ops, key=lambda o: (o[1], o[0])) for tag, ops in sorted(groups.items())}


def web_views() -> list[tuple[str, str]]:
    """Dashboard pages from the side dock.

    Returns:
        (view id, label) in dock order.
    """
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    return re.findall(r'class="dock-btn[^"]*" data-view="(\w+)" aria-label="([^"]+)"', html)


def workbench_items() -> list[tuple[str, str]]:
    """Study workbench items (TOOLS in studio-shell.js).

    Returns:
        (item id, name) in order.
    """
    js = (STATIC / "studio-shell.js").read_text(encoding="utf-8")
    block = js[js.index("const TOOLS = [") : js.index("];", js.index("const TOOLS = ["))]
    return re.findall(r"id: '(\w+)', name: '([^']+)'", block)


def page_actions() -> list[str]:
    """Functions the page calls through `data-on-*` attributes.

    Returns:
        Sorted unique function names.
    """
    pattern = re.compile(r'data-on-[a-z]+="([A-Za-z_$][\w$]*)')
    names: set[str] = set()
    for path in [STATIC / "index.html", *STATIC.glob("*.js")]:
        names.update(pattern.findall(path.read_text(encoding="utf-8")))
    return sorted(names)


def render() -> str:
    """Build the inventory text.

    Returns:
        Markdown document.
    """
    from notebooklm_batch_studio.entrypoints.mcp_toolsets import STUDY_TOOLS

    tools, ops, views, items, actions = (
        mcp_tools(),
        http_operations(),
        web_views(),
        workbench_items(),
        page_actions(),
    )
    n_ops = sum(len(v) for v in ops.values())
    out = [
        "# 功能盤點（FEATURE_INVENTORY）",
        "",
        "> 由 `scripts/feature_inventory.py` 從程式產生，請勿手改；新增或移除功能後重新產生（SPEC-032 R27）。",
        "",
        "## 數量",
        "",
        "| 入口 | 數量 |",
        "|---|---|",
        f"| MCP 工具（完整） | {len(tools)} |",
        f"| MCP 工具（`--toolset study`） | {len(STUDY_TOOLS)} |",
        f"| HTTP 操作 | {n_ops} |",
        f"| 網頁頁面 | {len(views)} |",
        f"| 研讀工作台項目 | {len(items)} |",
        f"| 網頁動作（data-on-*） | {len(actions)} |",
        "",
        "## 使用量從哪裡來",
        "",
        "- 網頁：`studio-usage.js` 記錄頁面（`view:<id>`）、工作台項目（`tool:<id>`）與每個 data-on-* 動作的次數，",
        "  分批送到 `POST /api/usage`，存在本機資料庫 `feature_usage` 表；`GET /api/usage` 讀取。",
        "- MCP／HTTP：log（`DATA_DIR/logs/`）有每次呼叫的開始與結束；沒有另外計數。",
        "",
        RULES,
        "## 網頁頁面",
        "",
        "| id | 名稱 |",
        "|---|---|",
        *[f"| `{v}` | {label} |" for v, label in views],
        "",
        "## 研讀工作台項目",
        "",
        "| id | 名稱 |",
        "|---|---|",
        *[f"| `{i}` | {name} |" for i, name in items],
        "",
        "## MCP 工具",
        "",
        "| 工具 | study | 說明 |",
        "|---|---|---|",
        *[f"| `{n}` | {'✓' if n in STUDY_TOOLS else ''} | {d.replace('|', '／')} |" for n, d in tools],
        "",
        "## HTTP 操作",
        "",
    ]
    for tag, rows in ops.items():
        out += [f"### {tag}（{len(rows)}）", "", "| 方法 | 路徑 | operationId |", "|---|---|---|"]
        out += [f"| {m} | `{p}` | `{o}` |" for m, p, o in rows] + [""]
    out += ["## 網頁動作", "", ", ".join(f"`{a}`" for a in actions), ""]
    return "\n".join(out)


def main() -> int:
    """Write or check the inventory.

    Returns:
        Exit code (0 ok, 1 out of date in --check mode).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 when the file is out of date")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "src"))
    logging.disable(logging.WARNING)
    text = render()
    if args.check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != text:
            print(f"{TARGET.relative_to(ROOT)} is out of date: run scripts/feature_inventory.py")
            return 1
        print("feature inventory up to date")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

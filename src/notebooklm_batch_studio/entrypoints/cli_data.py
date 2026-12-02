"""CLI: `data-export` and `data-import` — move all study data between installations (SPEC-036 R4)."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from notebooklm_batch_studio.adapters.db.migrate import known_revisions, upgrade_to_head
from notebooklm_batch_studio.adapters.private_dir import secure_tree
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.port_check import port_is_free
from notebooklm_batch_studio.services.data_import import import_all, preview_import
from notebooklm_batch_studio.services.data_transfer import ExportOptions, export_all, export_folder

logger = logging.getLogger(__name__)


def add_data_subparsers(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register `data-export` and `data-import`.

    Args:
        subparsers: The CLI's subparser collection.
    """
    exp = subparsers.add_parser("data-export", help="把全部學習資料匯出成一個檔案（搬到新電腦或新版本）")
    exp.add_argument("--to", help="目的資料夾（預設 DATA_DIR/exports）")
    exp.add_argument("--with-deleted", action="store_true", help="也包含 deleted/")
    exp.add_argument("--with-logs", action="store_true", help="也包含 logs/")
    exp.add_argument(
        "--with-sign-in", action="store_true", help="也包含登入資料（含 Google 工作階段，檔案請自行保管）"
    )
    imp = subparsers.add_parser("data-import", help="把匯出檔匯入這個全新的安裝（必須還沒有課程）")
    imp.add_argument("--from", dest="source", required=True, help="studio-export-*.tar.gz")
    imp.add_argument("--yes", action="store_true", help="不再詢問（腳本用）")


def _print_preview(preview: dict[str, object]) -> None:
    """Print what an import would bring.

    Args:
        preview: Result of preview_import.
    """
    size = int(str(preview["bytes"])) / 1_000_000
    print(f"匯出檔：{preview['archive']}")
    print(f"  來源版本 {preview['program_version']}，建立於 {preview['created_at']}")
    print(f"  {preview['courses']} 門課、{preview['files']} 個檔案、{size:.0f} MB")
    print(f"  資料會放到：{preview['target_data_dir']}")
    for reason in preview["reasons"]:  # type: ignore[attr-defined]
        print(f"  ❌ {reason}")


def handle_data_cli(config: AppConfig, args: argparse.Namespace) -> int:
    """Run data-export or data-import.

    Args:
        config: Application configuration.
        args: Parsed arguments.

    Returns:
        Exit code.
    """
    if args.command == "data-export":
        opts = ExportOptions(args.with_deleted, args.with_logs, args.with_sign_in)
        dest = Path(args.to).expanduser() if args.to else export_folder(config)
        try:
            result = export_all(config, dest, opts)
        except ValueError as exc:
            print(f"❌ {exc}")
            return 1
        size = int(result["bytes"]) / 1_000_000
        print(f"✅ 已匯出 {result['files']} 個檔案（{size:.0f} MB）：{result['path']}")
        if opts.include_sign_in:
            print("⚠️ 這個檔案含登入資料，請不要分享或放到雲端。")
        return 0
    return _import(config, Path(args.source).expanduser(), args.yes)


def _import(config: AppConfig, archive: Path, yes: bool) -> int:
    """Preview, confirm and import.

    Args:
        config: Application configuration.
        archive: Export file.
        yes: Skip the question.

    Returns:
        Exit code.
    """
    if not port_is_free(config.http_host, config.http_port):
        print("❌ 網頁伺服器還在執行，請先關閉它再匯入（或在網頁的「資料照護」匯入）")
        return 1
    try:
        preview = preview_import(config, archive, known_revisions())
        _print_preview(preview)
        if not preview["can_import"]:
            return 1
        if not yes and input("確定匯入嗎？輸入 yes 繼續：").strip().lower() != "yes":
            print("已取消")
            return 1
        result = import_all(config, archive, upgrade_to_head, known_revisions())
    except ValueError as exc:
        print(f"❌ {exc}")
        return 1
    secure_tree(config.notebooklm_home)
    check = result["check"]
    print(
        f"✅ 已匯入：{check['courses']} 門課、{check['lectures']} 講、{check['outputs']} 個產出"
        f"（缺 {check['outputs_missing']} 個），改寫 {result['paths_rewritten']} 個路徑"
    )
    return 0

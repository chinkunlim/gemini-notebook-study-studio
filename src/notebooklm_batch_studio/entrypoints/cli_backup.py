"""CLI: `backup-export`, `backup-restore` (SPEC-032 R24) and `db-restore` (SPEC-034 R6).

The password is typed at a hidden prompt; it is never accepted from the web page or an AI tool, so it
does not end up in browser history, MCP transcripts or logs.
"""

from __future__ import annotations

import argparse
import getpass
import logging
from pathlib import Path

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.services.backup_export import (
    ExportOptions,
    export_backup,
    restore_backup,
    restore_steps,
    verify_restored,
)
from notebooklm_batch_studio.services.db_restore import restore_database

logger = logging.getLogger(__name__)


def add_backup_subparsers(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the two backup commands.

    Args:
        subparsers: The CLI's subparser collection.
    """
    exp = subparsers.add_parser("backup-export", help="把資料庫加密備份到你選的資料夾（不寫入 iCloud）")
    exp.add_argument("--to", required=True, help="目的資料夾")
    exp.add_argument("--with-env", action="store_true", help="也放入 .env（含帳密，會一起加密）")
    exp.add_argument(
        "--with-notes", action="store_true", help="也放入每門課 03 Notes 的筆記與產出（不含講義 PDF）"
    )
    res = subparsers.add_parser("backup-restore", help="把加密備份解開到一個新的空資料夾")
    res.add_argument("--from", dest="source", required=True, help=".nbsbak 備份檔")
    res.add_argument("--to", required=True, help="新的空資料夾（不會覆寫現有資料）")
    rst = subparsers.add_parser("db-restore", help="用備份檔取代目前的資料庫（先自動保留目前的資料庫）")
    rst.add_argument(
        "--from", dest="source", required=True, help="備份的 app.db（例如 DATA_DIR/backups/db-<時間>/app.db）"
    )
    rst.add_argument("--yes", action="store_true", help="不再詢問（腳本用）")


def _db_restore(config: AppConfig, args: argparse.Namespace) -> int:
    """Restore the configured database from a backup file after a typed confirmation.

    Args:
        config: Application configuration.
        args: Parsed arguments (`source`, `yes`).

    Returns:
        Exit code.
    """
    db = Path(config.database_url.removeprefix("sqlite:///"))
    source = Path(args.source).expanduser()
    print(f"將用 {source}\n取代目前的資料庫 {db}")
    print(f"（目前的資料庫會先保留在 {config.backups_dir}）。請先關閉網頁伺服器與 MCP。")
    if not args.yes and input("確定要還原嗎？輸入 yes 繼續：").strip().lower() != "yes":
        print("已取消")
        return 1
    safety = restore_database(db, source, config.backups_dir)
    print(f"✅ 已還原。原本的資料庫保留在：{safety}" if safety else "✅ 已還原")
    return 0


def handle_backup_cli(config: AppConfig, args: argparse.Namespace) -> int:
    """Run backup-export or backup-restore.

    Args:
        config: Application configuration.
        args: Parsed arguments.

    Returns:
        Exit code.
    """
    try:
        if args.command == "db-restore":
            return _db_restore(config, args)
        if args.command == "backup-export":
            password = getpass.getpass("設定備份密碼（至少 8 個字元）：")
            if password != getpass.getpass("再輸入一次："):
                print("❌ 兩次輸入的密碼不同")
                return 1
            out = export_backup(
                config,
                Path(args.to).expanduser(),
                password,
                ExportOptions(include_env=args.with_env, include_notes=args.with_notes),
            )
            print(f"✅ 已寫入加密備份：{out}（請記住密碼，忘記就無法還原）")
            return 0
        target = Path(args.to).expanduser()
        names = restore_backup(Path(args.source).expanduser(), getpass.getpass("備份密碼："), target)
        info = verify_restored(target)
        summary = f"資料庫檢查 {info['integrity']}，課程 {info['courses']} 門，筆記 {info['notes']} 個"
        print(f"✅ 已還原 {len(names)} 個檔案到 {target}（{summary}）")
        print("接回資料的步驟（程式不會自動覆寫）：")
        for line in restore_steps(target, config):
            print(f"  {line}")
        return 0
    except ValueError as exc:
        print(f"❌ {exc}")
        return 1

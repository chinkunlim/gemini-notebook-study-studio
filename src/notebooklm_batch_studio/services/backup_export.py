"""Password-encrypted backup to a folder the user chooses (SPEC-032 R24).

`backup-export --to <folder>` writes `notebooklm-studio-<time>.nbsbak`: the database (SQLite backup API,
so WAL writes are included) and, on request, `.env` and the generated notes in every course's
`03 Notes` (SPEC-033 R8; lecture PDFs are originals and stay out), packed as tar.gz and encrypted with a
key derived from the password (scrypt + Fernet / AES). Without the password the file cannot be read;
`backup-restore` unpacks it into a new folder and never overwrites live data. iCloud Drive folders are
refused: the program does not read or write iCloud (user rule) — copy the file there yourself if you want.
"""

from __future__ import annotations

import base64
import io
import logging
import os
import sqlite3
import tarfile
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.config.study_layout import CategoryRole
from notebooklm_batch_studio.domain.exceptions import InvalidInputError

logger = logging.getLogger(__name__)

MAGIC = b"NBSBAK1\n"
ICLOUD_MARK = "Mobile Documents"


def _key(password: str, salt: bytes) -> bytes:
    """Derive the Fernet key from a password.

    Args:
        password: User password.
        salt: Random salt stored in the file.

    Returns:
        URL-safe base64 key.
    """
    raw = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode("utf-8"))
    return base64.urlsafe_b64encode(raw)


def _sqlite_path(config: AppConfig) -> Path:
    """The configured SQLite file.

    Args:
        config: Application configuration.

    Returns:
        Database path.

    Raises:
        InvalidInputError: When the database is not a SQLite file.
    """
    url = config.database_url
    if not url.startswith("sqlite:///"):
        raise InvalidInputError("只能備份 SQLite 資料庫")
    return Path(url.removeprefix("sqlite:///"))


def notes_folders(config: AppConfig) -> list[Path]:
    """Every course's notes folder (`03 Notes`) under the study root.

    Args:
        config: Application configuration.

    Returns:
        Existing notes folders, sorted.
    """
    root = config.study_root_dir
    if not root.is_dir():
        return []
    found: list[Path] = []
    for term in sorted(p for p in root.iterdir() if p.is_dir()):
        for course in sorted(p for p in term.iterdir() if p.is_dir()):
            found += config.study_layout.category_dirs(course, CategoryRole.NOTES)
    return found


def _add_notes(tar: tarfile.TarFile, config: AppConfig) -> int:
    """Pack every notes folder as `notes/<term>/<course>/<03 Notes>/...`.

    Args:
        tar: Open archive.
        config: Application configuration.

    Returns:
        Number of files added.
    """
    count = 0
    root = config.study_root_dir
    for folder in notes_folders(config):
        for f in sorted(folder.rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                tar.add(f, arcname=f"notes/{f.relative_to(root).as_posix()}")
                count += 1
    return count


@dataclass(frozen=True)
class ExportOptions:
    """What goes into a backup besides the database.

    Attributes:
        include_env: Also include the project `.env` (contains secrets; encrypted with the rest).
        include_notes: Also include every course's `03 Notes` files (generated notes and outputs).
    """

    include_env: bool = False
    include_notes: bool = False


def _check_export(config: AppConfig, dest_dir: Path, password: str) -> Path:
    """Refuse short passwords, iCloud folders and a missing database.

    Args:
        config: Application configuration.
        dest_dir: Target folder.
        password: Password.

    Returns:
        The database file.

    Raises:
        InvalidInputError: When a rule is broken.
    """
    if len(password) < 8:
        raise InvalidInputError("密碼至少要 8 個字元")
    if ICLOUD_MARK in str(dest_dir.resolve()):
        raise InvalidInputError("程式不寫入 iCloud：請選其他資料夾，之後再自行複製到 iCloud")
    db = _sqlite_path(config)
    if not db.is_file():
        raise InvalidInputError(f"找不到資料庫：{db}")
    return db


def _pack(config: AppConfig, db: Path, opts: ExportOptions) -> tuple[bytes, int]:
    """tar.gz of the database copy, optional `.env` and optional notes.

    Args:
        config: Application configuration.
        db: Database file (copied with the SQLite backup API, so WAL writes are included).
        opts: What else to include.

    Returns:
        (archive bytes, number of note files).
    """
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(fileobj=buf, mode="w:gz") as tar:
        copy = Path(tmp) / "app.db"
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as src, sqlite3.connect(copy) as dst:
            src.backup(dst)
        tar.add(copy, arcname="db/app.db")
        env = Path(__file__).resolve().parents[3] / ".env"
        if opts.include_env and env.is_file():
            tar.add(env, arcname=".env")
        notes = _add_notes(tar, config) if opts.include_notes else 0
    return buf.getvalue(), notes


def export_backup(
    config: AppConfig, dest_dir: Path, password: str, opts: ExportOptions | None = None
) -> Path:
    """Write an encrypted backup file into `dest_dir`.

    Args:
        config: Application configuration.
        dest_dir: Folder chosen by the user (not iCloud).
        password: At least 8 characters.
        opts: What to include besides the database (default: database only).

    Returns:
        Path of the written file.

    Raises:
        InvalidInputError: Short password, iCloud folder, or missing database.
    """
    opts = opts or ExportOptions()
    db = _check_export(config, dest_dir, password)
    archive, notes = _pack(config, db, opts)
    salt = os.urandom(16)
    token = Fernet(_key(password, salt)).encrypt(archive)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"notebooklm-studio-{datetime.now():%Y%m%d-%H%M%S}.nbsbak"
    out.write_bytes(MAGIC + salt + token)
    os.chmod(out, 0o600)
    logger.info(
        "Encrypted backup written path=%s bytes=%d env=%s notes=%d",
        out,
        out.stat().st_size,
        opts.include_env,
        notes,
    )
    return out


def restore_backup(backup: Path, password: str, out_dir: Path) -> list[str]:
    """Decrypt a backup into a new folder (never into the live data folder).

    Args:
        backup: `.nbsbak` file.
        password: Password used for the export.
        out_dir: Empty or new folder.

    Returns:
        Names of the restored files.

    Raises:
        InvalidInputError: Not a backup file, wrong password, or a non-empty target folder.
    """
    data = backup.read_bytes()
    if not data.startswith(MAGIC):
        raise InvalidInputError("不是學習工作室的備份檔")
    salt, token = data[len(MAGIC) : len(MAGIC) + 16], data[len(MAGIC) + 16 :]
    try:
        plain = Fernet(_key(password, salt)).decrypt(token)
    except InvalidToken as exc:
        raise InvalidInputError("密碼不正確，或備份檔已損壞") from exc
    if out_dir.exists() and any(out_dir.iterdir()):
        raise InvalidInputError("還原目的地必須是空資料夾，避免覆寫現有資料")
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(plain), mode="r:gz") as tar:
        tar.extractall(out_dir, filter="data")
        names = tar.getnames()
    logger.info("Backup restored into %s files=%d", out_dir, len(names))
    return names


def verify_restored(out_dir: Path) -> dict[str, int | str]:
    """Check that a restored database opens and passes SQLite's integrity check.

    Args:
        out_dir: Folder a backup was restored into.

    Returns:
        `{"integrity": "ok", "courses": n, "notes": n}`.

    Raises:
        InvalidInputError: When the database is missing or damaged.
    """
    db = out_dir / "db" / "app.db"
    if not db.is_file():
        raise InvalidInputError("還原的資料夾裡沒有 db/app.db")
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as con:
        check = con.execute("PRAGMA integrity_check").fetchone()[0]
        has_courses = con.execute("SELECT 1 FROM sqlite_master WHERE name='courses'").fetchone()
        courses = con.execute("SELECT COUNT(*) FROM courses").fetchone()[0] if has_courses else 0
    if check != "ok":
        raise InvalidInputError(f"還原的資料庫檢查失敗：{check}")
    notes = (
        sum(1 for f in (out_dir / "notes").rglob("*") if f.is_file()) if (out_dir / "notes").is_dir() else 0
    )
    return {"integrity": "ok", "courses": int(courses), "notes": notes}


def restore_steps(out_dir: Path, config: AppConfig) -> list[str]:
    """What to do by hand to switch to the restored data (nothing is overwritten automatically).

    Args:
        out_dir: Folder a backup was restored into.
        config: Current configuration.

    Returns:
        Numbered steps.
    """
    db = _sqlite_path(config)
    return [
        "1. 停止網頁伺服器與 MCP（關掉「Gemini Notebook 學習工作室」或 Ctrl+C）。",
        "2. 放回資料庫（會先自動保留目前的資料庫；不要直接複製檔案，WAL 會讓複製無效）：",
        f'   uv run notebooklm-batch-studio db-restore --from "{out_dir / "db" / "app.db"}"',
        f"3. 確認 {db.parent} 底下的資料庫已更新（課程數量與預期相同）。",
        f"4. （有筆記時）把 {out_dir / 'notes'} 底下的資料夾複製回 {config.study_root_dir}，"
        "同名檔案先比對再覆蓋。",
        f"5. （有 .env 時）比對 {out_dir / '.env'} 與專案的 .env，只補回缺少的設定。",
        "6. 重新啟動，執行 `uv run notebooklm-batch-studio db-check` 確認資料庫正常。",
    ]

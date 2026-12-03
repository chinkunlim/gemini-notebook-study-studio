"""Export all study data to one file, and preview such a file before importing it (SPEC-036 R1, R2).

An export (`studio-export-<time>.tar.gz`) holds:

- `manifest.json`: format, program version, database migration revision, the source DATA_DIR, creation
  time, sections, and the SHA-256 and size of every file;
- `db/app.db`: the database, copied with SQLite's backup API (WAL writes included);
- `data/<folder>/...`: study, scratch, fonts, output, input, needs_review and state (browser sign-in
  profiles left out); optionally deleted/ and logs/;
- `signin/`: only when asked — the Gemini Notebook sign-in folder and browser profiles (Google session).

The file stays on this computer (mode 600); iCloud folders are refused (user rule). Import lives in
`services/data_import.py`.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import sqlite3
import tarfile
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import InvalidInputError

logger = logging.getLogger(__name__)

FORMAT = "nbs-export/1"
ICLOUD_MARK = "Mobile Documents"
CORE_FOLDERS = ("study", "scratch", "fonts", "output", "input", "needs_review", "state")
OPTIONAL_FOLDERS = {"deleted": "include_deleted", "logs": "include_logs"}
SIGN_IN_PROFILES = ("gemini_profile", "literature_browser_profile")


@dataclass(frozen=True)
class ExportOptions:
    """What goes into an export besides the database and core folders.

    Attributes:
        include_deleted: Also `deleted/` (items waiting to be purged).
        include_logs: Also `logs/`.
        include_sign_in: Also the sign-in folder and browser profiles (contains Google sessions).
    """

    include_deleted: bool = False
    include_logs: bool = False
    include_sign_in: bool = False


def program_version() -> str:
    """Installed program version.

    Returns:
        Version string, or "unknown".
    """
    try:
        return version("notebooklm-batch-studio")
    except PackageNotFoundError:
        return "unknown"


def sqlite_file(config: AppConfig) -> Path:
    """The configured SQLite database file.

    Args:
        config: Application configuration.

    Returns:
        Database path.

    Raises:
        InvalidInputError: When the database is not a SQLite file.
    """
    if not config.database_url.startswith("sqlite:///"):
        raise InvalidInputError("只能匯出 SQLite 資料庫")
    return Path(config.database_url.removeprefix("sqlite:///"))


def _sha256(path: Path) -> str:
    """SHA-256 of a file, read in chunks.

    Args:
        path: File.

    Returns:
        Hex digest.
    """
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_sign_in_profile(rel: Path) -> bool:
    """Whether a path under state/ belongs to a browser sign-in profile.

    Args:
        rel: Path relative to DATA_DIR.

    Returns:
        True for browser profile folders.
    """
    return len(rel.parts) >= 2 and rel.parts[0] == "state" and rel.parts[1] in SIGN_IN_PROFILES


def export_files(config: AppConfig, opts: ExportOptions) -> Iterator[tuple[Path, str]]:
    """Files to export with their archive names.

    Args:
        config: Application configuration.
        opts: Optional sections.

    Yields:
        (file on disk, name inside the archive).
    """
    folders = [*CORE_FOLDERS, *(f for f, flag in OPTIONAL_FOLDERS.items() if getattr(opts, flag))]
    root = config.data_dir
    for folder in folders:
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            rel = path.relative_to(root)
            if path.is_file() and not path.is_symlink() and not _is_sign_in_profile(rel):
                yield path, f"data/{rel.as_posix()}"
    if opts.include_sign_in:
        for name in SIGN_IN_PROFILES:
            yield from _tree(root / "state" / name, f"data/state/{name}")
        yield from _tree(config.notebooklm_home, "signin/notebooklm_home")


def _tree(base: Path, prefix: str) -> Iterator[tuple[Path, str]]:
    """Every regular file under `base`.

    Args:
        base: Folder (missing folders give nothing).
        prefix: Archive prefix.

    Yields:
        (file, archive name).
    """
    if base.is_dir():
        for path in sorted(base.rglob("*")):
            if path.is_file() and not path.is_symlink():
                yield path, f"{prefix}/{path.relative_to(base).as_posix()}"


def _database_snapshot(config: AppConfig, tmp: Path) -> tuple[Path, str]:
    """Copy the database with the backup API and read its migration revision.

    Args:
        config: Application configuration.
        tmp: Scratch folder.

    Returns:
        (copy, revision).

    Raises:
        InvalidInputError: When there is no database.
    """
    db = sqlite_file(config)
    if not db.is_file():
        raise InvalidInputError(f"找不到資料庫：{db}")
    copy = tmp / "app.db"
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as src, sqlite3.connect(copy) as dst:
        src.backup(dst)
    with sqlite3.connect(copy) as con:
        row = con.execute("SELECT version_num FROM alembic_version").fetchone()
    return copy, str(row[0]) if row else ""


def _add_json(tar: tarfile.TarFile, name: str, data: dict[str, Any]) -> None:
    """Add a JSON document to the archive.

    Args:
        tar: Open archive.
        name: Archive name.
        data: Content.
    """
    raw = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    info = tarfile.TarInfo(name)
    info.size = len(raw)
    info.mtime = int(datetime.now(UTC).timestamp())
    tar.addfile(info, io.BytesIO(raw))


def _manifest(
    config: AppConfig, revision: str, opts: ExportOptions, files: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """The manifest of an export.

    Args:
        config: Application configuration.
        revision: Database migration revision.
        opts: Optional sections.
        files: Archive name -> sha256 and size.

    Returns:
        Manifest dictionary.
    """
    return {
        "format": FORMAT,
        "program_version": program_version(),
        "db_revision": revision,
        "source_data_dir": str(config.data_dir.resolve()),
        "created_at": datetime.now(UTC).isoformat(),
        "sections": {
            "deleted": opts.include_deleted,
            "logs": opts.include_logs,
            "sign_in": opts.include_sign_in,
        },
        "files": files,
    }


def export_all(config: AppConfig, dest_dir: Path, opts: ExportOptions | None = None) -> dict[str, Any]:
    """Write `studio-export-<time>.tar.gz` into `dest_dir`.

    Args:
        config: Application configuration.
        dest_dir: Folder chosen by the user (not iCloud).
        opts: Optional sections.

    Returns:
        `{"path", "files", "bytes", "sections"}`.

    Raises:
        InvalidInputError: iCloud folder or missing database.
    """
    opts = opts or ExportOptions()
    if ICLOUD_MARK in str(dest_dir.expanduser().resolve()):
        raise InvalidInputError("程式不寫入 iCloud：請選其他資料夾，之後再自行複製")
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"studio-export-{datetime.now():%Y%m%d-%H%M%S}.tar.gz"
    logger.info("Data export started dest=%s sign_in=%s", out, opts.include_sign_in)
    files: dict[str, dict[str, Any]] = {}
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(out, "w:gz") as tar:
        db_copy, revision = _database_snapshot(config, Path(tmp))
        for path, name in [(db_copy, "db/app.db"), *export_files(config, opts)]:
            files[name] = {"sha256": _sha256(path), "size": path.stat().st_size}
            tar.add(path, arcname=name, recursive=False)
        manifest = _manifest(config, revision, opts, files)
        _add_json(tar, "manifest.json", manifest)
    os.chmod(out, 0o600)
    total = sum(f["size"] for f in files.values())
    logger.info("Data export finished path=%s files=%d bytes=%d", out, len(files), total)
    return {"path": str(out), "files": len(files), "bytes": total, "sections": manifest["sections"]}


def read_manifest(archive: Path) -> dict[str, Any]:
    """Read the manifest of an export.

    Args:
        archive: Export file.

    Returns:
        Manifest.

    Raises:
        InvalidInputError: When the file is not an export of this program.
    """
    if not archive.is_file():
        raise InvalidInputError(f"找不到匯出檔：{archive}")
    try:
        with tarfile.open(archive, "r:gz") as tar:
            member = tar.extractfile("manifest.json")
            data = json.loads(member.read().decode("utf-8")) if member else {}
    except (tarfile.TarError, KeyError, json.JSONDecodeError, OSError) as exc:
        raise InvalidInputError("不是學習工作室的匯出檔") from exc
    if data.get("format") != FORMAT:
        raise InvalidInputError(f"匯出檔格式不支援：{data.get('format')}")
    return data


def course_count(db: Path) -> int:
    """Courses in a SQLite database (0 when the table does not exist).

    Args:
        db: Database file.

    Returns:
        Number of courses.
    """
    if not db.is_file():
        return 0
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as con:
        has = con.execute("SELECT 1 FROM sqlite_master WHERE name='courses'").fetchone()
        return int(con.execute("SELECT COUNT(*) FROM courses").fetchone()[0]) if has else 0


EXPORT_NAME = "studio-export-*.tar.gz"


def export_folder(config: AppConfig) -> Path:
    """Where the web page and MCP write exports.

    Args:
        config: Application configuration.

    Returns:
        `DATA_DIR/exports`.
    """
    return config.exports_dir


def candidate_roots(config: AppConfig, home: Path | None = None) -> list[Path]:
    """Folders searched for export files to import (the page lets you pick one; no typing paths).

    Args:
        config: Application configuration.
        home: Home folder (tests pass a temporary one).

    Returns:
        Existing folders: DATA_DIR/exports, ~/Downloads, ~/Desktop.
    """
    base = home or Path.home()
    roots = [export_folder(config), base / "Downloads", base / "Desktop"]
    return [r for r in roots if r.is_dir()]


def export_candidates(config: AppConfig, home: Path | None = None) -> list[dict[str, Any]]:
    """Export files found in the candidate folders, newest first.

    Args:
        config: Application configuration.
        home: Home folder (tests pass a temporary one).

    Returns:
        `[{"name", "path", "bytes", "modified"}]`.
    """
    found: dict[str, Path] = {}
    for root in candidate_roots(config, home):
        for path in root.glob(EXPORT_NAME):
            found[str(path.resolve())] = path
    rows = [
        {
            "name": p.name,
            "path": str(p.resolve()),
            "folder": str(p.parent),
            "bytes": p.stat().st_size,
            "modified": datetime.fromtimestamp(p.stat().st_mtime, UTC).isoformat(),
        }
        for p in found.values()
    ]
    return sorted(rows, key=lambda r: str(r["modified"]), reverse=True)


def resolve_candidate(config: AppConfig, path: str, home: Path | None = None) -> Path:
    """Accept only an export file that the candidate list offers (HTTP / MCP input check).

    Args:
        config: Application configuration.
        path: Path sent by the page or an AI tool.
        home: Home folder (tests pass a temporary one).

    Returns:
        The resolved export file.

    Raises:
        InvalidInputError: For any other path.
    """
    wanted = str(Path(path).expanduser().resolve())
    for row in export_candidates(config, home):
        if row["path"] == wanted:
            return Path(wanted)
    raise InvalidInputError("只能匯入清單中的匯出檔（資料夾 exports、下載項目或桌面）")


EXPORT_KEEP_DAYS = 30


def retire_old_exports(
    config: AppConfig, days: int = EXPORT_KEEP_DAYS, now: float | None = None
) -> list[str]:
    """Move exports older than `days` from DATA_DIR/exports to deleted/exports (weekly check).

    Exports are full copies of the study data (sometimes with sign-in), so they should not pile up;
    they are moved, never deleted, and the 90-day clean-up of deleted/ asks before removing them.

    Args:
        config: Application configuration.
        days: Age limit.
        now: Current time as a timestamp (tests pass one).

    Returns:
        Names of the moved files.
    """
    folder = export_folder(config)
    if not folder.is_dir():
        return []
    limit = (now if now is not None else datetime.now(UTC).timestamp()) - days * 86400
    target = config.deleted_dir / "exports"
    moved = []
    for path in sorted(folder.glob(EXPORT_NAME)):
        if path.stat().st_mtime < limit:
            target.mkdir(parents=True, exist_ok=True)
            path.rename(target / path.name)
            moved.append(path.name)
    if moved:
        logger.info("Moved %d old exports to %s", len(moved), target)
    return moved

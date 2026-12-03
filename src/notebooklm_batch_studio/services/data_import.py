"""Import an export (`studio-export-*.tar.gz`) into a new installation (SPEC-036 R2, R3).

Only a new installation (no courses yet) can receive an import, so nothing existing is merged or lost.
Every file is checked against the SHA-256 in the manifest before anything is written. The database is
put in place with SQLite's backup API (the current one is kept in `backups/` first), migrated to this
program's newest revision, and every stored path that pointed at the old DATA_DIR is rewritten to this
installation's DATA_DIR — in all text columns and in `state/*.json`.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import sqlite3
import tarfile
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.domain.exceptions import ConflictError, InvalidInputError
from notebooklm_batch_studio.services.data_transfer import course_count, read_manifest, sqlite_file
from notebooklm_batch_studio.services.db_restore import restore_database

logger = logging.getLogger(__name__)

TEXT_TYPES = ("CHAR", "TEXT", "CLOB", "JSON", "")


def _archived_course_count(archive: Path) -> int:
    """Courses inside the exported database.

    Args:
        archive: Export file.

    Returns:
        Course count.
    """
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(archive, "r:gz") as tar:
        tar.extract("db/app.db", tmp, filter="data")
        return course_count(Path(tmp) / "db" / "app.db")


def preview_import(config: AppConfig, archive: Path, known_revisions: set[str]) -> dict[str, Any]:
    """Describe an export and whether it can be imported here.

    Args:
        config: Application configuration of the receiving installation.
        archive: Export file.
        known_revisions: Migration revisions this program knows.

    Returns:
        Summary with `can_import` and `reasons`.
    """
    manifest = read_manifest(archive)
    files = manifest.get("files", {})
    target_courses = course_count(sqlite_file(config))
    compatible = manifest.get("db_revision") in known_revisions
    reasons = []
    if not compatible:
        reasons.append("匯出檔來自較新的程式版本，請先更新這個安裝再匯入")
    if target_courses:
        reasons.append(f"這個安裝已經有 {target_courses} 門課，只能匯入到全新的安裝")
    return {
        "archive": str(archive),
        "program_version": manifest.get("program_version"),
        "db_revision": manifest.get("db_revision"),
        "created_at": manifest.get("created_at"),
        "source_data_dir": manifest.get("source_data_dir"),
        "target_data_dir": str(config.data_dir.resolve()),
        "sections": manifest.get("sections", {}),
        "files": len(files),
        "bytes": sum(int(f.get("size", 0)) for f in files.values()),
        "courses": _archived_course_count(archive),
        "target_courses": target_courses,
        "compatible": compatible,
        "can_import": not reasons,
        "reasons": reasons,
    }


def _check_members(tar: tarfile.TarFile, files: dict[str, Any], free_bytes: int) -> list[tarfile.TarInfo]:
    """Check every archive entry against the manifest before anything is unpacked.

    Only regular files listed in the manifest, with exactly the listed size, are accepted (plus the
    manifest itself); links, devices, unlisted names and oversized content are refused. This stops
    path tricks and decompression bombs before they touch the disk.

    Args:
        tar: Open archive.
        files: Manifest file table.
        free_bytes: Free space where the files will be unpacked.

    Returns:
        The entries to unpack.

    Raises:
        InvalidInputError: For an entry that is not a listed regular file of the listed size, or when the
            content does not fit on the disk.
    """
    members = []
    for member in tar.getmembers():
        if member.name == "manifest.json" or member.isdir():
            continue
        listed = files.get(member.name)
        if not member.isfile() or listed is None or int(listed.get("size", -1)) != member.size:
            raise InvalidInputError(f"匯出檔含有不允許的項目：{member.name}")
        members.append(member)
    total = sum(m.size for m in members)
    if total * 2 > free_bytes:  # staged copy + final copy
        raise InvalidInputError(f"磁碟空間不足：需要約 {total * 2 // 1_000_000} MB")
    return members


def _sha256_file(path: Path) -> str:
    """SHA-256 of a file, read in chunks (no whole-file loads).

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


def _extract_verified(archive: Path, files: dict[str, Any], dest: Path) -> None:
    """Check the entries, unpack the listed files, and compare each SHA-256 with the manifest.

    Args:
        archive: Export file.
        files: Manifest file table.
        dest: Staging folder.

    Raises:
        InvalidInputError: When an entry is not allowed, a file is missing, or content differs.
    """
    try:
        with tarfile.open(archive, "r:gz") as tar:
            members = _check_members(tar, files, shutil.disk_usage(dest).free)
            tar.extractall(dest, members=members, filter="data")
    except (tarfile.TarError, OSError) as exc:
        raise InvalidInputError(f"匯出檔無法安全解開：{exc}") from exc
    for name, meta in files.items():
        path = dest / name
        if not path.is_file():
            raise InvalidInputError(f"匯出檔缺少檔案：{name}")
        if _sha256_file(path) != meta.get("sha256"):
            raise InvalidInputError(f"匯出檔已損壞或被修改：{name}")


def _copy_tree(src: Path, dest: Path) -> tuple[int, int]:
    """Copy files without replacing ones that already exist.

    Args:
        src: Staged folder.
        dest: Target folder.

    Returns:
        (copied, kept because they already existed).
    """
    copied = kept = 0
    if not src.is_dir():
        return 0, 0
    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        target = dest / path.relative_to(src)
        if target.exists():
            kept += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
    return copied, kept


def _old_prefixes(manifest: dict[str, Any]) -> list[str]:
    """Spellings of the source DATA_DIR to replace (as written and with symlinks resolved).

    Args:
        manifest: Export manifest.

    Returns:
        Prefixes, longest first.
    """
    source = str(manifest.get("source_data_dir", "")).rstrip("/")
    variants = {source}
    if source.startswith("/private/"):
        variants.add(source.removeprefix("/private"))
    elif source.startswith(("/var/", "/tmp/")):  # nosec B108 - text prefixes, no file is created
        variants.add("/private" + source)
    return sorted((v for v in variants if v), key=len, reverse=True)


def rewrite_paths(db: Path, state_dir: Path, old: list[str], new: str) -> int:
    """Replace the old DATA_DIR in every text column and in `state/*.json`.

    Args:
        db: Database file.
        state_dir: This installation's `state/` folder.
        old: Old prefixes.
        new: New DATA_DIR.

    Returns:
        Number of database values changed.
    """
    with sqlite3.connect(db) as con:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        changed = sum(_rewrite_table(con, table, old, new) for table in tables)
    _rewrite_state(state_dir, old, new)
    return changed


def _ident(name: str) -> str:
    """Quote an SQL identifier taken from an imported database (doubles embedded quotes).

    Args:
        name: Table or column name.

    Returns:
        Safely quoted identifier.
    """
    return '"' + str(name).replace('"', '""') + '"'


def _rewrite_table(con: sqlite3.Connection, table: str, old: list[str], new: str) -> int:
    """Replace the old prefixes in every text column of one table.

    Args:
        con: Open connection.
        table: Table name (from sqlite_master).
        old: Old prefixes.
        new: New DATA_DIR.

    Returns:
        Number of values changed.
    """
    changed = 0
    t = _ident(table)
    cols = [c[1] for c in con.execute(f"PRAGMA table_info({t})") if _is_text(c[2])]  # nosec B608
    for col, prefix in ((_ident(c), p) for c in cols for p in old):
        sql = f"UPDATE {t} SET {col} = replace({col}, ?, ?) WHERE instr({col}, ?) > 0"  # nosec B608
        changed += con.execute(sql, (prefix, new, prefix)).rowcount
    return changed


def _rewrite_state(state_dir: Path, old: list[str], new: str) -> None:
    """Replace the old prefixes in `state/*.json`.

    Args:
        state_dir: This installation's `state/` folder.
        old: Old prefixes.
        new: New DATA_DIR.
    """
    for path in state_dir.glob("*.json") if state_dir.is_dir() else []:
        text = path.read_text(encoding="utf-8")
        updated = text
        for prefix in old:
            updated = updated.replace(prefix, new)
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def _is_text(sql_type: str) -> bool:
    """Whether a declared SQLite type stores text.

    Args:
        sql_type: Declared type.

    Returns:
        True for text-like columns.
    """
    upper = str(sql_type).upper()
    return any(t in upper for t in TEXT_TYPES if t) or upper == ""


def _count(con: sqlite3.Connection, table: str) -> int:
    """Rows in a table.

    Args:
        con: Open connection.
        table: Table name (from this module, never user input).

    Returns:
        Row count.
    """
    return int(con.execute(f"SELECT COUNT(*) FROM {_ident(table)}").fetchone()[0])  # nosec B608


def _check(db: Path) -> dict[str, Any]:
    """Integrity, row counts and whether recorded output files exist.

    Args:
        db: Database file.

    Returns:
        `{"integrity", "courses", "lectures", "outputs", "outputs_missing"}`.
    """
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as con:
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        outputs = [r[0] for r in con.execute("SELECT output_file FROM artifact_jobs WHERE output_file <> ''")]
        missing = sum(1 for o in outputs if o and not Path(o).exists())
        return {
            "integrity": integrity,
            "courses": _count(con, "courses"),
            "lectures": _count(con, "lectures"),
            "outputs": len(outputs),
            "outputs_missing": missing,
        }


def _unpack_into(
    config: AppConfig, archive: Path, manifest: dict[str, Any]
) -> tuple[int, int, int, Path | None]:
    """Verify and unpack an export into this installation, then put its database in place.

    Args:
        config: Application configuration of the receiving installation.
        archive: Export file.
        manifest: Its manifest.

    Returns:
        (files copied, files kept because they existed, sign-in files, safety copy of the old database).
    """
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        _extract_verified(archive, manifest.get("files", {}), stage)
        copied, kept = _copy_tree(stage / "data", config.data_dir)
        signin = _copy_tree(stage / "signin" / "notebooklm_home", config.notebooklm_home)[0]
        safety = restore_database(sqlite_file(config), stage / "db" / "app.db", config.backups_dir)
    return copied, kept, signin, safety


def import_all(
    config: AppConfig, archive: Path, migrate: Callable[[str], None], known_revisions: set[str]
) -> dict[str, Any]:
    """Import an export into this new installation (stop the queue and other writers first).

    Args:
        config: Application configuration of the receiving installation.
        archive: Export file.
        migrate: Runs the migrations on a database URL (adapters/db/migrate.upgrade_to_head).
        known_revisions: Migration revisions this program knows.

    Returns:
        Summary: files copied and kept, paths rewritten, and the post-import check.

    Raises:
        ConflictError: When this installation already has courses or the export is too new.
        InvalidInputError: When the export is damaged.
    """
    preview = preview_import(config, archive, known_revisions)
    if not preview["can_import"]:
        reasons = "；".join(preview["reasons"])
        raise ConflictError(f"無法匯入：{reasons}")
    manifest = read_manifest(archive)
    logger.info("Data import started archive=%s files=%d", archive, preview["files"])
    copied, kept, signin, safety = _unpack_into(config, archive, manifest)
    migrate(config.database_url)
    db = sqlite_file(config)
    new = str(config.data_dir.resolve())
    rewritten = rewrite_paths(db, config.state_dir, _old_prefixes(manifest), new)
    result = {
        "copied": copied,
        "kept_existing": kept,
        "sign_in_files": signin,
        "paths_rewritten": rewritten,
        "previous_database": str(safety) if safety else None,
        "check": _check(db),
    }
    logger.info("Data import finished %s", result)
    return result

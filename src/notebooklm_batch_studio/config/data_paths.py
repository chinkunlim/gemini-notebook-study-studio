"""Maintenance folders inside `DATA_DIR` (diagnostics, recoverable deletions, DB backups) for AppConfig."""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROJECT_FILE_WINS = ("DATA_DIR",)
DEFAULT_DATA_DIR = "../../projects-data/gemini-notebook-study-studio"
DEFAULT_NOTEBOOKLM_HOME = "~/.config/gemini-notebook-study-studio"
# `[project] name` in .agents/project.toml: API keys and tokens live in ~/.config/<name>/secrets.env
# (the template's secrets decision; `agentctl secrets move` writes there, Refs: ISSUE-123).
CREDENTIALS_NAME = "notebooklm-batch-studio"
SECRETS_FILE = "secrets.env"


def resolve_data_dir(raw: str) -> Path:
    """Turn a `DATA_DIR` value into an absolute path.

    Args:
        raw: Value from `.env`; relative paths are relative to the project folder, `~` is expanded.

    Returns:
        The absolute data folder.
    """
    path = Path(raw.strip()).expanduser()
    return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()


def default_data_dir() -> Path:
    """Data folder for a config built without one: `DATA_DIR` from the environment, else the default.

    Returns:
        Absolute data folder.
    """
    return resolve_data_dir(os.environ.get("DATA_DIR", DEFAULT_DATA_DIR))


def default_notebooklm_home() -> Path:
    """Sign-in folder for a config built without one: `NOTEBOOKLM_HOME`, else the user's config folder.

    Returns:
        Sign-in folder.
    """
    return Path(os.environ.get("NOTEBOOKLM_HOME", DEFAULT_NOTEBOOKLM_HOME)).expanduser()


def load_dotenv_file(path: Path) -> None:
    """Load `KEY=value` lines from a `.env` file.

    Variables that are already set win (so `LOG_LEVEL=DEBUG uv run ...` works), except the keys in
    `PROJECT_FILE_WINS`, where the project's own `.env` always wins.

    Args:
        path: The `.env` file (missing files are ignored).
    """
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip("\"'")
            if key in PROJECT_FILE_WINS and value:
                os.environ[key] = value
            else:
                os.environ.setdefault(key, value)


def credentials_dir() -> Path:
    """Folder for API keys, tokens and passwords, outside the project (RULE-CORE-005).

    Returns:
        `~/.config/notebooklm-batch-studio`.
    """
    return Path.home() / ".config" / CREDENTIALS_NAME


def _tighten(path: Path, mode: int) -> None:
    """Remove group / other permission bits from an existing file or folder.

    Args:
        path: File or folder (ignored when missing).
        mode: Wanted permission bits (600 for files, 700 for folders).
    """
    if path.exists() and path.stat().st_mode & 0o077:
        try:
            os.chmod(path, mode)
            logger.info("Tightened permissions of %s to %o", path.name, mode)
        except OSError as exc:
            logger.warning("Could not tighten permissions of %s: %s", path.name, exc)


def load_local_env_files(project_root: Path) -> None:
    """Load the project `.env`, then `~/.config/<project>/secrets.env`, tightening their permissions.

    Secrets moved out of `.env` by `agentctl secrets move` are still found. `.env` and
    `secrets.env` become 600 and the credential folder 700 on every start; a missing credential
    folder is not created.

    Args:
        project_root: Project folder holding `.env`.
    """
    env_file = project_root / ".env"
    creds = credentials_dir()
    secrets_file = creds / SECRETS_FILE
    for path, mode in ((env_file, 0o600), (creds, 0o700), (secrets_file, 0o600)):
        _tighten(path, mode)
    load_dotenv_file(env_file)
    load_dotenv_file(secrets_file)


class MaintenancePaths:
    """Path helper for maintenance folders inside `DATA_DIR` (composed by `AppConfig`)."""

    def __init__(self, data_dir: Path, database_url: str = "") -> None:
        """Initialize maintenance paths for a data directory and database URL.

        Args:
            data_dir: Root `DATA_DIR` path.
            database_url: SQLAlchemy database URL.
        """
        self.data_dir = data_dir
        self.database_url = database_url

    @property
    def diagnostics_reports_dir(self) -> Path:
        """Directory inside `DATA_DIR` for diagnostic JSON reports such as consolidation plans.

        Returns:
            `<data_dir>/diagnostics`.
        """
        return self.data_dir / "diagnostics"

    @property
    def deleted_dir(self) -> Path:
        """Recoverable trash folder for deleted course legacy artifacts and pruned backups.

        Returns:
            `<data_dir>/deleted`.
        """
        return self.data_dir / "deleted"

    def private_files(self) -> list[Path]:
        """Files readable by the owner only: the project `.env` and the SQLite database files.

        Returns:
            Paths (some may not exist).
        """
        files = [Path(__file__).resolve().parents[3] / ".env"]
        url = str(self.database_url)
        if url.startswith("sqlite:///"):
            db = Path(url.removeprefix("sqlite:///"))
            files += [db, db.with_name(db.name + "-wal"), db.with_name(db.name + "-shm")]
        return files

    @property
    def exports_dir(self) -> Path:
        """Full data exports written by the web page and MCP (SPEC-036).

        Returns:
            `<data_dir>/exports`.
        """
        return self.data_dir / "exports"

    @property
    def backups_dir(self) -> Path:
        """Database backups written by `scripts/update.sh` before migrating (Refs: SPEC-017).

        Returns:
            `<data_dir>/backups`.
        """
        return self.data_dir / "backups"

    @property
    def note_schedule_path(self) -> Path:
        """Background Gemini note schedule written by `NoteScheduler` (Refs: SPEC-020).

        Returns:
            `<data_dir>/state/note_schedule.json`.
        """
        return self.data_dir / "state" / "note_schedule.json"

    @property
    def notebooklm_chrome_profile_dir(self) -> Path:
        """Own Chrome profile used to sign in to Gemini Notebook in real Chrome (Refs: SPEC-022).

        Returns:
            `<data_dir>/state/notebooklm_chrome_profile`.
        """
        return self.data_dir / "state" / "notebooklm_chrome_profile"

    @property
    def study_alerts_path(self) -> Path:
        """Keys of study/ alerts already sent as macOS notifications (Refs: SPEC-029).

        Returns:
            `<data_dir>/state/notified.json`.
        """
        return self.data_dir / "state" / "notified.json"

    @property
    def obsidian_sync_manifest_path(self) -> Path:
        """Hashes of the notes last copied to Obsidian, to spot edits made in the vault (ISSUE-118).

        Returns:
            `<data_dir>/state/obsidian_sync_manifest.json`.
        """
        return self.data_dir / "state" / "obsidian_sync_manifest.json"

"""Run Alembic migrations for a given database (used by data import, SPEC-036 R3)."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

from notebooklm_batch_studio.config.env_settings import environment_with

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[4]


def head_revision() -> str:
    """The newest migration this program knows.

    Returns:
        Alembic revision id.
    """
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(Config(str(PROJECT_ROOT / "alembic.ini")))
    return str(script.get_current_head())


def known_revisions() -> set[str]:
    """Every migration revision this program knows.

    Returns:
        Revision ids.
    """
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(Config(str(PROJECT_ROOT / "alembic.ini")))
    return {str(rev.revision) for rev in script.walk_revisions()}


def upgrade_to_head(database_url: str) -> None:
    """Run `alembic upgrade head` against `database_url`.

    Args:
        database_url: Target database URL.

    Raises:
        RuntimeError: When the migration fails.
    """
    env = environment_with(DATABASE_URL=database_url)
    done = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise RuntimeError(f"資料庫遷移失敗：{(done.stderr or done.stdout)[-500:]}")
    logger.info("Database migrated to head url=%s", database_url.split("@")[-1])

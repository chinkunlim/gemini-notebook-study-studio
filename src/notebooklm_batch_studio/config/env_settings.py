"""Read environment variables into AppConfig keyword arguments: core paths and HTTP settings (SPEC-030 R8)."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _csv(value: str) -> tuple[str, ...]:
    """Split a comma-separated setting.

    Args:
        value: Raw text such as `a, b`.

    Returns:
        The non-empty, stripped items.
    """
    return tuple(item.strip() for item in value.split(",") if item.strip())


def _flag(value: str) -> bool:
    """Interpret an environment flag.

    Args:
        value: Raw text such as `1`, `true`, `yes`.

    Returns:
        True for 1 / true / yes / on (case-insensitive).
    """
    return value.strip().lower() in ("1", "true", "yes", "on")


def read_env(name: str, default: str = "") -> str:
    """Read one stripped environment variable.

    Args:
        name: Variable name.
        default: Value when the variable is unset.

    Returns:
        The stripped value.
    """
    return os.environ.get(name, default).strip()


def http_settings() -> dict[str, Any]:
    """Collect HTTP server settings from the environment.

    Returns:
        Keyword arguments for the HTTP fields of `AppConfig`.

    Raises:
        ValueError: When `HTTP_PORT` is not an integer.
    """
    return {
        "http_host": read_env("HTTP_HOST", "127.0.0.1"),
        "http_port": int(read_env("HTTP_PORT", "8768")),
        "http_allowed_hosts": _csv(read_env("HTTP_ALLOWED_HOSTS", "127.0.0.1, localhost")),
        # Required from non-local host names such as Tailscale when set (SPEC-031 R20); never logged
        "http_api_token": read_env("HTTP_API_TOKEN", ""),
        "http_login_username": read_env("HTTP_LOGIN_USERNAME", ""),
        "http_login_password": read_env("HTTP_LOGIN_PASSWORD", ""),
        "mcp_toolset": read_env("MCP_TOOLSET", "full"),  # SPEC-032 R20: full | study
        "http_allowed_origins": _csv(
            read_env("HTTP_ALLOWED_ORIGINS", "http://127.0.0.1:8768, http://127.0.0.1:8080")
        ),
    }


def core_settings(data_dir: Path) -> dict[str, Any]:
    """Collect runtime, logging, Ollama, and database settings.

    Args:
        data_dir: Resolved data folder (used for the default SQLite path).

    Returns:
        Keyword arguments for the core fields of `AppConfig`.

    Raises:
        ValueError: When `API_TIMEOUT_SECONDS` is not an integer.
    """
    return {
        "app_env": read_env("APP_ENV", "development"),
        "log_level": read_env("LOG_LEVEL", "INFO").upper(),
        "log_to_file": _flag(read_env("LOG_TO_FILE", "true")),
        "timeout_seconds": int(read_env("API_TIMEOUT_SECONDS", "15")),
        "ollama_base_url": read_env("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
        "ollama_model": read_env("OLLAMA_MODEL", "gemma4:latest"),
        "database_url": read_env("DATABASE_URL") or f"sqlite:///{data_dir / 'db' / 'app.db'}",
        "auto_start_queue": _flag(read_env("AUTO_START_QUEUE", "true")),
        "notify_on_complete": _flag(read_env("NOTIFY_ON_COMPLETE", "true")),
        "watch_in_web": _flag(read_env("WATCH_IN_WEB", "true")),
    }


def environment_with(**overrides: str) -> dict[str, str]:
    """A copy of this process's environment with some variables replaced (for child processes).

    Args:
        **overrides: Variables to set, e.g. `DATABASE_URL="sqlite:///..."`.

    Returns:
        Environment mapping.
    """
    return {**os.environ, **overrides}

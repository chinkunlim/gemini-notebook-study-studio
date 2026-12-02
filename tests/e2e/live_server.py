"""Start the real web app on a free 127.0.0.1 port for browser tests (SPEC-033 R7).

Shared by the end-to-end tests: picks a port, builds an isolated AppConfig on a temp folder, runs
uvicorn in a daemon thread and stops it afterwards. Nothing touches the real DATA_DIR.
"""

from __future__ import annotations

import logging
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import uvicorn

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app

logger = logging.getLogger(__name__)


def free_port() -> int:
    """Pick a free local port.

    Returns:
        Port number.
    """
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def isolated_config(root: Path, port: int) -> AppConfig:
    """Configuration whose data, database and sign-in folders all live under `root`.

    Args:
        root: Temporary folder.
        port: HTTP port.

    Returns:
        AppConfig with the queue not started automatically.
    """
    data = root / "data"
    cfg = AppConfig(
        app_env="test",
        log_to_file=False,
        data_dir=data,
        database_url=f"sqlite:///{data / 'db' / 'app.db'}",
        notebooklm_home=root / "nlm",
        http_allowed_hosts=("127.0.0.1", "localhost"),
        http_port=port,
    )
    cfg.ensure_data_dirs()
    Base.metadata.create_all(create_db_engine(cfg.database_url))
    return cfg


@dataclass
class LiveServer:
    """A running uvicorn server."""

    server: uvicorn.Server
    thread: threading.Thread
    port: int

    @property
    def url(self) -> str:
        """Base URL.

        Returns:
            `http://127.0.0.1:<port>`.
        """
        return f"http://127.0.0.1:{self.port}"

    def stop(self) -> None:
        """Ask uvicorn to exit and wait for the thread."""
        self.server.should_exit = True
        self.thread.join(timeout=10)


def start(cfg: AppConfig, **app_kwargs: Any) -> LiveServer:
    """Run the app for `cfg` until `stop()`.

    Args:
        cfg: Isolated configuration (its `http_port` is used).
        **app_kwargs: Extra arguments for `create_app` (e.g. a prepared service).

    Returns:
        The running server.
    """
    config = uvicorn.Config(
        create_app(config=cfg, **app_kwargs), host="127.0.0.1", port=cfg.http_port, log_level="warning"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 20
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.1)
    return LiveServer(server, thread, cfg.http_port)

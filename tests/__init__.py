"""Test package: isolates every test run from the user's real data, sign-in and network (SPEC-034 R1).

Loaded before any test because the test command imports tests as this package
(`python -m unittest discover -s tests -t .`). It:

- points `DATA_DIR` and `NOTEBOOKLM_HOME` at a temporary folder (removed at exit), so a config built
  without explicit paths never reaches the real data folder or the real Gemini Notebook sign-in;
- stops `load_config()` from reading the project `.env` (whose DATA_DIR would otherwise win);
- refuses connections to anything but this machine. Set `NBS_ALLOW_NETWORK=1` to lift that for a
  deliberate manual check.
"""

# TEST ISOLATION GUARD (RULE-SEC-005): temporary DATA_DIR, no project .env, local network only.

from __future__ import annotations

import atexit
import logging
import os
import shutil
import socket
import tempfile
from typing import Any

logger = logging.getLogger(__name__)

LOCAL_ADDRESSES = frozenset({"127.0.0.1", "::1", "localhost", "0.0.0.0"})


def _isolate_paths() -> str:
    """Point DATA_DIR and NOTEBOOKLM_HOME at a fresh temporary folder.

    Returns:
        The temporary root.
    """
    root = tempfile.mkdtemp(prefix="nbs-tests-")
    atexit.register(shutil.rmtree, root, True)
    os.environ["DATA_DIR"] = os.path.join(root, "data")
    os.environ["NOTEBOOKLM_HOME"] = os.path.join(root, "notebooklm")
    os.environ["NBS_TESTING"] = "1"
    return root


def _skip_project_env() -> None:
    """Make `load_config()` ignore the project `.env` and the real `secrets.env` during tests."""
    from notebooklm_batch_studio.config import settings

    settings.load_dotenv_file = lambda path: None
    settings.load_local_env_files = lambda root: None  # .env and ~/.config/<project>/secrets.env


def _block_network() -> None:
    """Refuse socket connections to non-local addresses."""
    if os.environ.get("NBS_ALLOW_NETWORK") == "1":
        return
    original = socket.socket.connect

    def guarded(self: socket.socket, address: Any) -> Any:
        """Connect only to this machine.

        Args:
            self: Socket.
            address: Target address.

        Returns:
            Result of the real connect.

        Raises:
            OSError: For any non-local address.
        """
        if isinstance(address, tuple) and str(address[0]) not in LOCAL_ADDRESSES:
            raise OSError(f"tests must not reach the network (tried {address[0]}:{address[1]}); use a fake")
        return original(self, address)

    socket.socket.connect = guarded  # type: ignore[method-assign, assignment]


_isolate_paths()
_skip_project_env()
_block_network()

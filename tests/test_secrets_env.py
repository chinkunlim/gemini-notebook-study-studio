"""API tokens and passwords live in ~/.config/<project>/secrets.env, not the project .env (Refs: ISSUE-123).

The framework's `agentctl secrets move` moves `HTTP_API_TOKEN` / `HTTP_LOGIN_PASSWORD` out of `.env`;
the config layer must then still find them, or remote sign-in stops working. Temporary folders only:
the real `.env` and the real credential folder are never read or changed (test isolation guard).
"""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from notebooklm_batch_studio.config import data_paths, settings

_KEYS = ("HTTP_API_TOKEN", "HTTP_LOGIN_PASSWORD", "HTTP_LOGIN_USERNAME")


class SecretsEnvTest(unittest.TestCase):
    """`load_local_env_files` reads `.env` then `secrets.env` and tightens permissions."""

    def setUp(self) -> None:
        """Create a temporary project folder and credential folder; clear the keys under test."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.creds = Path(tmp.name) / "config" / "notebooklm-batch-studio"
        self.root.mkdir()
        self.creds.mkdir(parents=True)
        saved = {k: os.environ.pop(k) for k in _KEYS if k in os.environ}

        def _restore() -> None:
            """Put the environment back as it was before the test."""
            for key in _KEYS:
                os.environ.pop(key, None)
            os.environ.update(saved)

        self.addCleanup(_restore)

    def _load(self) -> settings.AppConfig:
        """Run the real loader against the temporary folders and build the config.

        Returns:
            The loaded AppConfig.
        """
        with (
            mock.patch.object(data_paths, "credentials_dir", return_value=self.creds),
            mock.patch.object(settings, "load_local_env_files", data_paths.load_local_env_files),
            mock.patch.object(settings, "PROJECT_ROOT", self.root),
        ):
            return settings.load_config()

    def test_secrets_moved_out_of_dotenv_are_still_read(self) -> None:
        """A token that exists only in secrets.env reaches the config."""
        (self.root / ".env").write_text("LOG_LEVEL=INFO\n", encoding="utf-8")
        (self.creds / "secrets.env").write_text("HTTP_API_TOKEN=tok-from-secrets\n", encoding="utf-8")
        cfg = self._load()
        self.assertEqual(cfg.http_api_token, "tok-from-secrets")

    def test_missing_secrets_file_is_fine(self) -> None:
        """Without secrets.env the values in .env are used as before."""
        (self.root / ".env").write_text("HTTP_API_TOKEN=tok-from-dotenv\n", encoding="utf-8")
        self.assertEqual(self._load().http_api_token, "tok-from-dotenv")

    def test_permissions_are_tightened(self) -> None:
        """`.env` and `secrets.env` become 600 and the credential folder 700."""
        env_file, secrets_file = self.root / ".env", self.creds / "secrets.env"
        env_file.write_text("A=1\n", encoding="utf-8")
        secrets_file.write_text("HTTP_API_TOKEN=x\n", encoding="utf-8")
        for path, mode in ((env_file, 0o644), (secrets_file, 0o644), (self.creds, 0o755)):
            os.chmod(path, mode)
        self._load()
        self.assertEqual(stat.S_IMODE(env_file.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(secrets_file.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.creds.stat().st_mode), 0o700)

    def test_credential_folder_is_not_created(self) -> None:
        """A missing credential folder is left alone (nothing is written to the home folder)."""
        self.creds.rmdir()
        (self.root / ".env").write_text("A=1\n", encoding="utf-8")
        self._load()
        self.assertFalse(self.creds.exists())

    def test_folder_follows_the_project_name(self) -> None:
        """The folder is ~/.config/<[project] name>, matching `agentctl secrets move`."""
        self.assertEqual(data_paths.credentials_dir().name, "notebooklm-batch-studio")
        self.assertEqual(data_paths.credentials_dir().parent, Path.home() / ".config")


if __name__ == "__main__":
    unittest.main()

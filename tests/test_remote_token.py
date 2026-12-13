"""SPEC-031 R20 / S9: with HTTP_API_TOKEN set, requests addressed to a non-local host name (e.g.
Tailscale) need the token; local requests do not.
SPEC-033 R9 / S8 / S9: each device gets its own session (the cookie never holds the token), devices are
revoked one by one, and ten wrong tokens answer 429."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from notebooklm_batch_studio.adapters.db.base import Base
from notebooklm_batch_studio.adapters.db.session import create_db_engine
from notebooklm_batch_studio.config.settings import AppConfig
from notebooklm_batch_studio.entrypoints.api import create_app

logger = logging.getLogger(__name__)

REMOTE = "mac.tail1234.ts.net"


class RemoteTokenTest(unittest.TestCase):
    """SPEC-031 S9."""

    def _client(self, token: str, login_username: str = "", login_password: str = "") -> TestClient:
        """App with a token and the Tailscale host allowed.

        Args:
            token: HTTP_API_TOKEN value ("" = off).
            login_username: Optional remote login username.
            login_password: Optional remote login password.

        Returns:
            Test client.
        """
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = Path(tmp.name) / "data"
        cfg = AppConfig(
            app_env="test",
            log_to_file=False,
            data_dir=data,
            database_url=f"sqlite:///{data / 'db' / 'app.db'}",
            http_allowed_hosts=("127.0.0.1", "localhost", "testserver", REMOTE),
            http_api_token=token,
            http_login_username=login_username,
            http_login_password=login_password,
        )
        cfg.db_dir.mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(create_db_engine(cfg.database_url))
        return TestClient(create_app(config=cfg), follow_redirects=False)

    def test_remote_needs_token_local_does_not(self) -> None:
        """Remote without token is 401; local works; Bearer works."""
        client = self._client("s3cret-token")
        self.assertEqual(client.get("/api/status", headers={"host": REMOTE}).status_code, 401)
        self.assertEqual(client.get("/api/status", headers={"host": "127.0.0.1:8768"}).status_code, 200)
        ok = client.get("/api/status", headers={"host": REMOTE, "authorization": "Bearer s3cret-token"})
        self.assertEqual(ok.status_code, 200)
        bad = client.get("/api/status", headers={"host": REMOTE, "authorization": "Bearer nope"})
        self.assertEqual(bad.status_code, 401)

    def _sign_in(self, client: TestClient, ua: str = "iPhone Safari/605") -> str:
        """Open the page once with ?token= and return the device session.

        Args:
            client: Test client.
            ua: User-Agent of the device.

        Returns:
            Session cookie value.
        """
        res = client.get("/?token=s3cret-token", headers={"host": REMOTE, "user-agent": ua})
        self.assertEqual(res.status_code, 303)
        self.assertNotIn("token", res.headers["location"])
        self.assertIn("httponly", res.headers["set-cookie"].lower())
        return str(res.cookies.get("nbs_session"))

    def test_query_token_sets_device_session_without_the_token(self) -> None:
        """SPEC-033 S8: ?token= gives a random device session; the token itself is never in a cookie."""
        client = self._client("s3cret-token")
        session = self._sign_in(client)
        self.assertNotIn("s3cret-token", session)
        page = client.get("/api/status", headers={"host": REMOTE, "cookie": f"nbs_session={session}"})
        self.assertEqual(page.status_code, 200)

    def test_revoke_one_device_leaves_the_other(self) -> None:
        """SPEC-033 S8: revoking the phone makes it 401; the tablet keeps working."""
        client = self._client("s3cret-token")
        phone = self._sign_in(client, "Mozilla (iPhone) Safari/605")
        tablet = self._sign_in(client, "Mozilla (iPad) Safari/605")
        devices = client.get("/api/remote-devices").json()["devices"]
        self.assertEqual(sorted(d["label"] for d in devices), ["iPad · Safari", "iPhone · Safari"])
        phone_id = next(d["id"] for d in devices if d["label"].startswith("iPhone"))
        self.assertEqual(client.delete(f"/api/remote-devices/{phone_id}").status_code, 200)
        self.assertEqual(client.delete(f"/api/remote-devices/{phone_id}").status_code, 404)
        get = lambda s: client.get("/api/status", headers={"host": REMOTE, "cookie": f"nbs_session={s}"})  # noqa: E731
        self.assertEqual(get(phone).status_code, 401)
        self.assertEqual(get(tablet).status_code, 200)

    def test_legacy_token_cookie_is_upgraded(self) -> None:
        """A device with the old token cookie keeps working and receives its own session instead."""
        client = self._client("s3cret-token")
        res = client.get("/api/status", headers={"host": REMOTE, "cookie": "nbs_token=s3cret-token"})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.cookies.get("nbs_session"))
        self.assertEqual(client.get("/api/remote-devices").json()["active"], 1)

    def test_ten_wrong_tokens_answer_429(self) -> None:
        """SPEC-033 S9: the eleventh try after ten wrong tokens is 429, even with the right token."""
        client = self._client("s3cret-token")
        for _ in range(10):
            self.assertEqual(client.get("/?token=wrong", headers={"host": REMOTE}).status_code, 401)
        self.assertEqual(client.get("/?token=wrong", headers={"host": REMOTE}).status_code, 429)
        self.assertEqual(client.get("/?token=s3cret-token", headers={"host": REMOTE}).status_code, 429)
        self.assertEqual(client.get("/api/status", headers={"host": "127.0.0.1"}).status_code, 200)

    def test_cookie_secure_only_over_https(self) -> None:
        """SPEC-032 R19: plain http gets a cookie without Secure; https (or a forwarded https) gets Secure."""
        client = self._client("s3cret-token")
        plain = client.get("/?token=s3cret-token", headers={"host": REMOTE})
        self.assertNotIn("secure", plain.headers["set-cookie"].lower())
        proxied = client.get("/?token=s3cret-token", headers={"host": REMOTE, "x-forwarded-proto": "https"})
        self.assertIn("secure", proxied.headers["set-cookie"].lower())

    def test_no_token_configured_keeps_old_behaviour(self) -> None:
        """Without a token remote hosts that are allowed still work (unchanged)."""
        client = self._client("")
        self.assertEqual(client.get("/api/status", headers={"host": REMOTE}).status_code, 200)

    def test_revoked_cookie_does_not_trigger_429_and_is_cleared(self) -> None:
        """@spec SPEC-039 S1: repeated requests with a revoked nbs_session stay 401 and clear cookie."""
        client = self._client("s3cret-token")
        session = self._sign_in(client, "Mozilla (iPhone) Safari/605")
        dev_id = client.get("/api/remote-devices").json()["devices"][0]["id"]
        self.assertEqual(client.delete(f"/api/remote-devices/{dev_id}").status_code, 200)
        for _ in range(15):
            res = client.get("/api/status", headers={"host": REMOTE, "cookie": f"nbs_session={session}"})
            self.assertEqual(res.status_code, 401)
            self.assertIn("nbs_session=", res.headers.get("set-cookie", "").lower())
        reauth = client.get("/?token=s3cret-token", headers={"host": REMOTE})
        self.assertEqual(reauth.status_code, 303)

    def test_browser_html_gets_login_page_and_post_signs_in(self) -> None:
        """@spec SPEC-039 S2: browser GET / gets 401 HTML login form; POST /_auth/login signs in."""
        client = self._client("s3cret-token")
        page = client.get("/", headers={"host": REMOTE, "accept": "text/html,application/xhtml+xml"})
        self.assertEqual(page.status_code, 401)
        self.assertIn("text/html", page.headers.get("content-type", ""))
        self.assertIn('action="/_auth/login"', page.text)
        self.assertIn("/_auth/login.css", page.text)
        css = client.get("/_auth/login.css", headers={"host": REMOTE})
        self.assertEqual(css.status_code, 200)
        self.assertIn("text/css", css.headers.get("content-type", ""))

        bad = client.post(
            "/_auth/login",
            headers={"host": REMOTE, "accept": "text/html"},
            data={"token": "wrong", "next": "/?tab=notes"},
        )
        self.assertEqual(bad.status_code, 401)
        self.assertIn("Token 不正確", bad.text)

        good = client.post(
            "/_auth/login",
            headers={"host": REMOTE, "accept": "text/html", "user-agent": "Mozilla (iPhone) Safari/605"},
            data={"token": "s3cret-token", "next": "/?tab=notes"},
        )
        self.assertEqual(good.status_code, 303)
        self.assertEqual(good.headers["location"], "/?tab=notes")
        self.assertIn("nbs_session=", good.headers.get("set-cookie", "").lower())

    def test_username_password_login_form_and_auth(self) -> None:
        """@spec SPEC-039 S3: when username/password are configured, browser uses them to sign in."""
        client = self._client("s3cret-token", login_username="alice", login_password="pass123")
        page = client.get("/", headers={"host": REMOTE, "accept": "text/html"})
        self.assertEqual(page.status_code, 401)
        self.assertIn('name="username"', page.text)
        self.assertIn('name="password"', page.text)

        bad = client.post(
            "/_auth/login",
            headers={"host": REMOTE, "accept": "text/html"},
            data={"username": "alice", "password": "wrong", "next": "/"},
        )
        self.assertEqual(bad.status_code, 401)
        self.assertIn("帳號或密碼不正確", bad.text)

        good = client.post(
            "/_auth/login",
            headers={"host": REMOTE, "accept": "text/html", "user-agent": "Mozilla (iPhone) Safari/605"},
            data={"username": "alice", "password": "pass123", "next": "/"},
        )
        self.assertEqual(good.status_code, 303)
        self.assertIn("nbs_session=", good.headers.get("set-cookie", "").lower())


class DeviceExpiryTest(unittest.TestCase):
    """SPEC-034 S5: unused sessions expire; old records are purged."""

    def test_idle_session_expires_and_old_records_are_purged(self) -> None:
        """31 days unused gives no device; revoked for 91 days is removed, a fresh one stays."""
        from datetime import timedelta

        from notebooklm_batch_studio.adapters.db.base import utc_now
        from notebooklm_batch_studio.adapters.db.remote_device_repository import RemoteDeviceRepository
        from notebooklm_batch_studio.adapters.db.session import make_session_factory

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        engine = create_db_engine(f"sqlite:///{Path(tmp.name) / 'a.db'}")
        Base.metadata.create_all(engine)
        repo = RemoteDeviceRepository(make_session_factory(engine))
        old_id, old_raw = repo.create("iPhone · Safari")
        _, fresh_raw = repo.create("iPad · Safari")
        now = utc_now()
        self.assertEqual(repo.active_id(old_raw, now=now), old_id)
        self.assertIsNone(repo.active_id(old_raw, now=now + timedelta(days=31)))
        repo.revoke(old_id)
        self.assertEqual(repo.purge(now=now + timedelta(days=30)), 0)
        self.assertEqual(repo.purge(now=now + timedelta(days=91)), 1)
        self.assertEqual([d["label"] for d in repo.list()], ["iPad · Safari"])
        self.assertIsNotNone(repo.active_id(fresh_raw))


if __name__ == "__main__":
    unittest.main()

"""ADR-020 (plan C): learning sites use only notebooklm-py's public surface.

The Studio listing request is defined here (own RPC id, params and row unwrapping, sent through the
public `client.raw.call`), and download cookies are read from storage_state.json by our own code,
so a notebooklm-py upgrade that renames private helpers cannot break learning sites.
"""

from __future__ import annotations

import asyncio
import json
import logging
import tempfile
import unittest
from pathlib import Path
from typing import Any

from notebooklm.rpc import RPCMethod

from notebooklm_batch_studio.adapters.notebooklm import learning_sites
from notebooklm_batch_studio.adapters.notebooklm.session_cookies import load_session_cookies
from notebooklm_batch_studio.adapters.notebooklm.studio_listing import (
    LIST_ARTIFACTS_RPC_ID,
    list_studio_rows,
    studio_list_params,
    unwrap_studio_rows,
)
from notebooklm_batch_studio.domain.exceptions import AuthExpiredError

logger = logging.getLogger(__name__)

ROW_A = ["id-a", "Site A", 10]
ROW_B = ["id-b", "Report", 2]


class _FakeRaw:
    """Public `client.raw` stand-in that records calls."""

    def __init__(self, result: Any) -> None:
        """Remember the scripted result.

        Args:
            result: Value returned by `call`.
        """
        self.result = result
        self.calls: list[tuple[Any, list[Any], dict[str, Any]]] = []

    async def call(self, method: Any, params: list[Any], **kwargs: Any) -> Any:
        """Record one raw call.

        Args:
            method: RPC method.
            params: Request params.
            **kwargs: Options.

        Returns:
            The scripted result.
        """
        self.calls.append((method, params, kwargs))
        return self.result


class _FakeClient:
    """Client with only the public `raw` attribute (no `artifacts._list_raw`)."""

    def __init__(self, result: Any) -> None:
        """Wrap a fake raw API.

        Args:
            result: Value the raw call returns.
        """
        self.raw = _FakeRaw(result)


class StudioListingTest(unittest.TestCase):
    """Own definition of the Studio listing request."""

    def test_params_skip_suggestions(self) -> None:
        """Same request shape the web app sends: real artifacts only."""
        self.assertEqual(
            studio_list_params("nb1"), [[2], "nb1", 'NOT artifact.status = "ARTIFACT_STATUS_SUGGESTED"']
        )

    def test_rpc_id_still_matches_installed_library(self) -> None:
        """Upgrade guard: our RPC id equals the library's LIST_ARTIFACTS id."""
        self.assertEqual(RPCMethod.LIST_ARTIFACTS.value, LIST_ARTIFACTS_RPC_ID)

    def test_unwrap_handles_wrapped_flat_and_empty(self) -> None:
        """`[[rows]]` and `[rows]` give the same rows; None and [] give []."""
        self.assertEqual(unwrap_studio_rows([[ROW_A, ROW_B]]), [ROW_A, ROW_B])
        self.assertEqual(unwrap_studio_rows([ROW_A, ROW_B]), [ROW_A, ROW_B])
        self.assertEqual(unwrap_studio_rows([[]]), [])
        self.assertEqual(unwrap_studio_rows(None), [])
        self.assertEqual(unwrap_studio_rows([]), [])

    def test_list_uses_public_raw_call(self) -> None:
        """The listing goes through `client.raw.call` with our params."""
        client = _FakeClient([[ROW_A, ROW_B]])
        rows = asyncio.run(list_studio_rows(client, "nb1"))
        self.assertEqual(rows, [ROW_A, ROW_B])
        method, params, kwargs = client.raw.calls[0]
        self.assertEqual(method.value, LIST_ARTIFACTS_RPC_ID)
        self.assertEqual(params, studio_list_params("nb1"))
        self.assertTrue(kwargs.get("allow_null"))

    def test_learning_sites_no_longer_use_private_helpers(self) -> None:
        """No `_list_raw` and no `notebooklm.auth` import left in the learning-site adapter."""
        src = Path(learning_sites.__file__).read_text(encoding="utf-8")
        self.assertNotIn("_list_raw", src)
        self.assertNotIn("notebooklm.auth", src)


class SessionCookiesTest(unittest.TestCase):
    """Own reader of the saved Google session for site downloads."""

    def setUp(self) -> None:
        """Write a storage_state.json like the one Chrome sign-in saves."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "storage_state.json"
        cookies = [
            {"name": "SID", "value": "s1", "domain": ".google.com", "path": "/"},
            {"name": "OSID", "value": "o1", "domain": "notebook.google.com", "path": "/"},
            {"name": "X", "value": "x", "domain": ".example.com", "path": "/"},
        ]
        self.path.write_text(json.dumps({"cookies": cookies, "origins": []}), encoding="utf-8")

    def test_google_cookies_keep_domain_and_path(self) -> None:
        """Google cookies are kept with their domain; other sites are dropped."""
        jar = load_session_cookies(self.path)
        self.assertEqual(jar.get("SID", domain=".google.com"), "s1")
        self.assertEqual(jar.get("OSID", domain="notebook.google.com"), "o1")
        self.assertIsNone(jar.get("X", domain=".example.com"))

    def test_missing_or_empty_session_means_sign_in_again(self) -> None:
        """No file, or no Google session cookie, is an expired sign-in."""
        with self.assertRaises(AuthExpiredError):
            load_session_cookies(Path(self.tmp.name) / "missing.json")
        self.path.write_text(json.dumps({"cookies": []}), encoding="utf-8")
        with self.assertRaises(AuthExpiredError):
            load_session_cookies(self.path)


if __name__ == "__main__":
    unittest.main()

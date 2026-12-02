"""Our own definition of the Gemini Notebook Studio listing request (ADR-020, plan C).

Learning sites need the raw Studio rows (type code 10, file name and URL in `row[24]`), which
notebooklm-py only offers through the private `artifacts._list_raw`. The request is defined here
instead: the RPC id, its params and the envelope unwrapping, sent through the library's public
`client.raw.call`. `tests/test_studio_listing.py` checks the RPC id still matches the installed
library, so an upgrade that changes it fails a test instead of breaking learning sites silently.
"""

from __future__ import annotations

import logging
from typing import Any

from notebooklm.rpc import RPCMethod

logger = logging.getLogger(__name__)

# batchexecute id of "list artifacts in a notebook" (notebooklm-py RPCMethod.LIST_ARTIFACTS)
LIST_ARTIFACTS_RPC_ID = "gArtLc"
# Studio also returns suggested (not yet generated) items; the web app filters them server-side
_SKIP_SUGGESTED = 'NOT artifact.status = "ARTIFACT_STATUS_SUGGESTED"'


def studio_list_params(notebook_id: str) -> list[Any]:
    """Build the params of the Studio listing request.

    Args:
        notebook_id: Notebook identifier.

    Returns:
        `[[2], notebook_id, filter]`, the shape the Gemini Notebook web app sends.
    """
    return [[2], notebook_id, _SKIP_SUGGESTED]


def unwrap_studio_rows(result: Any) -> list[Any]:
    """Return the Studio rows from a listing response.

    The response is either wrapped once (`[[row, row, ...]]`) or already flat (`[row, row, ...]`).

    Args:
        result: Decoded RPC result (may be None when the notebook has no artifacts).

    Returns:
        The rows as a flat list (empty when there are none).
    """
    if not isinstance(result, list) or not result:
        return []
    inner = result[0]
    if len(result) == 1 and isinstance(inner, list) and (not inner or isinstance(inner[0], list)):
        return list(inner)
    return list(result)


async def list_studio_rows(client: Any, notebook_id: str) -> list[Any]:
    """List the raw Studio rows of a notebook through the public `client.raw.call`.

    Args:
        client: Open notebooklm-py client.
        notebook_id: Notebook identifier.

    Returns:
        Raw Studio rows (any type, any status except suggested).
    """
    method = RPCMethod(LIST_ARTIFACTS_RPC_ID)
    result = await client.raw.call(method, studio_list_params(notebook_id), allow_null=True)
    rows = unwrap_studio_rows(result)
    logger.info("studio rows listed notebook=%s rows=%d", notebook_id, len(rows))
    return rows

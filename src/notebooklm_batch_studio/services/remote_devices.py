"""List and revoke remote device sessions (SPEC-033 R9), shared by HTTP, MCP and the web page."""

from __future__ import annotations

import logging
import re
from typing import Any, Protocol

from notebooklm_batch_studio.domain.exceptions import NotFoundError

logger = logging.getLogger(__name__)


class RemoteDeviceRepoProtocol(Protocol):
    """Storage the service needs."""

    def list(self) -> list[dict[str, Any]]:
        """All devices.

        Returns:
            Device dicts.
        """
        ...

    def revoke(self, device_id: str) -> bool:
        """Revoke one device.

        Args:
            device_id: Device id.

        Returns:
            True when revoked.
        """
        ...


def device_label(user_agent: str) -> str:
    """Short device description from a User-Agent header.

    Args:
        user_agent: Header value.

    Returns:
        e.g. "iPhone · Safari", or "未知裝置".
    """
    ua = user_agent or ""
    device = next((d for d in ("iPhone", "iPad", "Android", "Macintosh", "Windows", "Linux") if d in ua), "")
    device = "Mac" if device == "Macintosh" else device
    browser = next(
        (
            name
            for pat, name in (
                (r"Edg/", "Edge"),
                (r"CriOS|Chrome/", "Chrome"),
                (r"Firefox/", "Firefox"),
                (r"Safari/", "Safari"),
            )
            if re.search(pat, ua)
        ),
        "",
    )
    return " · ".join(x for x in (device, browser) if x) or "未知裝置"


class RemoteDeviceService:
    """Device list and revocation."""

    def __init__(self, repo: RemoteDeviceRepoProtocol) -> None:
        """Keep the repository.

        Args:
            repo: Device storage.
        """
        self.repo = repo

    def list_devices(self) -> dict[str, Any]:
        """Signed-in devices, active ones first.

        Returns:
            `{"devices": [...], "active": n}`.
        """
        devices = sorted(self.repo.list(), key=lambda d: d["revoked"])
        return {"devices": devices, "active": sum(1 for d in devices if not d["revoked"])}

    def revoke(self, device_id: str) -> dict[str, Any]:
        """Revoke one device; it needs `?token=` again to come back.

        Args:
            device_id: Device id.

        Returns:
            `{"revoked": id}`.

        Raises:
            NotFoundError: When no active device has this id.
        """
        if not self.repo.revoke(device_id):
            raise NotFoundError(f"找不到使用中的裝置：{device_id}")
        return {"revoked": device_id}

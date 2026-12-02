"""HTTP routes for remote device sessions (SPEC-033 R9): list and revoke signed-in phones and tablets."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Request

from notebooklm_batch_studio.adapters.db.remote_device_repository import RemoteDeviceRepository
from notebooklm_batch_studio.entrypoints.http_conventions import http_error
from notebooklm_batch_studio.services.remote_devices import RemoteDeviceService

logger = logging.getLogger(__name__)

remote_devices_router = APIRouter()


def _service(request: Request) -> RemoteDeviceService:
    """Device service on the app's database.

    Args:
        request: Incoming request.

    Returns:
        Service.
    """
    return RemoteDeviceService(RemoteDeviceRepository(request.app.state.session_factory))


@remote_devices_router.get("/api/remote-devices", tags=["Settings"], operation_id="list_remote_devices")
def list_remote_devices(request: Request) -> dict[str, Any]:
    """Devices that signed in with `?token=` (newest activity first).

    Args:
        request: Incoming request.

    Returns:
        `{"devices": [...], "active": n}`.
    """
    return _service(request).list_devices()


@remote_devices_router.delete(
    "/api/remote-devices/{device_id}", tags=["Settings"], operation_id="revoke_remote_device"
)
def revoke_remote_device(device_id: str, request: Request) -> dict[str, Any]:
    """Revoke one device; it must open the page with `?token=` again.

    Args:
        device_id: Device id from the list.
        request: Incoming request.

    Returns:
        `{"revoked": id}`.

    Raises:
        HTTPException: 404 for an unknown or already revoked device.
    """
    try:
        return _service(request).revoke(device_id)
    except ValueError as exc:
        raise http_error(exc, 404) from exc

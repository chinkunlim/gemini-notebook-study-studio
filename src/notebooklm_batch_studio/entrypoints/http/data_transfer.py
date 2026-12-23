"""HTTP routes for moving all study data between installations (SPEC-036 R4).

Exports are written to `DATA_DIR/exports/` and can be downloaded; imports accept only an export file
from the offered list (DATA_DIR/exports, ~/Downloads, ~/Desktop), so the page never asks for a typed path.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from notebooklm_batch_studio.adapters.db.migrate import known_revisions, upgrade_to_head
from notebooklm_batch_studio.adapters.private_dir import secure_tree
from notebooklm_batch_studio.domain.path_safety import PathSafetyError, safe_resolve_under
from notebooklm_batch_studio.entrypoints.http_conventions import http_error
from notebooklm_batch_studio.services.data_import import import_all, preview_import
from notebooklm_batch_studio.services.data_transfer import (
    ExportOptions,
    export_all,
    export_candidates,
    export_folder,
    resolve_candidate,
)

logger = logging.getLogger(__name__)

data_transfer_router = APIRouter()


class ExportRequest(BaseModel):
    """Optional sections of an export.

    Attributes:
        include_deleted: Also deleted/.
        include_logs: Also logs/.
        include_sign_in: Also sign-in folders (Google session; keep the file private).
    """

    include_deleted: bool = False
    include_logs: bool = False
    include_sign_in: bool = False


class ImportRequest(BaseModel):
    """Which export to import.

    Attributes:
        path: One of the files from GET /api/data/exports.
        confirm: Must be true.
    """

    path: str
    confirm: bool = False


@data_transfer_router.get("/api/data/exports", tags=["Maintenance"], operation_id="list_data_exports")
def list_data_exports(request: Request) -> dict[str, Any]:
    """Export files available to import or download.

    Args:
        request: Incoming request.

    Returns:
        `{"exports": [...], "folder": DATA_DIR/exports}`.
    """
    cfg = request.app.state.config
    return {"exports": export_candidates(cfg), "folder": str(export_folder(cfg))}


@data_transfer_router.post("/api/data/export", tags=["Maintenance"], operation_id="export_all_data")
def export_all_data(req: ExportRequest, request: Request) -> dict[str, Any]:
    """Export all study data into DATA_DIR/exports.

    Args:
        req: Optional sections.
        request: Incoming request.

    Returns:
        Path, file count, bytes and sections of the new export.
    """
    cfg = request.app.state.config
    try:
        return export_all(cfg, export_folder(cfg), ExportOptions(**req.model_dump()))
    except ValueError as exc:
        raise http_error(exc, 400) from exc


@data_transfer_router.get(
    "/api/data/exports/{name}/download", tags=["Maintenance"], operation_id="download_data_export"
)
def download_data_export(name: str, request: Request) -> FileResponse:
    """Download one export written by this installation.

    Args:
        name: File name in DATA_DIR/exports.
        request: Incoming request.

    Returns:
        The file.

    Raises:
        HTTPException: 404 for anything else.
    """
    folder = export_folder(request.app.state.config).resolve()
    try:
        path = safe_resolve_under(folder, name)
    except PathSafetyError as exc:
        raise HTTPException(status_code=404, detail="找不到這個匯出檔") from exc
    if path.parent != folder or not path.is_file() or not path.name.startswith("studio-export-"):
        raise HTTPException(status_code=404, detail="找不到這個匯出檔")
    return FileResponse(path, media_type="application/gzip", filename=path.name)


@data_transfer_router.get(
    "/api/data/import/preview", tags=["Maintenance"], operation_id="preview_data_import"
)
def preview_data_import(path: str, request: Request) -> dict[str, Any]:
    """Describe an export and whether this installation can receive it.

    Args:
        path: One of the files from GET /api/data/exports.
        request: Incoming request.

    Returns:
        Size, courses, versions, and `can_import` with reasons.
    """
    cfg = request.app.state.config
    try:
        return preview_import(cfg, resolve_candidate(cfg, path), known_revisions())
    except ValueError as exc:
        raise http_error(exc, 400) from exc


@data_transfer_router.post("/api/data/import", tags=["Maintenance"], operation_id="import_all_data")
def import_all_data(req: ImportRequest, request: Request) -> dict[str, Any]:
    """Import an export into this new installation (confirm required; the queue is paused first).

    Args:
        req: Export path and confirmation.
        request: Incoming request.

    Returns:
        Files copied, paths rewritten, and the post-import check.

    Raises:
        HTTPException: 400 without confirm or for a bad file; 409 when this installation has courses.
    """
    if not req.confirm:
        raise HTTPException(status_code=400, detail="匯入會寫入資料庫與資料夾，請帶 confirm=true")
    cfg = request.app.state.config
    try:
        archive = resolve_candidate(cfg, req.path)
        request.app.state.service.pause_queue()
        result = import_all(cfg, archive, upgrade_to_head, known_revisions())
    except ValueError as exc:
        raise http_error(exc, 400) from exc
    secure_tree(Path(cfg.notebooklm_home))
    return result

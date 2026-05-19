"""
API Router for the File Index Agent.

Endpoints:
  POST /api/v1/index/upload   – upload a zip archive, receive full JSON index
  POST /api/v1/index/path     – index a directory path already on disk
  GET  /api/v1/index/schema   – return the FileIndex JSON schema
"""

import json
import shutil
import tempfile
import zipfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse

from app.models import BackendIndex, FileIndex
from app.services.indexing_service import IndexingService
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


# ── /index/upload ─────────────────────────────────────────────────────────────

@router.post(
    "/index/upload",
    response_model=BackendIndex,
    summary="Upload a ZIP archive of source code",
    description=(
        "Upload a ZIP file containing backend source code. "
        "The agent recursively scans it and returns a structured JSON index."
    ),
)
async def index_from_upload(
    file: UploadFile = File(..., description="ZIP archive of the backend codebase"),
    pretty: bool = Query(False, description="Return indented JSON"),
):
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip archives are accepted.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        zip_path = Path(tmp_dir) / "upload.zip"
        extract_path = Path(tmp_dir) / "src"
        extract_path.mkdir()

        try:
            content = await file.read()
            zip_path.write_bytes(content)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to read upload: {exc}")

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(extract_path)
        except zipfile.BadZipFile:
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid ZIP archive.")

        index = await IndexingService(extract_path).run()

    # Optionally return pretty-printed JSON
    if pretty:
        return JSONResponse(content=json.loads(index.model_dump_json()))
    return index


# ── /index/path ───────────────────────────────────────────────────────────────

@router.post(
    "/index/path",
    response_model=BackendIndex,
    summary="Index a directory already on disk",
    description="Provide an absolute path to a directory on the server filesystem.",
)
async def index_from_path(
    directory: str = Query(..., description="Absolute path to the source directory"),
):
    root = Path(directory)
    if not root.exists() or not root.is_dir():
        raise HTTPException(status_code=404, detail=f"Directory not found: {directory}")

    index = await IndexingService(root).run()
    return index


# ── /index/schema ─────────────────────────────────────────────────────────────

@router.get(
    "/index/schema",
    summary="JSON Schema for FileIndex",
    description="Returns the JSON Schema for a single FileIndex entry.",
)
async def get_schema():
    return FileIndex.model_json_schema()

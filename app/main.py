"""
File Index Agent - Main FastAPI Application
Multi-agent AI debugging system: backend codebase indexer
"""

import os
import tempfile
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import index_router
from app.utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("File Index Agent starting up...")
    yield
    logger.info("File Index Agent shutting down.")


app = FastAPI(
    title="File Index Agent",
    description=(
        "Recursively scans backend source code and generates a structured JSON index. "
        "Supports JavaScript, TypeScript, Python, Java, and Go."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(index_router.router, prefix="/api/v1", tags=["indexing"])


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "agent": "file-index-agent", "version": "1.0.0"}

"""
Pydantic models for the File Index Agent output schema.
"""

from typing import Any, Optional
from pydantic import BaseModel, Field


class FileIndex(BaseModel):
    """Structured index entry for a single source file."""

    file: str = Field(..., description="Base filename")
    path: str = Field(..., description="Relative path from repo root")
    language: str = Field(..., description="Detected programming language")
    size_bytes: int = Field(0, description="File size in bytes")
    imports: list[str] = Field(default_factory=list, description="Import/require statements")
    classes: list[str] = Field(default_factory=list, description="Class definitions")
    functions: list[str] = Field(default_factory=list, description="Function/method names")
    exports: list[str] = Field(default_factory=list, description="Exported symbols")
    api_routes: list[dict[str, str]] = Field(
        default_factory=list,
        description="Detected API routes: [{method, path, handler}]",
    )
    dependencies: list[str] = Field(
        default_factory=list, description="External package dependencies"
    )
    parse_errors: list[str] = Field(
        default_factory=list, description="Non-fatal parse warnings"
    )


class IndexSummary(BaseModel):
    """Aggregate summary of the full codebase scan."""

    total_files: int
    languages_detected: dict[str, int]
    total_functions: int
    total_classes: int
    total_routes: int
    all_dependencies: list[str]


class BackendIndex(BaseModel):
    """Top-level response envelope for the full codebase index."""

    agent: str = "file-index-agent"
    version: str = "1.0.0"
    root_path: str
    summary: IndexSummary
    files: list[FileIndex]
    errors: list[dict[str, Any]] = Field(default_factory=list)

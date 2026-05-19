"""
Parser dispatcher: routes each file to the correct language parser
and assembles the FileIndex model.
"""

import asyncio
from pathlib import Path

from app.models import FileIndex
from app.parsers.go_parser import parse_go
from app.parsers.java_parser import parse_java
from app.parsers.js_ts_parser import parse_js_ts
from app.parsers.python_parser import parse_python
from app.utils.logger import get_logger

logger = get_logger(__name__)

_PARSERS = {
    "python": parse_python,
    "javascript": parse_js_ts,
    "typescript": parse_js_ts,
    "java": parse_java,
    "go": parse_go,
}


def _parse_file_sync(file_path: Path, language: str, rel_path: str) -> FileIndex:
    """Run the appropriate parser and return a FileIndex."""
    parser = _PARSERS.get(language)
    if parser is None:
        return FileIndex(
            file=file_path.name,
            path=rel_path,
            language=language,
            size_bytes=file_path.stat().st_size,
            parse_errors=[f"No parser registered for language: {language}"],
        )

    try:
        parsed = parser(file_path)
        return FileIndex(
            file=file_path.name,
            path=rel_path,
            language=language,
            size_bytes=file_path.stat().st_size,
            **parsed,
        )
    except Exception as exc:
        logger.warning("Unexpected error parsing %s: %s", file_path, exc)
        return FileIndex(
            file=file_path.name,
            path=rel_path,
            language=language,
            size_bytes=file_path.stat().st_size,
            parse_errors=[f"UnexpectedError: {exc}"],
        )


async def parse_file_async(file_path: Path, language: str, rel_path: str) -> FileIndex:
    """Async wrapper so parsing runs in a thread pool, keeping FastAPI responsive."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None, _parse_file_sync, file_path, language, rel_path
    )

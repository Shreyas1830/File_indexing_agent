"""
IndexingService: orchestrates the recursive scan and aggregates results.
"""

import asyncio
from collections import Counter
from pathlib import Path

from app.models import BackendIndex, FileIndex, IndexSummary
from app.parsers.dispatcher import parse_file_async
from app.utils.language_detector import iter_source_files
from app.utils.logger import get_logger

logger = get_logger(__name__)

MAX_CONCURRENT = 20   # semaphore cap to avoid overwhelming the thread pool


class IndexingService:
    def __init__(self, root: Path):
        self.root = root

    async def run(self) -> BackendIndex:
        """Scan the repo and return the full BackendIndex."""
        source_files = list(iter_source_files(self.root))
        logger.info("Discovered %d source files under %s", len(source_files), self.root)

        sem = asyncio.Semaphore(MAX_CONCURRENT)
        errors: list[dict] = []

        async def bounded_parse(fp: Path, lang: str) -> FileIndex | None:
            rel = "/" + str(fp.relative_to(self.root))
            async with sem:
                try:
                    return await parse_file_async(fp, lang, rel)
                except Exception as exc:
                    errors.append({"path": rel, "error": str(exc)})
                    return None

        tasks = [bounded_parse(fp, lang) for fp, lang in source_files]
        results = await asyncio.gather(*tasks)

        files: list[FileIndex] = [r for r in results if r is not None]
        summary = self._build_summary(files)

        return BackendIndex(
            root_path=str(self.root),
            summary=summary,
            files=files,
            errors=errors,
        )

    @staticmethod
    def _build_summary(files: list[FileIndex]) -> IndexSummary:
        lang_counter: Counter = Counter(f.language for f in files)
        all_deps: set[str] = set()
        total_functions = 0
        total_classes = 0
        total_routes = 0

        for f in files:
            total_functions += len(f.functions)
            total_classes += len(f.classes)
            total_routes += len(f.api_routes)
            all_deps.update(f.dependencies)

        return IndexSummary(
            total_files=len(files),
            languages_detected=dict(lang_counter),
            total_functions=total_functions,
            total_classes=total_classes,
            total_routes=total_routes,
            all_dependencies=sorted(all_deps),
        )

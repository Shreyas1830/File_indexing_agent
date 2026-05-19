"""
Language detection by file extension and shebang line.
"""

from pathlib import Path

EXTENSION_MAP: dict[str, str] = {
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".py": "python",
    ".java": "java",
    ".go": "go",
}

IGNORE_DIRS = {
    "node_modules", "__pycache__", ".git", ".svn", ".hg",
    "dist", "build", ".next", ".nuxt", "target",       # Java/Maven build
    "vendor",                                           # Go vendor
    ".venv", "venv", "env",                            # Python venvs
    "coverage", ".nyc_output", ".pytest_cache",
    ".idea", ".vscode",
}

IGNORE_EXTENSIONS = {
    ".min.js", ".bundle.js", ".map", ".lock",
    ".log", ".md", ".txt", ".json", ".yaml", ".yml",
    ".env", ".gitignore", ".dockerignore",
}


def detect_language(path: Path) -> str | None:
    """Return the language string for a file, or None if unsupported."""
    suffix = path.suffix.lower()
    # Catch double extensions like .min.js
    full_name = path.name.lower()
    for ext in IGNORE_EXTENSIONS:
        if full_name.endswith(ext):
            return None
    return EXTENSION_MAP.get(suffix)


def should_ignore_dir(dir_name: str) -> bool:
    return dir_name in IGNORE_DIRS or dir_name.startswith(".")


def iter_source_files(root: Path):
    """
    Recursively yield (Path, language) for all supported source files,
    skipping ignored directories.
    """
    for item in root.rglob("*"):
        # Skip ignored directories anywhere in the tree
        if any(should_ignore_dir(part) for part in item.parts):
            continue
        if item.is_file():
            lang = detect_language(item)
            if lang:
                yield item, lang

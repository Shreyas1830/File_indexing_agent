"""
Java source file parser using regex heuristics.
Extracts: imports, classes, methods, Spring/JAX-RS API routes, exports.
"""

import re
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger(__name__)

RE_IMPORT = re.compile(r"^import\s+([\w.]+)\s*;", re.MULTILINE)
RE_CLASS = re.compile(
    r"^\s*(?:public|protected|private)?\s*(?:abstract\s+|final\s+)?(?:class|interface|enum|record)\s+(\w+)",
    re.MULTILINE,
)
RE_METHOD = re.compile(
    r"^\s*(?:public|protected|private|static|\s)+[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s]+)?\s*\{",
    re.MULTILINE,
)
# Spring MVC / JAX-RS
RE_ROUTE = re.compile(
    r"@(?:Get|Post|Put|Patch|Delete|Request)Mapping\s*(?:\([^)]*value\s*=\s*)?[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)
RE_ROUTE_METHOD = re.compile(
    r"@(GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)"
    r"(?:\s*\(\s*[\"']?([^\"',)]*)[\"']?\s*\))?",
    re.IGNORECASE,
)

HTTP_METHOD_MAP = {
    "getmapping": "GET",
    "postmapping": "POST",
    "putmapping": "PUT",
    "deletemapping": "DELETE",
    "patchmapping": "PATCH",
}


def parse_java(file_path: Path) -> dict:
    result: dict = {
        "imports": [],
        "classes": [],
        "functions": [],
        "exports": [],
        "api_routes": [],
        "dependencies": [],
        "parse_errors": [],
    }

    try:
        source = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        result["parse_errors"].append(f"ReadError: {exc}")
        return result

    try:
        imports = [m.group(1) for m in RE_IMPORT.finditer(source)]
        result["imports"] = sorted(set(imports))
        # Top-level package as dependency
        result["dependencies"] = sorted({i.split(".")[0] for i in imports if "." in i})

        result["classes"] = list(dict.fromkeys(RE_CLASS.findall(source)))
        result["functions"] = list(dict.fromkeys(
            m.group(1) for m in RE_METHOD.finditer(source) if m.group(1) not in result["classes"]
        ))

        # Spring method-specific mappings
        for m in RE_ROUTE_METHOD.finditer(source):
            http_verb = HTTP_METHOD_MAP.get(m.group(1).lower(), m.group(1).upper())
            raw_path = m.group(2) if m.group(2) is not None else ""
            path = raw_path.strip() or "/"
            result["api_routes"].append({"method": http_verb, "path": path, "handler": ""})

        # @RequestMapping fallback
        for m in RE_ROUTE.finditer(source):
            result["api_routes"].append({"method": "ANY", "path": m.group(1), "handler": ""})

        # Java public methods are effectively the public API (no explicit exports)
        result["exports"] = [
            fn for fn in result["functions"]
            if re.search(rf"public\s+\w[\w<>\[\]]*\s+{re.escape(fn)}\s*\(", source)
        ]

    except Exception as exc:
        result["parse_errors"].append(f"ParseError: {exc}")

    return result

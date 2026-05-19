"""
Go source file parser using regex heuristics.
Extracts: imports, structs (as classes), functions, exported symbols, API routes.
"""

import re
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger(__name__)

RE_PACKAGE = re.compile(r"^package\s+(\w+)", re.MULTILINE)
RE_IMPORT_BLOCK = re.compile(r'import\s*\((.*?)\)', re.DOTALL)
RE_IMPORT_SINGLE = re.compile(r'^import\s+"([^"]+)"', re.MULTILINE)
RE_IMPORT_LINE = re.compile(r'(?:_\s+|(\w+)\s+)?"([^"]+)"')

RE_STRUCT = re.compile(r"^type\s+(\w+)\s+struct\s*\{", re.MULTILINE)
RE_INTERFACE = re.compile(r"^type\s+(\w+)\s+interface\s*\{", re.MULTILINE)

# func (receiver Type) MethodName(  or  func FunctionName(
RE_FUNC = re.compile(
    r"^func\s+(?:\(\s*\w*\s*\*?\w+\s*\)\s*)?(\w+)\s*\(", re.MULTILINE
)

# net/http  and popular routers: gorilla/mux, gin, echo, chi
RE_ROUTE_GIN = re.compile(
    r"""(?:r|router|engine|group)\s*\.\s*(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s*\(\s*"([^"]+)"\s*,""",
    re.IGNORECASE,
)
RE_ROUTE_NET_HTTP = re.compile(
    r"""(?:http\.Handle(?:Func)?|mux\.Handle(?:Func)?)\s*\(\s*"([^"]+)"\s*,""",
)


def _parse_imports(source: str) -> tuple[list[str], list[str]]:
    imports, deps = [], []

    # Block imports
    for block_match in RE_IMPORT_BLOCK.finditer(source):
        for lm in RE_IMPORT_LINE.finditer(block_match.group(1)):
            pkg = lm.group(2)
            imports.append(pkg)
            deps.append(pkg.split("/")[-1] if "/" in pkg else pkg)

    # Single-line imports
    for m in RE_IMPORT_SINGLE.finditer(source):
        imports.append(m.group(1))
        deps.append(m.group(1).split("/")[-1])

    return sorted(set(imports)), sorted(set(deps))


def parse_go(file_path: Path) -> dict:
    result: dict = {
        "imports": [],
        "classes": [],      # structs + interfaces
        "functions": [],
        "exports": [],      # exported = starts with uppercase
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
        imports, deps = _parse_imports(source)
        result["imports"] = imports
        result["dependencies"] = deps

        structs = RE_STRUCT.findall(source)
        ifaces = RE_INTERFACE.findall(source)
        result["classes"] = list(dict.fromkeys(structs + ifaces))

        functions = [m.group(1) for m in RE_FUNC.finditer(source)]
        result["functions"] = list(dict.fromkeys(functions))

        # Exported symbols: uppercase first letter
        result["exports"] = [f for f in result["functions"] if f and f[0].isupper()]

        for m in RE_ROUTE_GIN.finditer(source):
            result["api_routes"].append(
                {"method": m.group(1).upper(), "path": m.group(2), "handler": ""}
            )

        for m in RE_ROUTE_NET_HTTP.finditer(source):
            result["api_routes"].append(
                {"method": "ANY", "path": m.group(1), "handler": ""}
            )

    except Exception as exc:
        result["parse_errors"].append(f"ParseError: {exc}")

    return result

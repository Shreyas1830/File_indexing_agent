"""
JavaScript / TypeScript source file parser.
Uses regex-based heuristics (no external AST dependency required).
Extracts: imports, classes, functions, exports, API routes.
"""

import re
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger(__name__)

# ── Compiled patterns ──────────────────────────────────────────────────────────

# import X from 'y'  |  import { X } from 'y'  |  require('y')
RE_IMPORT = re.compile(
    r"""(?:import\s+(?:.*?from\s+)?['"]([^'"]+)['"]|require\s*\(\s*['"]([^'"]+)['"]\s*\))""",
    re.MULTILINE,
)

# class Foo  |  class Foo extends Bar
RE_CLASS = re.compile(r"^\s*(?:export\s+)?(?:abstract\s+)?class\s+(\w+)", re.MULTILINE)

# function foo(  |  async function foo(  |  const foo = (  |  foo = async (
RE_FUNCTION = re.compile(
    r"""(?:^|\s)(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\("""
    r"""|(?:^|\s)(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(""",
    re.MULTILINE,
)

# Arrow method shorthand: foo(...) { or foo = () =>
RE_METHOD = re.compile(r"^\s+(?:async\s+)?(\w+)\s*\([^)]*\)\s*(?::\s*\w+\s*)?\{", re.MULTILINE)

# export { foo, bar }  |  export default foo  |  module.exports = ...
RE_EXPORT_NAMED = re.compile(r"export\s*\{([^}]+)\}", re.MULTILINE)
RE_EXPORT_DEFAULT = re.compile(r"export\s+default\s+(\w+)", re.MULTILINE)
RE_MODULE_EXPORTS = re.compile(r"module\.exports\s*=\s*(?:\{([^}]*)\}|(\w+))", re.DOTALL)

# Express / Koa / Fastify / Hapi routes
RE_ROUTE = re.compile(
    r"""(?:app|router|server|fastify)\s*\.\s*(get|post|put|patch|delete|head|options)\s*\(\s*['"`]([^'"`]+)['"`]""",
    re.IGNORECASE | re.MULTILINE,
)

# TypeScript interface / type alias (bonus metadata)
RE_INTERFACE = re.compile(r"^\s*(?:export\s+)?interface\s+(\w+)", re.MULTILINE)


def _extract_imports(source: str) -> tuple[list[str], list[str]]:
    imports, deps = [], []
    for m in RE_IMPORT.finditer(source):
        mod = m.group(1) or m.group(2)
        if mod:
            imports.append(mod)
            pkg = mod.lstrip("@").split("/")[0] if mod.startswith("@") else mod.split("/")[0]
            if not mod.startswith("."):
                deps.append(pkg)
    return imports, deps


def _extract_functions(source: str) -> list[str]:
    names = []
    for m in RE_FUNCTION.finditer(source):
        name = m.group(1) or m.group(2)
        if name and name not in ("if", "for", "while", "switch"):
            names.append(name)
    return names


def _extract_exports(source: str) -> list[str]:
    exports = []
    for m in RE_EXPORT_NAMED.finditer(source):
        for name in m.group(1).split(","):
            clean = name.strip().split(" as ")[0].strip()
            if clean:
                exports.append(clean)
    for m in RE_EXPORT_DEFAULT.finditer(source):
        exports.append(m.group(1))
    m = RE_MODULE_EXPORTS.search(source)
    if m:
        if m.group(1):
            for name in m.group(1).split(","):
                key = name.strip().split(":")[0].strip()
                if key:
                    exports.append(key)
        elif m.group(2):
            exports.append(m.group(2))
    return exports


def parse_js_ts(file_path: Path) -> dict:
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
        imports, deps = _extract_imports(source)
        result["imports"] = sorted(set(imports))
        result["dependencies"] = sorted(set(deps))

        result["classes"] = list(dict.fromkeys(RE_CLASS.findall(source)))
        result["functions"] = list(dict.fromkeys(_extract_functions(source)))
        result["exports"] = list(dict.fromkeys(_extract_exports(source)))

        for m in RE_ROUTE.finditer(source):
            result["api_routes"].append(
                {"method": m.group(1).upper(), "path": m.group(2), "handler": ""}
            )

    except Exception as exc:
        result["parse_errors"].append(f"ParseError: {exc}")

    return result

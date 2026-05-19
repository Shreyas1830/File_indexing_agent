"""
Python source file parser using the built-in `ast` module.
Extracts: imports, classes, functions, exports, API routes.
"""

import ast
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger(__name__)

# Route decorators used by popular Python web frameworks
ROUTE_DECORATORS = {
    # FastAPI / Flask / Starlette
    "get", "post", "put", "patch", "delete", "head", "options",
    "route", "add_url_rule",
    # Django REST Framework
    "api_view", "action",
}


def _decorator_method(decorator) -> str | None:
    """Extract the HTTP-method name from a decorator node."""
    if isinstance(decorator, ast.Attribute):
        return decorator.attr.lower()
    if isinstance(decorator, ast.Call):
        return _decorator_method(decorator.func)
    return None


def _decorator_path(decorator) -> str | None:
    """Extract the route path string from a decorator call."""
    if isinstance(decorator, ast.Call) and decorator.args:
        arg = decorator.args[0]
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    return None


def parse_python(file_path: Path) -> dict:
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
        tree = ast.parse(source, filename=str(file_path))
    except SyntaxError as exc:
        result["parse_errors"].append(f"SyntaxError: {exc}")
        return result
    except Exception as exc:
        result["parse_errors"].append(f"ParseError: {exc}")
        return result

    __all__: list[str] = []

    for node in ast.walk(tree):
        # ── Imports ──────────────────────────────────────────────────────────
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name.split(".")[0]
                result["imports"].append(alias.name)
                result["dependencies"].append(mod)

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                result["imports"].append(node.module)
                result["dependencies"].append(node.module.split(".")[0])

        # ── Classes ──────────────────────────────────────────────────────────
        elif isinstance(node, ast.ClassDef):
            result["classes"].append(node.name)

        # ── Functions / Methods ──────────────────────────────────────────────
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result["functions"].append(node.name)

            # Detect API route decorators
            for dec in node.decorator_list:
                method = _decorator_method(dec)
                if method in ROUTE_DECORATORS:
                    path = _decorator_path(dec) or "unknown"
                    result["api_routes"].append(
                        {"method": method.upper(), "path": path, "handler": node.name}
                    )

        # ── __all__ exports ──────────────────────────────────────────────────
        elif (
            isinstance(node, ast.Assign)
            and any(
                isinstance(t, ast.Name) and t.id == "__all__"
                for t in node.targets
            )
        ):
            if isinstance(node.value, (ast.List, ast.Tuple)):
                for elt in node.value.elts:
                    if isinstance(elt, ast.Constant):
                        __all__.append(str(elt.value))

    result["exports"] = __all__ if __all__ else list(set(result["functions"]))
    result["dependencies"] = sorted(set(result["dependencies"]))
    return result

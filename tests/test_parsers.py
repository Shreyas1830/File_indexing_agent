"""
Tests for File Index Agent parsers and indexing service.
Run with:  python -m pytest tests/ -v
"""

import asyncio
import json
import textwrap
from pathlib import Path
import sys, os

# Make sure the project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.parsers.python_parser import parse_python
from app.parsers.js_ts_parser import parse_js_ts
from app.parsers.java_parser import parse_java
from app.parsers.go_parser import parse_go
from app.services.indexing_service import IndexingService


# ── helpers ───────────────────────────────────────────────────────────────────

def write_tmp(tmp_path: Path, name: str, content: str) -> Path:
    p = tmp_path / name
    p.write_text(textwrap.dedent(content))
    return p


# ── Python parser ─────────────────────────────────────────────────────────────

def test_python_parser(tmp_path):
    f = write_tmp(tmp_path, "auth.py", """
        import bcrypt
        from jose import jwt

        __all__ = ["login_user", "register_user"]

        class AuthController:
            pass

        async def login_user(db):
            pass

        def register_user(db):
            pass

        @app.post("/auth/login")
        async def login_endpoint():
            pass
    """)
    result = parse_python(f)
    assert "AuthController" in result["classes"]
    assert "login_user" in result["functions"]
    assert "register_user" in result["functions"]
    assert "login_user" in result["exports"]
    assert "bcrypt" in result["dependencies"]
    assert any(r["method"] == "POST" for r in result["api_routes"])
    print("✅ Python parser OK")


# ── JS/TS parser ──────────────────────────────────────────────────────────────

def test_js_parser(tmp_path):
    f = write_tmp(tmp_path, "userController.js", """
        const jwt = require('jsonwebtoken');
        import bcrypt from 'bcrypt';

        class UserController {
          async getUser(req, res) {}
        }

        const createUser = async (req, res) => {};

        export { createUser };

        router.post('/users', createUser);
        router.get('/users/:id', getUser);
    """)
    result = parse_js_ts(f)
    assert "UserController" in result["classes"]
    assert "createUser" in result["functions"]
    assert "bcrypt" in result["dependencies"]
    assert "jsonwebtoken" in result["dependencies"]
    assert any(r["method"] == "POST" for r in result["api_routes"])
    print("✅ JS/TS parser OK")


# ── Java parser ───────────────────────────────────────────────────────────────

def test_java_parser(tmp_path):
    f = write_tmp(tmp_path, "UserController.java", """
        import org.springframework.web.bind.annotation.*;
        import com.example.service.UserService;

        @RestController
        @RequestMapping("/api/users")
        public class UserController {

            @GetMapping("/{id}")
            public User getUser(@PathVariable Long id) {
                return userService.findById(id);
            }

            @PostMapping
            public User createUser(@RequestBody User user) {
                return userService.save(user);
            }
        }
    """)
    result = parse_java(f)
    assert "UserController" in result["classes"]
    assert "getUser" in result["functions"]
    routes = result["api_routes"]
    assert any(r["method"] == "GET" for r in routes)
    assert any(r["method"] == "POST" for r in routes)
    print("✅ Java parser OK")


# ── Go parser ─────────────────────────────────────────────────────────────────

def test_go_parser(tmp_path):
    f = write_tmp(tmp_path, "main.go", """
        package main

        import (
            "net/http"
            "github.com/gin-gonic/gin"
        )

        type UserHandler struct{}

        func (h *UserHandler) GetUser(c *gin.Context) {}
        func privateHelper() {}

        func main() {
            r := gin.Default()
            r.GET("/users/:id", GetUser)
            r.POST("/users", CreateUser)
        }
    """)
    result = parse_go(f)
    assert "UserHandler" in result["classes"]
    assert "GetUser" in result["functions"]
    assert "GetUser" in result["exports"]   # uppercase → exported
    assert "privateHelper" not in result["exports"]
    assert any(r["method"] == "GET" for r in result["api_routes"])
    print("✅ Go parser OK")


# ── Integration: IndexingService ──────────────────────────────────────────────

def test_indexing_service(tmp_path):
    # Build a tiny mixed-language repo
    (tmp_path / "controllers").mkdir()
    (tmp_path / "controllers" / "auth.py").write_text("""
import bcrypt
class AuthController: pass
def login(): pass
""")
    (tmp_path / "routes").mkdir()
    (tmp_path / "routes" / "user.js").write_text("""
const express = require('express');
const router = express.Router();
router.get('/users', (req, res) => {});
module.exports = router;
""")
    # node_modules should be ignored
    nm = tmp_path / "node_modules" / "express"
    nm.mkdir(parents=True)
    (nm / "index.js").write_text("// ignored")

    index = asyncio.run(IndexingService(tmp_path).run())

    paths = [f.path for f in index.files]
    assert any("auth.py" in p for p in paths)
    assert any("user.js" in p for p in paths)
    # node_modules must be skipped
    assert not any("node_modules" in p for p in paths)

    assert index.summary.total_files == 2
    assert "python" in index.summary.languages_detected
    assert "javascript" in index.summary.languages_detected
    print("✅ IndexingService integration OK")
    return index


if __name__ == "__main__":
    import tempfile, traceback

    passed = failed = 0
    tests = [
        test_python_parser,
        test_js_parser,
        test_java_parser,
        test_go_parser,
        test_indexing_service,
    ]
    for t in tests:
        with tempfile.TemporaryDirectory() as td:
            try:
                result = t(Path(td))
                passed += 1
            except Exception:
                traceback.print_exc()
                failed += 1

    print(f"\n{'='*40}")
    print(f"Results: {passed} passed, {failed} failed")

    # Print example output from integration test
    with tempfile.TemporaryDirectory() as td:
        idx = test_indexing_service(Path(td))
        print("\n── Example backend_index.json (excerpt) ──")
        print(json.dumps([f.model_dump() for f in idx.files], indent=2)[:1200])

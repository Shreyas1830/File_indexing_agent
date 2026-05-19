# File Index Agent

A production-ready backend codebase indexer for multi-agent AI debugging systems. Recursively scans source code and emits structured JSON metadata.

## Supported Languages
| Language | Parser Strategy | Route Detection |
|---|---|---|
| Python | Built-in `ast` module | FastAPI / Flask / Starlette decorators |
| JavaScript | Regex AST heuristics | Express / Koa / Fastify |
| TypeScript | Regex AST heuristics | Express / Fastify |
| Java | Regex heuristics | Spring MVC (`@GetMapping`, etc.) |
| Go | Regex heuristics | Gin / net/http |

## Project Structure
```
file_index_agent/
├── app/
│   ├── main.py                   # FastAPI app entry point
│   ├── models.py                 # Pydantic output schemas
│   ├── parsers/
│   │   ├── dispatcher.py         # Routes files to correct parser (async)
│   │   ├── python_parser.py      # Python AST parser
│   │   ├── js_ts_parser.py       # JS/TS regex parser
│   │   ├── java_parser.py        # Java regex parser
│   │   └── go_parser.py          # Go regex parser
│   ├── routers/
│   │   └── index_router.py       # API endpoints
│   ├── services/
│   │   └── indexing_service.py   # Scan orchestrator
│   └── utils/
│       ├── language_detector.py  # Extension-based language detection
│       └── logger.py             # Structured logging
├── tests/
│   └── test_parsers.py           # Parser + integration tests
├── backend_index.json            # Example output
├── requirements.txt
├── Dockerfile
└── README.md
```

## Quick Start

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## API Endpoints

### `POST /api/v1/index/upload`
Upload a `.zip` archive of your backend codebase.

```bash
curl -X POST http://localhost:8000/api/v1/index/upload \
  -F "file=@my-backend.zip" \
  -o backend_index.json
```

### `POST /api/v1/index/path?directory=/srv/myapp`
Index a directory already on the server filesystem.

```bash
curl -X POST "http://localhost:8000/api/v1/index/path?directory=/srv/myapp"
```

### `GET /api/v1/index/schema`
Returns the JSON Schema for a single `FileIndex` entry.

### `GET /health`
Health check endpoint.

## Output Schema

```json
{
  "agent": "file-index-agent",
  "version": "1.0.0",
  "root_path": "/path/to/repo",
  "summary": {
    "total_files": 42,
    "languages_detected": { "python": 20, "javascript": 15, "go": 7 },
    "total_functions": 183,
    "total_classes": 31,
    "total_routes": 48,
    "all_dependencies": ["bcrypt", "express", "gin", "jose"]
  },
  "files": [
    {
      "file": "authController.py",
      "path": "/controllers/authController.py",
      "language": "python",
      "size_bytes": 1240,
      "imports": ["bcrypt", "jose.jwt"],
      "classes": ["AuthController"],
      "functions": ["login_user", "register_user", "verify_jwt"],
      "exports": ["login_user", "register_user", "verify_jwt"],
      "api_routes": [
        { "method": "POST", "path": "/auth/login",    "handler": "login_user" },
        { "method": "POST", "path": "/auth/register", "handler": "register_user" }
      ],
      "dependencies": ["bcrypt", "jose"],
      "parse_errors": []
    }
  ],
  "errors": []
}
```

## Docker

```bash
docker build -t file-index-agent .
docker run -p 8000:8000 file-index-agent
```

## Running Tests

```bash
python tests/test_parsers.py
# or
python -m pytest tests/ -v
```

## Ignored Directories
`node_modules`, `__pycache__`, `.git`, `dist`, `build`, `.next`, `target`, `vendor`, `.venv`, `venv`, `coverage`

## Design Decisions

- **Async processing**: all file I/O runs in a thread pool via `asyncio.run_in_executor`, keeping the FastAPI event loop free.
- **Semaphore**: caps concurrent file parses at 20 to prevent resource exhaustion on large repos.
- **Python AST**: uses CPython's built-in `ast` module — zero dependencies, handles all valid Python 3 syntax.
- **JS/TS regex heuristics**: covers the vast majority of real-world patterns without requiring Node.js or Babel.
- **Modular parsers**: each language is a self-contained module; adding a new language requires only one new file + one line in the dispatcher.

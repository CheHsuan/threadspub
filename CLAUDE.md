# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Language

All code, comments, docstrings, documentation, UI text, and commit messages must be in English. This includes HTML templates, shell scripts, and markdown files.

## Git Hygiene

Before every commit, verify `git status` shows no unintended files. Never commit:
- `.env`, `*.db`, `*.egg-info/`, `__pycache__/`, `.pytest_cache/`, `.claude/`
- Any secrets or credentials
- Editor/OS artefacts (`.DS_Store`, etc.)

These are covered by `.gitignore` — if something slips through, add it to `.gitignore` first, then commit.

## Project Overview

ThreadsPub is a FastAPI web app that publishes Obsidian markdown notes to Meta Threads. It scans a vault directory, cleans markdown syntax, splits content into ≤500 character chunks, and publishes them as threaded posts via the Threads Graph API.

## Commands

### Development (Docker — primary workflow)
```bash
make up        # Start (loads secrets from macOS Keychain, app at localhost:8000)
make build     # Build and start
make down      # Stop
make dry       # Start in dry-run mode (no real API calls, separate SQLite DB)

docker compose logs -f web     # Follow app logs
docker compose down -v         # Stop and wipe database volume
```

### Running Tests
```bash
# In Docker
make test

# Locally (requires: pip install -e '.[dev]')
pytest -v                              # All tests
pytest tests/test_parser.py -v         # Single module
pytest tests/test_api.py::test_name    # Single test
```

### Local Development (without Docker)
```bash
pip install -e '.[dev]'
uvicorn main:app --reload
```

## Architecture

### Content Processing Pipeline

```
Obsidian Vault (.md files)
    ↓ src/vault.py       — scan files, extract frontmatter title
    ↓ src/parser.py      — strip wikilinks, headings, bold/italic, inline tags
    ↓ src/splitter.py    — split into ≤500-char chunks at paragraph/sentence/char boundaries
    ↓ src/threads_api.py — publish as reply chain to Threads API
    ↓ src/database.py    — persist Note and ThreadsPost records in PostgreSQL
```

### Key Source Files
- `main.py` — FastAPI app, all route handlers, startup logic
- `threadspub/models.py` — SQLAlchemy ORM: `Note` (pending/published/archived) and `ThreadsPost`
- `threadspub/database.py` — Async PostgreSQL session factory, `init_db()`, `get_db()` dependency
- `threadspub/vault.py` — Recursively scans `VAULT_PATH` for `.md` files
- `threadspub/parser.py` — `clean_markdown()`: converts Obsidian syntax to plain text
- `threadspub/splitter.py` — `split_into_threads()`: smart chunking with paragraph → sentence → char fallback
- `threadspub/threads_api.py` — `publish_thread()` and `delete_post()` via Threads Graph API v1.0

### Database
- PostgreSQL in production (via `asyncpg`)
- SQLite (`aiosqlite`) in tests
- Tables auto-created via `init_db()` on startup (no migrations required for schema changes in dev)
- Alembic is available for migrations if needed

### Environment Variables
Secrets are stored in macOS Keychain under the service name `threadspub` and loaded automatically by `make` commands:
- `THREADS_ACCESS_TOKEN` / `THREADS_USER_ID` — Meta Threads API credentials
- `VAULT_HOST_PATH` — path to Obsidian vault on the host machine (mounted as `/vault` in Docker)
- `DATABASE_URL` — PostgreSQL connection string (`postgresql+asyncpg://...`), hardcoded in `docker-compose.yml`
- `VAULT_PATH` — vault path inside Docker (default: `/vault`, hardcoded in `docker-compose.yml`)
- `DRY_RUN` — passed via `make dry`; skips real API calls and uses a separate SQLite DB

To add/update a secret in Keychain:
```bash
security add-generic-password -s "threadspub" -a "THREADS_ACCESS_TOKEN" -w "your_token" -U
```

### Testing Approach
- Unit tests for `parser`, `splitter`, and `threads_api` modules
- Integration tests in `test_api.py` use FastAPI `TestClient` with an in-memory SQLite DB and mock vault
- `conftest.py` provides shared fixtures: test DB session, mock notes, mock HTTP client
- `pytest-httpx` mocks outbound Threads API calls
- `asyncio_mode = auto` set in `pytest.ini`

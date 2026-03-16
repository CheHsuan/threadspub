# Testing

This document describes the test strategy, test cases, and how to run the test suite for ThreadsPub.

---

## Tools

| Tool | Purpose |
|------|---------|
| `pytest` | Test framework |
| `pytest-asyncio` | Async test support |
| `pytest-httpx` | Intercept and mock `httpx` HTTP requests |
| `httpx[AsyncClient]` | Integration tests for FastAPI endpoints |

---

## Running Tests

```bash
# In Docker (recommended)
make test

# Locally (requires: pip install -e '.[dev]')
pytest -v                              # All tests
pytest tests/test_parser.py -v        # Single module
pytest tests/test_api.py::test_name   # Single test
```

---

## Test Cases

### 1. Markdown Cleaning (`test_parser.py`)

| # | Test | Input | Expected Output |
|---|------|-------|-----------------|
| 1.1 | wikilink to plain text | `[[Note Name]]` | `Note Name` |
| 1.2 | wikilink with alias | `[[note\|display text]]` | `display text` |
| 1.3 | remove heading | `## Heading` | `Heading` |
| 1.4 | remove bold markers | `**bold**` | `bold` |
| 1.5 | remove italic markers | `*italic*` | `italic` |
| 1.6 | remove inline tag | `walking #health` | `walking ` |
| 1.7 | markdown link to plain text | `[text](https://example.com)` | `text` |
| 1.8 | mixed syntax | combined input | all syntax correctly cleaned |
| 1.9 | collapse excessive blank lines | 3+ newlines | at most 2 newlines |
| 1.10 | plain text unchanged | plain paragraph | same text |

---

### 2. Thread Splitting (`test_splitter.py`)

| # | Test | Description |
|---|------|-------------|
| 2.1 | short text not split | content ≤ 500 chars returns single-element list |
| 2.2 | split at paragraph boundary | two paragraphs totalling > 500 chars, each becomes one chunk |
| 2.3 | split at sentence boundary | single paragraph > 500 chars, split at sentence ending |
| 2.4 | hard cut for overlong sentence | single sentence > 500 chars, cut by character count |
| 2.5 | all chunks within limit | every chunk ≤ 500 chars for any input |
| 2.6 | no content lost | all chunks combined equals original content (whitespace ignored) |
| 2.7 | Chinese character count | Chinese characters count toward the limit |
| 2.8 | empty string input | returns empty list or single empty string, no crash |

---

### 3. Threads API Client (`test_threads_api.py`)

Uses `pytest-httpx` to mock the Meta API — no real HTTP requests made.

| # | Test | Description |
|---|------|-------------|
| 3.1 | publish single chunk | one chunk: create container → publish, returns post ID |
| 3.2 | publish thread (multiple chunks) | 3 chunks; 2nd and 3rd have correct `reply_to_id` |
| 3.3 | delete post | calls the correct DELETE endpoint |
| 3.4 | raises on API error | mock returns 4xx/5xx; confirms `raise_for_status` fires |
| 3.5 | DRY_RUN makes no HTTP requests | `DRY_RUN=true`; confirms no httpx calls |
| 3.6 | DRY_RUN returns fake ID format | confirms returned IDs start with `dry_run_` |
| 3.7 | DRY_RUN delete is no-op | `delete_post` makes no requests |

---

### 4. FastAPI Endpoint Integration (`test_api.py`)

Uses FastAPI `TestClient` with an in-memory SQLite DB — no PostgreSQL required.

| # | Endpoint | Test |
|---|----------|------|
| 4.1 | `GET /` | returns 200, HTML contains note list |
| 4.2 | `GET /?filter=pending` | shows only pending notes |
| 4.3 | `GET /?filter=published` | shows only published notes |
| 4.4 | `GET /preview/{note_id}` | returns preview HTML with chunks |
| 4.5 | `GET /preview/{note_id}` | returns 404 for unknown note_id |
| 4.6 | `POST /publish/{note_id}` | publishes successfully, DB status → published, returns post_ids |
| 4.7 | `POST /publish/{note_id}` | returns 400 when publishing the same note twice |
| 4.8 | `POST /publish/{note_id}` | returns 404 for unknown note_id |
| 4.9 | `POST /unpublish/{note_id}` | unpublishes successfully, DB status → pending |
| 4.10 | `POST /unpublish/{note_id}` | returns 400 when unpublishing a pending note |
| 4.11 | `POST /sync` | new notes added to DB, deleted notes marked archived |

---

## Test Structure

```
tests/
├── conftest.py          # Shared fixtures (test DB, mock vault, mock notes)
├── test_parser.py
├── test_splitter.py
├── test_threads_api.py
└── test_api.py
```

---

## Manual End-to-End Testing (DRY_RUN)

Before connecting to real Threads API, run a full end-to-end check:

1. Start in dry-run mode: `make dry`
2. Open [http://localhost:8000](http://localhost:8000) — confirm note list appears
3. Click **Preview** — confirm markdown cleaning and thread splitting look correct
4. Click **Publish** and confirm:
   - Status changes to Published
   - `docker compose logs web` shows `[DRY RUN] Would post chunk...`
5. Click **Unpublish** — confirm status resets to Pending
6. Add a new `.md` file to the vault, click **Sync Vault** — confirm it appears
7. Delete the file, sync again — confirm it disappears from the list

Once all steps pass, switch to `make up` with real credentials for a live test.

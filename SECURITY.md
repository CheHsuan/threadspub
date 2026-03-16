# Security Review

Last reviewed: 2026-03-16

## HIGH

| # | Issue | Location |
|---|-------|----------|
| 1 | **Path traversal** in `read_note_content()` — no validation that resolved path stays within vault | `src/vault.py:24-28` |
| 2 | **No authentication** — all endpoints (publish, unpublish, sync) are publicly accessible; anyone with the URL can post to your Threads account | `main.py` all routes |
| 3 | **No CSRF protection** on state-changing POST endpoints | `main.py:99-141` |
| 4 | **Hardcoded DB credentials** (`postgres:postgres`) in docker-compose | `docker-compose.yml:14,24-25` |

## MEDIUM

| # | Issue | Location |
|---|-------|----------|
| 5 | No security headers (CSP, X-Frame-Options, X-Content-Type-Options) | `main.py` |
| 6 | No rate limiting — `/publish` and `/sync` can be spammed to exhaust Threads API quota | `main.py` |
| 7 | Unvalidated API response parsing — `resp.json()["id"]` raises `KeyError` if Threads API changes | `src/threads_api.py:26,37,85` |
| 8 | No request timeout on HTTPX client — requests can hang indefinitely | `src/threads_api.py:55,80,95` |
| 9 | DB errors not caught globally — SQLAlchemy stack traces could leak schema info | `main.py` |
| 10 | Broad `except Exception` in vault scan silently swallows all errors | `src/vault.py:15-19` |
| 11 | Startup doesn't fail fast if `THREADS_ACCESS_TOKEN` / `THREADS_USER_ID` are empty | `src/threads_api.py:9-10` |

## LOW

| # | Issue | Location |
|---|-------|----------|
| 12 | `filter` query param accepts arbitrary strings — should be an Enum | `main.py:61` |
| 13 | DRY_RUN logs up to 60 chars of note content — could expose sensitive text | `src/threads_api.py:49` |
| 14 | No DB connection pool config (`pool_size`, `pool_pre_ping`) | `src/database.py:12` |

## Priority Fixes

For local use:
1. Add path traversal check in `vault.py` (`Path.resolve().is_relative_to(VAULT_PATH)`)

If exposed beyond localhost:
2. Add authentication (even a simple bearer token env var check)
3. Add CSRF protection

# Obsidian → Threads Publisher

A web UI for publishing Obsidian vault notes to Meta Threads. Supports automatic thread splitting, publish history, and unpublishing.

---

## Requirements

- Docker + Docker Compose
- Meta Developer App with Threads API enabled
- macOS (secrets stored in Keychain)

---

## Setup

### 1. Get a Threads API Token

1. Go to [Meta for Developers](https://developers.facebook.com/) and create an App
2. Add **Threads API** to the app's products
3. Generate an Access Token with the following scopes:
   - `threads_basic`
   - `threads_content_publish`
   - `threads_delete`
4. Note your **Threads User ID** from the same page

### 2. Store Secrets in macOS Keychain

```bash
./scripts/setup-secrets.sh
```

Or add them manually:

```bash
security add-generic-password -s "threadspub" -a "THREADS_ACCESS_TOKEN" -w "your_token" -U
security add-generic-password -s "threadspub" -a "THREADS_USER_ID" -w "your_user_id" -U
security add-generic-password -s "threadspub" -a "VAULT_HOST_PATH" -w "/path/to/your/vault" -U
```

---

## Running

```bash
make up       # Start (app at http://localhost:8000)
make build    # Build and start
make down     # Stop
make dry      # Start in dry-run mode (no real API calls)
```

Follow logs:

```bash
docker compose logs -f web
```

Reset database (clears all publish records):

```bash
docker compose down -v
```

---

## Web UI

### Main View

Displays all notes from the vault. Filter by tab:

| Tab | Description |
|-----|-------------|
| All | All non-archived notes |
| Pending | Not yet published to Threads |
| Published | Published notes with timestamp |

### Preview

Click **Preview** to see:
- How the content will be cleaned (wikilinks, markdown syntax removed)
- How it will be split into threads (with per-chunk character count)

### Publish

1. Click **Preview** to review the content
2. Click **Publish** (or **Confirm Publish** on the preview page)
3. Confirm the dialog — the app posts each chunk as a reply chain to Threads
4. The note status changes to Published with a timestamp

### Unpublish

1. Click **Unpublish** on a published note
2. Confirm the dialog — the app deletes all posts on Threads via the API
3. The note resets to Pending and can be re-published

### Sync (Threads status check)

Each published note has a **Sync** button that checks whether the post still exists on Threads:

- **Post exists**: shows ✓ OK, no changes made
- **Post deleted**: resets the note to Pending and clears DB records

### Sync Vault

Click **Sync Vault** to re-scan the vault directory:

- New `.md` files are added (status: Pending)
- Deleted notes are archived (hidden, publish records preserved)

> The app automatically syncs on startup.

---

## DRY_RUN Mode

```bash
make dry
```

- **Publish**: no Threads API calls; fake post IDs (`dry_run_xxxxxxxx`) recorded in DB
- **Unpublish / Sync**: no API calls; DB state updated directly
- **Isolated DB**: uses a local SQLite file (`dry_run.db`), separate from production PostgreSQL
- **Logs**: each chunk's content preview is printed to Docker logs

---

## Content Processing

The app automatically cleans Obsidian syntax before publishing:

| Input | Output |
|-------|--------|
| `[[Note Name]]` | `Note Name` |
| `[[note\|display text]]` | `display text` |
| `## Heading` | `Heading` |
| `**bold**` | `bold` |
| `*italic*` | `italic` |
| `[text](url)` | `text` |
| `#inline-tag` | *(removed)* |
| frontmatter block | *(removed)* |

Content over 500 characters is split at **paragraph boundaries** first, then **sentence endings** (`.!?` and fullwidth variants), then hard-cut by character count.

---

## Database

Publish state is stored in PostgreSQL. Obsidian vault files are never modified.

- The vault is mounted **read-only** into the container
- Docker volume: `threadspub_pgdata`

---

## Project Structure

```
threadspub/
├── main.py                  # FastAPI app, all route handlers
├── threadspub/              # Core package
│   ├── vault.py             # Vault scanning
│   ├── parser.py            # Markdown cleaning
│   ├── splitter.py          # Thread splitting
│   ├── threads_api.py       # Threads API client
│   ├── database.py          # DB session setup
│   └── models.py            # ORM models
├── templates/               # Jinja2 HTML templates
├── tests/                   # Test suite
├── scripts/                 # Shell scripts
├── pyproject.toml           # Project config and dev dependencies
├── requirements.txt         # Production dependencies (for Docker)
├── Dockerfile
└── docker-compose.yml
```

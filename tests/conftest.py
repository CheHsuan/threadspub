import os
import uuid
import pytest
import pytest_asyncio
from pathlib import Path
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# Force-set env vars before any app modules are imported.
# Using os.environ[] (not setdefault) so Docker env values don't leak into tests.
os.environ["THREADS_ACCESS_TOKEN"] = "test_token"
os.environ["THREADS_USER_ID"] = "12345"
os.environ["DRY_RUN"] = "false"


@pytest.fixture
def sample_vault(tmp_path: Path) -> Path:
    """Create a temporary vault with a few markdown notes."""
    (tmp_path / "note1.md").write_text(
        "---\ntitle: 走路筆記\n---\n\n## 關於走路\n\n走路應該腳跟先著地。\n",
        encoding="utf-8",
    )
    (tmp_path / "note2.md").write_text(
        "---\ntitle: 咖啡筆記\n---\n\n[[水溫]] 很重要。\n",
        encoding="utf-8",
    )
    return tmp_path


@pytest_asyncio.fixture
async def db_session(tmp_path):
    """Async SQLite session for unit tests."""
    from threadspub.database import Base

    db_url = f"sqlite+aiosqlite:///{tmp_path}/test.db"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        from threadspub import models  # noqa: F401 — registers tables with Base.metadata
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def seeded_note(db_session: AsyncSession):
    """A Note already inserted into the test DB."""
    from threadspub.models import Note, NoteStatus

    note = Note(
        id=uuid.uuid4(),
        file_path="note1.md",
        title="走路筆記",
        status=NoteStatus.pending,
    )
    db_session.add(note)
    await db_session.commit()
    await db_session.refresh(note)
    return note


@pytest_asyncio.fixture
async def async_client(monkeypatch, tmp_path):
    """FastAPI async test client with overridden DB (SQLite file per test)."""
    from threadspub.database import Base, get_db
    import threadspub.database as db_module
    import threadspub.vault as vault_module

    db_url = f"sqlite+aiosqlite:///{tmp_path}/test.db"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        from threadspub import models  # noqa: F401 — registers tables with Base.metadata
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    import main as main_module
    from main import app
    app.dependency_overrides[get_db] = override_get_db

    # Patch engine so init_db() and AsyncSessionLocal both use the same SQLite DB
    monkeypatch.setattr(db_module, "engine", engine)
    monkeypatch.setattr(db_module, "AsyncSessionLocal", session_factory)

    # Patch vault functions on main module (where sync_vault/routes import them from)
    mock_notes = [
        {"file_path": "note1.md", "title": "走路筆記"},
        {"file_path": "note2.md", "title": "咖啡筆記"},
    ]
    mock_read = lambda path: "走路應該腳跟先著地。" if "note1" in path else "水溫很重要。"
    monkeypatch.setattr(main_module, "get_all_notes", lambda: mock_notes)
    monkeypatch.setattr(main_module, "read_note_content", mock_read)
    monkeypatch.setattr(vault_module, "get_all_notes", lambda: mock_notes)
    monkeypatch.setattr(vault_module, "read_note_content", mock_read)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()
    await engine.dispose()


async def _fetch_first_note():
    from threadspub.database import AsyncSessionLocal
    from threadspub.models import Note
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Note).limit(1))
        return result.scalar_one_or_none()

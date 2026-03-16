import uuid
import pytest
from httpx import AsyncClient
from tests.conftest import _fetch_first_note


@pytest.mark.asyncio
async def test_index_returns_200(async_client: AsyncClient):
    await async_client.post("/sync")  # populate vault notes into DB
    resp = await async_client.get("/")
    assert resp.status_code == 200
    assert "走路筆記" in resp.text or "咖啡筆記" in resp.text


@pytest.mark.asyncio
async def test_index_filter_pending(async_client: AsyncClient):
    resp = await async_client.get("/?filter=pending")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_index_filter_published(async_client: AsyncClient):
    resp = await async_client.get("/?filter=published")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_preview_not_found(async_client: AsyncClient):
    resp = await async_client.get(f"/preview/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_preview_existing_note(async_client: AsyncClient):
    await async_client.post("/sync")

    note = await _fetch_first_note()
    assert note is not None

    resp = await async_client.get(f"/preview/{note.id}")
    assert resp.status_code == 200
    assert "走路" in resp.text or "水溫" in resp.text


@pytest.mark.asyncio
async def test_publish_not_found(async_client: AsyncClient):
    resp = await async_client.post(f"/publish/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_publish_success(async_client: AsyncClient, monkeypatch):
    import threadspub.threads_api as api
    monkeypatch.setattr(api, "DRY_RUN", True)

    await async_client.post("/sync")
    note = await _fetch_first_note()
    assert note is not None
    resp = await async_client.post(f"/publish/{note.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "published"
    assert all(pid.startswith("dry_run_") for pid in data["post_ids"])

    # DB state should be published
    from threadspub.database import AsyncSessionLocal
    from threadspub.models import Note, NoteStatus
    async with AsyncSessionLocal() as db:
        updated = await db.get(Note, note.id)
        assert updated.status == NoteStatus.published
        assert updated.published_at is not None


@pytest.mark.asyncio
async def test_publish_twice_returns_400(async_client: AsyncClient, monkeypatch):
    import threadspub.threads_api as api
    monkeypatch.setattr(api, "DRY_RUN", True)

    await async_client.post("/sync")
    note = await _fetch_first_note()

    await async_client.post(f"/publish/{note.id}")
    resp = await async_client.post(f"/publish/{note.id}")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_unpublish_success(async_client: AsyncClient, monkeypatch):
    import threadspub.threads_api as api
    monkeypatch.setattr(api, "DRY_RUN", True)

    await async_client.post("/sync")
    note = await _fetch_first_note()

    await async_client.post(f"/publish/{note.id}")
    resp = await async_client.post(f"/unpublish/{note.id}")
    assert resp.status_code == 200
    assert resp.json()["status"] == "unpublished"

    from threadspub.database import AsyncSessionLocal
    from threadspub.models import Note, NoteStatus
    async with AsyncSessionLocal() as db:
        updated = await db.get(Note, note.id)
        assert updated.status == NoteStatus.pending
        assert updated.published_at is None


@pytest.mark.asyncio
async def test_unpublish_pending_returns_400(async_client: AsyncClient):
    await async_client.post("/sync")
    note = await _fetch_first_note()

    resp = await async_client.post(f"/unpublish/{note.id}")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_sync_adds_new_notes(async_client: AsyncClient):
    from threadspub.database import AsyncSessionLocal
    from threadspub.models import Note
    from sqlalchemy import select as sa_select

    resp = await async_client.post("/sync")
    assert resp.status_code == 200

    async with AsyncSessionLocal() as db:
        result = await db.execute(sa_select(Note))
        notes = result.scalars().all()

    assert len(notes) == 2
    titles = {n.title for n in notes}
    assert "走路筆記" in titles
    assert "咖啡筆記" in titles

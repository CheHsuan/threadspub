import asyncio
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from threadspub.database import init_db, get_db
from threadspub.models import Note, NoteStatus, ThreadsPost
from threadspub.vault import get_all_notes, read_note_content
from threadspub.parser import clean_markdown
from threadspub.splitter import split_into_threads
from threadspub import threads_api


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await sync_vault()
    yield


app = FastAPI(lifespan=lifespan)
templates = Jinja2Templates(directory="templates")


def _get_chunks(file_path: str) -> list[str]:
    """Read, clean, and split a note into thread chunks."""
    return split_into_threads(clean_markdown(read_note_content(file_path)))


async def sync_vault():
    """Scan vault and upsert notes into DB."""
    from threadspub.database import AsyncSessionLocal
    vault_notes = get_all_notes()
    vault_paths = {n["file_path"] for n in vault_notes}

    async with AsyncSessionLocal() as db:
        # Single query: fetch all non-archived notes for both new-check and archive-check
        result = await db.execute(select(Note).where(Note.status != NoteStatus.archived))
        existing_notes = result.scalars().all()
        existing_paths = {n.file_path for n in existing_notes}

        for vault_note in vault_notes:
            if vault_note["file_path"] not in existing_paths:
                db.add(Note(file_path=vault_note["file_path"], title=vault_note["title"]))

        for note in existing_notes:
            if note.file_path not in vault_paths:
                note.status = NoteStatus.archived

        await db.commit()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, filter: str = "all", db: AsyncSession = Depends(get_db)):
    query = select(Note).options(selectinload(Note.posts))

    if filter == "pending":
        query = query.where(Note.status == NoteStatus.pending)
    elif filter == "published":
        query = query.where(Note.status == NoteStatus.published)
    else:
        query = query.where(Note.status != NoteStatus.archived)

    order = (Note.status, Note.created_at.desc()) if filter == "all" else (Note.created_at.desc(),)
    result = await db.execute(query.order_by(*order))
    notes = result.scalars().all()

    return templates.TemplateResponse("index.html", {
        "request": request,
        "notes": notes,
        "filter": filter,
        "dry_run": threads_api.DRY_RUN,
    })


@app.get("/preview/{note_id}", response_class=HTMLResponse)
async def preview(request: Request, note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    note = await db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    chunks = _get_chunks(note.file_path)

    return templates.TemplateResponse("preview.html", {
        "request": request,
        "note": note,
        "chunks": chunks,
        "dry_run": threads_api.DRY_RUN,
    })


@app.post("/publish/{note_id}")
async def publish_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    note = await db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    if note.status == NoteStatus.published:
        raise HTTPException(status_code=400, detail="Already published")

    chunks = _get_chunks(note.file_path)
    post_ids = await threads_api.publish_thread(chunks)

    for order, post_id in enumerate(post_ids):
        db.add(ThreadsPost(note_id=note.id, threads_post_id=post_id, order=order))

    note.status = NoteStatus.published
    note.published_at = datetime.now(timezone.utc)
    await db.commit()

    return {"status": "published", "post_ids": post_ids}


@app.post("/unpublish/{note_id}")
async def unpublish_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Note).options(selectinload(Note.posts)).where(Note.id == note_id)
    )
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    if note.status != NoteStatus.published:
        raise HTTPException(status_code=400, detail="Note is not published")

    await asyncio.gather(
        *[threads_api.delete_post(post.threads_post_id) for post in note.posts],
        return_exceptions=True,  # Best-effort: don't raise if individual deletes fail
    )

    await db.execute(delete(ThreadsPost).where(ThreadsPost.note_id == note.id))
    note.status = NoteStatus.pending
    note.published_at = None
    await db.commit()

    return {"status": "unpublished"}


@app.post("/threads-sync/{note_id}")
async def threads_sync_note(note_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Note).options(selectinload(Note.posts)).where(Note.id == note_id)
    )
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    if note.status != NoteStatus.published:
        raise HTTPException(status_code=400, detail="Note is not published")

    root_post = next((p for p in note.posts if p.order == 0), None)
    if not root_post:
        raise HTTPException(status_code=500, detail="No root post record found")

    post_data = await threads_api.fetch_post(root_post.threads_post_id)

    if post_data is None:
        # Post was deleted on Threads — reset note to pending
        await db.execute(delete(ThreadsPost).where(ThreadsPost.note_id == note.id))
        note.status = NoteStatus.pending
        note.published_at = None
        await db.commit()
        return {"status": "reset", "reason": "post_deleted"}

    # Post exists — future: update metrics (like_count, replies_count, etc.) here
    return {"status": "ok"}


@app.post("/sync")
async def sync():
    await sync_vault()
    return {"status": "synced"}

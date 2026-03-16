import os
import uuid
import logging
import httpx

logger = logging.getLogger(__name__)

THREADS_API_BASE = "https://graph.threads.net/v1.0"
ACCESS_TOKEN = os.getenv("THREADS_ACCESS_TOKEN", "")
USER_ID = os.getenv("THREADS_USER_ID", "")
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"


async def _create_container(client: httpx.AsyncClient, text: str, reply_to_id: str | None = None) -> str:
    """Create a Threads media container and return its ID."""
    params: dict = {
        "media_type": "TEXT",
        "text": text,
        "access_token": ACCESS_TOKEN,
    }
    if reply_to_id:
        params["reply_to_id"] = reply_to_id

    resp = await client.post(f"{THREADS_API_BASE}/{USER_ID}/threads", params=params)
    resp.raise_for_status()
    return resp.json()["id"]


async def _publish_container(client: httpx.AsyncClient, container_id: str) -> str:
    """Publish a container and return the published post ID."""
    params = {
        "creation_id": container_id,
        "access_token": ACCESS_TOKEN,
    }
    resp = await client.post(f"{THREADS_API_BASE}/{USER_ID}/threads_publish", params=params)
    resp.raise_for_status()
    return resp.json()["id"]


async def publish_thread(chunks: list[str]) -> list[str]:
    """
    Publish a list of text chunks as a Threads thread (串文).
    Returns list of published post IDs in order.
    In DRY_RUN mode, skips all API calls and returns fake IDs.
    """
    if DRY_RUN:
        fake_ids = [f"dry_run_{uuid.uuid4().hex[:8]}" for _ in chunks]
        for i, (chunk, fid) in enumerate(zip(chunks, fake_ids)):
            logger.info("[DRY RUN] Would post chunk %d/%d (id=%s): %s", i + 1, len(chunks), fid, chunk[:60])
        return fake_ids

    post_ids: list[str] = []
    reply_to_id: str | None = None

    async with httpx.AsyncClient() as client:
        for chunk in chunks:
            container_id = await _create_container(client, chunk, reply_to_id=reply_to_id)
            post_id = await _publish_container(client, container_id)
            post_ids.append(post_id)
            reply_to_id = post_id

    return post_ids


async def fetch_post(post_id: str) -> dict | None:
    """
    Fetch a single post's data from Threads API.
    Returns post data dict, or None if the post no longer exists.
    In DRY_RUN mode, returns a stub (post assumed to exist).
    Expand `fields` in the future to include like_count, replies_count, etc.
    """
    if DRY_RUN:
        logger.info("[DRY RUN] Would fetch post %s", post_id)
        return {"id": post_id}

    params = {
        "fields": "id",
        "access_token": ACCESS_TOKEN,
    }
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{THREADS_API_BASE}/{post_id}", params=params)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


async def delete_post(post_id: str) -> None:
    """Delete a single Threads post. No-op in DRY_RUN mode."""
    if DRY_RUN:
        logger.info("[DRY RUN] Would delete post %s", post_id)
        return

    params = {"access_token": ACCESS_TOKEN}
    async with httpx.AsyncClient() as client:
        resp = await client.delete(f"{THREADS_API_BASE}/{post_id}", params=params)
        resp.raise_for_status()

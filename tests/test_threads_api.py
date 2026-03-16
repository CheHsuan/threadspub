import os
import pytest
import httpx
from pytest_httpx import HTTPXMock


BASE = "https://graph.threads.net/v1.0"
USER_ID = "12345"


def _container_url():
    return f"{BASE}/{USER_ID}/threads"


def _publish_url():
    return f"{BASE}/{USER_ID}/threads_publish"


def _delete_url(post_id: str):
    return f"{BASE}/{post_id}"


@pytest.fixture(autouse=True)
def ensure_not_dry_run(monkeypatch):
    import threadspub.threads_api as api
    api.DRY_RUN = False
    api.USER_ID = USER_ID
    yield
    api.DRY_RUN = False


# --- publish_thread ---

@pytest.mark.asyncio
async def test_publish_single_chunk(httpx_mock: HTTPXMock):
    # pytest-httpx matches responses in order; verify URLs via get_requests()
    httpx_mock.add_response(method="POST", json={"id": "container_1"})
    httpx_mock.add_response(method="POST", json={"id": "post_1"})

    from threadspub.threads_api import publish_thread
    ids = await publish_thread(["Hello Threads!"])
    assert ids == ["post_1"]

    requests = httpx_mock.get_requests()
    assert str(requests[0].url).startswith(_container_url())
    assert str(requests[1].url).startswith(_publish_url())


@pytest.mark.asyncio
async def test_publish_thread_uses_reply_to_id(httpx_mock: HTTPXMock):
    # 3 chunks → 3 container + 3 publish calls
    for i in range(1, 4):
        httpx_mock.add_response(method="POST", json={"id": f"container_{i}"})
        httpx_mock.add_response(method="POST", json={"id": f"post_{i}"})

    from threadspub.threads_api import publish_thread
    ids = await publish_thread(["chunk1", "chunk2", "chunk3"])

    assert ids == ["post_1", "post_2", "post_3"]

    # Verify reply_to_id is passed for 2nd and 3rd container requests
    requests = httpx_mock.get_requests()
    container_requests = [r for r in requests if "threads_publish" not in str(r.url)]
    assert "reply_to_id" in str(container_requests[1].url)


@pytest.mark.asyncio
async def test_publish_raises_on_api_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(method="POST", status_code=400, json={"error": "bad request"})

    from threadspub.threads_api import publish_thread
    with pytest.raises(httpx.HTTPStatusError):
        await publish_thread(["Hello"])


# --- delete_post ---

@pytest.mark.asyncio
async def test_delete_post(httpx_mock: HTTPXMock):
    httpx_mock.add_response(method="DELETE", json={"success": True})

    from threadspub.threads_api import delete_post
    await delete_post("post_abc")  # Should not raise

    requests = httpx_mock.get_requests()
    assert len(requests) == 1
    assert requests[0].method == "DELETE"
    assert str(requests[0].url).startswith(_delete_url("post_abc"))


@pytest.mark.asyncio
async def test_delete_raises_on_api_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(method="DELETE", status_code=404)

    from threadspub.threads_api import delete_post
    with pytest.raises(httpx.HTTPStatusError):
        await delete_post("post_abc")


# --- DRY_RUN mode ---

@pytest.mark.asyncio
async def test_dry_run_publish_no_http(monkeypatch, httpx_mock: HTTPXMock):
    import threadspub.threads_api as api
    monkeypatch.setattr(api, "DRY_RUN", True)

    ids = await api.publish_thread(["chunk1", "chunk2"])

    assert len(ids) == 2
    assert all(id_.startswith("dry_run_") for id_ in ids)
    assert httpx_mock.get_requests() == []


@pytest.mark.asyncio
async def test_dry_run_delete_no_http(monkeypatch, httpx_mock: HTTPXMock):
    import threadspub.threads_api as api
    monkeypatch.setattr(api, "DRY_RUN", True)

    await api.delete_post("some_post_id")  # Should not raise

    assert httpx_mock.get_requests() == []

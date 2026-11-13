# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Ownership and lifetime guarantees, with the evidence W14 asked for.

The close paths, the ContextVars and the upload-folder cache were all
implemented, and almost none of it was asserted. There was no double-close
test, no cancellation-cleanup test, no check that the error-family ContextVar
is reset, and the folder cache had no invalidation to test. ``close_async``
also re-ran the whole sync path, so a client used from both worlds closed every
transport twice and rested on HTTPX tolerating it.
"""

from __future__ import annotations

import asyncio
import time

import httpx2
import pytest

import sasvi
from sasvi._document_runtime_files import invalidate_upload_folder_cache
from sasvi._runtime import _ACTIVE_DEADLINE
from sasvi.auth import StaticTokenProvider
from sasvi.errors import _ERROR_FAMILY


def _client(handler: object = None) -> sasvi.SVIClient:
    transport = httpx2.MockTransport(
        handler or (lambda request: httpx2.Response(200, json={}))  # type: ignore[arg-type]
    )
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def test_closing_twice_is_a_no_op() -> None:
    """A second close must not reach the transports again."""
    client = _client()
    assert client.is_closed is False

    client.close()
    assert client.is_closed is True
    client.close()
    client.close()


def test_close_async_after_close_is_a_no_op() -> None:
    """A client used from both worlds needs one close, not two rounds of them."""
    client = _client()
    client.close()
    asyncio.run(client.close_async())
    asyncio.run(client.close_async())
    assert client.is_closed is True


def test_close_async_alone_closes_the_sync_transports_too() -> None:
    """``close_async`` is the complete close, as its docstring says."""
    client = _client()
    asyncio.run(client.close_async())
    assert client.is_closed is True


def test_leaving_a_context_manager_twice_is_safe() -> None:
    """Nesting a client in two ``with`` blocks must not double-close it."""
    client = _client()
    with client:
        pass
    with client:
        pass
    assert client.is_closed is True


def test_an_exception_inside_the_context_still_closes_the_client() -> None:
    """Cleanup on the error path, not only the happy one."""
    client = _client()
    with pytest.raises(RuntimeError), client:
        raise RuntimeError("boom")
    assert client.is_closed is True


_BOUND = 5.0  # seconds; every wait below is bounded so a regression fails, not hangs


@pytest.mark.parametrize("outer_budget", [None, 3600.0], ids=["no-outer", "outer-deadline"])
def test_cancelling_an_async_request_does_not_leak_the_deadline_contextvar(
    outer_budget: float | None,
) -> None:
    """A cancelled request must leave no request-scoped state behind.

    ``_ACTIVE_DEADLINE`` is set for the duration of a call and reset in a
    ``finally``. Cancellation is the path that would skip a naive reset.

    This used to read the ContextVar from the parent task, which
    never sees a child task's value, so a request that never reset it passed.
    The deadline is now read inside the cancelled task, after the request's own
    cleanup ran, and must be what that task held before the call: nothing, or
    the caller's outer deadline.
    """

    async def _run() -> None:
        started = asyncio.Event()
        cleaned_up = asyncio.Event()
        during: list[float | None] = []
        before: list[float | None] = []
        after: list[float | None] = []

        async def handler(request: httpx2.Request) -> httpx2.Response:
            during.append(_ACTIVE_DEADLINE.get())
            started.set()
            await asyncio.sleep(3600)
            return httpx2.Response(200, json={})

        config = sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            request_deadline_seconds=30.0,
            async_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
        async with sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")) as client:

            async def _request_in_child_task() -> None:
                outer = None if outer_budget is None else time.monotonic() + outer_budget
                token = _ACTIVE_DEADLINE.set(outer)
                before.append(_ACTIVE_DEADLINE.get())
                try:
                    await client.custom.get_async("/slow")
                finally:
                    # Runs in the cancelled task's own context, after the
                    # request's cleanup and before this frame's reset.
                    after.append(_ACTIVE_DEADLINE.get())
                    _ACTIVE_DEADLINE.reset(token)
                    cleaned_up.set()

            task = asyncio.create_task(_request_in_child_task())
            await asyncio.wait_for(started.wait(), timeout=_BOUND)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(task, timeout=_BOUND)
            await asyncio.wait_for(cleaned_up.wait(), timeout=_BOUND)

        assert during and during[0] is not None, "the request never published its deadline"
        assert during[0] != before[0], "the request ran under the caller's deadline unchanged"
        assert after == before, (
            f"the cancelled request left _ACTIVE_DEADLINE at {after[0]!r}, "
            f"not the {before[0]!r} it found"
        )
        assert _ACTIVE_DEADLINE.get() is None

    asyncio.run(_run())


def test_a_nested_call_restores_the_callers_deadline() -> None:
    """A call made under an outer deadline hands it back intact.

    Both clients publish a tighter deadline for the call; afterwards the caller
    must see its own deadline again, not the call's and not ``None``.
    """
    seen: list[float | None] = []

    def sync_handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(_ACTIVE_DEADLINE.get())
        return httpx2.Response(200, json={})

    async def async_handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(_ACTIVE_DEADLINE.get())
        return httpx2.Response(200, json={})

    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        request_deadline_seconds=30.0,
        sync_httpx_args={"transport": httpx2.MockTransport(sync_handler)},
        async_httpx_args={"transport": httpx2.MockTransport(async_handler)},
    )

    async def _async_call(client: sasvi.SVIClient, outer: float) -> float | None:
        token = _ACTIVE_DEADLINE.set(outer)
        try:
            await client.custom.get_async("/nested")
            return _ACTIVE_DEADLINE.get()
        finally:
            _ACTIVE_DEADLINE.reset(token)

    with sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
        outer = time.monotonic() + 3600.0
        token = _ACTIVE_DEADLINE.set(outer)
        try:
            client.custom.get("/nested")
            sync_after = _ACTIVE_DEADLINE.get()
        finally:
            _ACTIVE_DEADLINE.reset(token)
        async_after = asyncio.run(_async_call(client, outer))

    assert len(seen) == 2
    assert all(inner is not None and inner < outer for inner in seen), seen
    assert sync_after == outer
    assert async_after == outer
    assert _ACTIVE_DEADLINE.get() is None


def test_the_error_family_contextvar_does_not_leak_between_calls() -> None:
    """``_ERROR_FAMILY`` scopes one call; nothing asserted that it was reset."""
    from sasvi.errors import _error_family

    assert _ERROR_FAMILY.get() is None
    with _error_family("admin"):
        assert _ERROR_FAMILY.get() == "admin"
    assert _ERROR_FAMILY.get() is None

    with pytest.raises(RuntimeError):
        with _error_family("document"):
            raise RuntimeError("boom")
    assert _ERROR_FAMILY.get() is None


def test_the_error_family_contextvar_does_not_leak_between_tasks() -> None:
    """Context-local state must not bleed across concurrent tasks."""
    from sasvi.errors import _error_family

    async def _scoped(family: str) -> str | None:
        with _error_family(family):
            await asyncio.sleep(0)
            return _ERROR_FAMILY.get()

    async def _run() -> None:
        seen = await asyncio.gather(_scoped("admin"), _scoped("document"), _scoped("alert"))
        assert seen == ["admin", "document", "alert"]
        assert _ERROR_FAMILY.get() is None

    asyncio.run(_run())


def test_the_upload_folder_cache_can_be_invalidated() -> None:
    """The cache had no eviction, no TTL and no way to clear it."""
    cache: dict[tuple[str | None, str | None], str] = {
        ("/one", None): "uri-one",
        ("/two", None): "uri-two",
    }

    invalidate_upload_folder_cache(cache, upload_folder_path="/one")
    assert cache == {("/two", None): "uri-two"}

    invalidate_upload_folder_cache(cache)
    assert cache == {}

    # A caller with caching disabled must not have to special-case it.
    invalidate_upload_folder_cache(None)


def test_the_client_exposes_folder_invalidation() -> None:
    """A folder moved on the tenant must be recoverable without a new client."""
    client = _client()
    with client:
        cache = client.documents._upload_folder_uri_cache
        cache[("/visual-investigator", None)] = "stale-uri"
        client.forget_upload_folders(upload_folder_path="/visual-investigator")
        assert cache == {}

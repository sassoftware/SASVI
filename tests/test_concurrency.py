# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One client shared by many threads or tasks.

The FAQ says ``SVIClient`` is safe to share across threads, and both MCP servers
share one client, yet two tests in the suite used threads or ``gather``. These
tests pin what sharing means. Every one runs offline over ``httpx2.MockTransport``.
A handler sleeps a few milliseconds where a race needs a window to show up.

A 401 that arrives after another caller already refreshed the token used
to discard the fresh token, because ``invalidate()`` was unconditional. The
auth flow now names the token the server rejected, and a provider drops its
cache only when it still holds that token.
"""

from __future__ import annotations

import asyncio
import contextvars
import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi import _runtime as runtime
from sasvi._generated.datahub import _tolerant
from sasvi.auth import ClientCredentialsTokenProvider, StaticTokenProvider
from tests import shared_loop

BASE_URL = "https://viya.example.test"
TOKEN_PATH = "/SASLogon/oauth/token"
THREADS = 16
RACE_WINDOW_SECONDS = 0.02


class _TokenEndpoint:
    """A SAS Logon token endpoint that counts requests and issues numbered tokens."""

    def __init__(self) -> None:
        self.requests = 0
        self._lock = threading.Lock()

    def _issue(self, request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == TOKEN_PATH
        with self._lock:
            self.requests += 1
            number = self.requests
        return httpx2.Response(200, json={"access_token": f"token-{number}", "expires_in": 3600})

    def sync_handler(self, request: httpx2.Request) -> httpx2.Response:
        time.sleep(RACE_WINDOW_SECONDS)
        return self._issue(request)

    async def async_handler(self, request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(RACE_WINDOW_SECONDS)
        return self._issue(request)

    def provider(self) -> ClientCredentialsTokenProvider:
        return ClientCredentialsTokenProvider(
            client_id="fictional-client",
            client_secret="fictional-secret",
            base_url=BASE_URL,
            sync_httpx_args={"transport": httpx2.MockTransport(self.sync_handler)},
            async_httpx_args={"transport": httpx2.MockTransport(self.async_handler)},
        )


def _in_threads(count: int, work: Callable[[int], Any]) -> list[Any]:
    """Run ``work(index)`` in ``count`` threads that start together."""
    barrier = threading.Barrier(count)

    def run(index: int) -> Any:
        barrier.wait(10)
        return work(index)

    with ThreadPoolExecutor(max_workers=count) as pool:
        return list(pool.map(run, range(count)))


def _client(
    sync_handler: Callable[[httpx2.Request], httpx2.Response],
    async_handler: Callable[[httpx2.Request], Any] | None = None,
    auth: Any = None,
) -> SVIClient:
    return SVIClient(
        config=SVIConfig(
            base_url=BASE_URL,
            max_retries=0,
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": httpx2.MockTransport(sync_handler)},
            async_httpx_args={"transport": httpx2.MockTransport(async_handler or sync_handler)},
        ),
        auth=auth or StaticTokenProvider("fictional-token"),
    )


# ---------------------------------------------------------------------------
# (a) single-flight token refresh
# ---------------------------------------------------------------------------


def test_sixteen_threads_on_an_expired_provider_make_one_token_request() -> None:
    endpoint = _TokenEndpoint()
    provider = endpoint.provider()

    tokens = _in_threads(THREADS, lambda _index: provider.get_token())

    assert endpoint.requests == 1
    assert set(tokens) == {"token-1"}


def test_sixteen_tasks_on_an_expired_provider_make_one_token_request() -> None:
    endpoint = _TokenEndpoint()
    provider = endpoint.provider()

    async def scenario() -> list[str]:
        return list(await asyncio.gather(*(provider.get_token_async() for _ in range(THREADS))))

    tokens = shared_loop.run(scenario())

    assert endpoint.requests == 1
    assert set(tokens) == {"token-1"}


# ---------------------------------------------------------------------------
# (b) concurrent 401s refetch a bounded number of times
# ---------------------------------------------------------------------------

SIMULTANEOUS_401S = 8


class _RejectsFirstToken:
    """An API that answers 401 to ``token-1`` and 200 to any later token."""

    def __init__(self) -> None:
        self.rejected = 0
        self._lock = threading.Lock()

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        if request.headers["Authorization"] == "Bearer token-1":
            with self._lock:
                self.rejected += 1
            return httpx2.Response(401, json={"message": "token revoked"})
        return httpx2.Response(200, json={"items": [], "count": 0})

    def sync_handler(self, request: httpx2.Request) -> httpx2.Response:
        time.sleep(RACE_WINDOW_SECONDS)
        return self._answer(request)

    async def async_handler(self, request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(RACE_WINDOW_SECONDS)
        return self._answer(request)


def test_eight_simultaneous_401s_refetch_the_token_at_most_twice_in_threads() -> None:
    endpoint = _TokenEndpoint()
    api = _RejectsFirstToken()
    provider = endpoint.provider()
    assert provider.get_token() == "token-1"

    with _client(api.sync_handler, api.async_handler, auth=provider) as client:
        http = client.api.datahub._client.get_httpx_client()
        statuses = _in_threads(
            SIMULTANEOUS_401S, lambda _index: http.request("GET", "/documents/person").status_code
        )

    assert statuses == [200] * SIMULTANEOUS_401S
    assert api.rejected == SIMULTANEOUS_401S
    # One request fetched token-1 above. The 401s may add at most two more.
    assert 2 <= endpoint.requests <= 3


def test_eight_simultaneous_401s_refetch_the_token_at_most_twice_in_tasks() -> None:
    endpoint = _TokenEndpoint()
    api = _RejectsFirstToken()
    provider = endpoint.provider()

    async def scenario() -> list[int]:
        assert await provider.get_token_async() == "token-1"
        client = _client(api.sync_handler, api.async_handler, auth=provider)
        http = client.api.datahub._client.get_async_httpx_client()
        responses = await asyncio.gather(
            *(http.request("GET", "/documents/person") for _ in range(SIMULTANEOUS_401S))
        )
        await client.close_async()
        return [response.status_code for response in responses]

    statuses = shared_loop.run(scenario())

    assert statuses == [200] * SIMULTANEOUS_401S
    assert api.rejected == SIMULTANEOUS_401S
    assert 2 <= endpoint.requests <= 3


def test_a_late_401_for_an_old_token_keeps_the_fresh_token() -> None:
    """The slow request's 401 names token-1, and the provider holds token-2."""
    endpoint = _TokenEndpoint()
    provider = endpoint.provider()
    assert provider.get_token() == "token-1"
    provider.invalidate()
    assert provider.get_token() == "token-2"

    provider.invalidate_rejected("token-1")

    assert provider.get_token() == "token-2"
    assert endpoint.requests == 2

    provider.invalidate_rejected("token-2")

    assert provider.get_token() == "token-3"


def test_a_late_401_does_not_cost_a_third_token_request() -> None:
    """The stale 401 on the wire: one slow request is rejected after the others recovered."""
    endpoint = _TokenEndpoint()
    provider = endpoint.provider()
    assert provider.get_token() == "token-1"
    slow_may_answer = threading.Event()

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/slow") and request.headers["Authorization"].endswith("-1"):
            slow_may_answer.wait(10)
        if request.headers["Authorization"] == "Bearer token-1":
            return httpx2.Response(401, json={"message": "token revoked"})
        return httpx2.Response(200, json={"items": [], "count": 0})

    with _client(handler, auth=provider) as client:
        http = client.api.datahub._client.get_httpx_client()
        slow_status: list[int] = []
        slow = threading.Thread(
            target=lambda: slow_status.append(http.request("GET", "/slow").status_code)
        )
        slow.start()
        assert http.request("GET", "/fast").status_code == 200
        assert endpoint.requests == 2
        slow_may_answer.set()
        slow.join(10)

    assert slow_status == [200]
    assert endpoint.requests == 2


# ---------------------------------------------------------------------------
# (c) the deadline and no_retry scopes stay with their caller
# ---------------------------------------------------------------------------


def _scopes() -> tuple[float | None, bool]:
    return runtime._ACTIVE_DEADLINE.get(), runtime._NO_RETRY.get()


def test_deadline_and_no_retry_do_not_leak_between_threads() -> None:
    inside = threading.Event()
    release = threading.Event()
    seen: dict[str, tuple[float | None, bool]] = {}

    def scoped() -> None:
        with runtime._request_budget(30.0), runtime.no_retry():
            seen["scoped"] = _scopes()
            inside.set()
            release.wait(10)

    def bystander() -> None:
        inside.wait(10)
        seen["bystander"] = _scopes()
        release.set()

    threads = [threading.Thread(target=scoped), threading.Thread(target=bystander)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)

    assert seen["scoped"][0] is not None
    assert seen["scoped"][1] is True
    assert seen["bystander"] == (None, False)


def test_deadline_and_no_retry_do_not_leak_between_sibling_tasks() -> None:
    async def scenario() -> dict[str, tuple[float | None, bool]]:
        inside = asyncio.Event()
        release = asyncio.Event()
        seen: dict[str, tuple[float | None, bool]] = {}

        async def scoped() -> None:
            with runtime._request_budget(30.0), runtime.no_retry():
                seen["scoped"] = _scopes()
                inside.set()
                await release.wait()

        async def bystander() -> None:
            await inside.wait()
            seen["bystander"] = _scopes()
            release.set()

        await asyncio.gather(scoped(), bystander())
        seen["parent"] = _scopes()
        return seen

    seen = shared_loop.run(scenario())

    assert seen["scoped"][0] is not None
    assert seen["scoped"][1] is True
    assert seen["bystander"] == (None, False)
    assert seen["parent"] == (None, False)


def test_a_scope_opened_inside_to_thread_stays_in_that_call() -> None:
    """A pool thread is reused, so a scope it opened must not outlive the call."""

    def opens_a_scope() -> tuple[float | None, bool]:
        with runtime._request_budget(30.0), runtime.no_retry():
            return _scopes()

    async def scenario() -> list[tuple[float | None, bool]]:
        first = await asyncio.to_thread(opens_a_scope)
        caller = _scopes()
        # The default executor reuses the thread that ran ``opens_a_scope``.
        second = await asyncio.to_thread(_scopes)
        return [first, caller, second]

    first, caller, second = shared_loop.run(scenario())

    assert first[0] is not None
    assert first[1] is True
    assert caller == (None, False)
    assert second == (None, False)


def test_to_thread_inherits_the_callers_scope_and_a_bare_thread_does_not() -> None:
    """``asyncio.to_thread`` copies the context. ``threading.Thread`` starts empty."""

    async def scenario() -> tuple[tuple[float | None, bool], tuple[float | None, bool]]:
        bare: list[tuple[float | None, bool]] = []
        with runtime._request_budget(30.0), runtime.no_retry():
            inherited = await asyncio.to_thread(_scopes)
            thread = threading.Thread(target=lambda: bare.append(_scopes()))
            thread.start()
            thread.join(10)
        return inherited, bare[0]

    inherited, bare = shared_loop.run(scenario())

    assert inherited[0] is not None
    assert inherited[1] is True
    assert bare == (None, False)


def test_a_copied_context_does_not_write_back_to_its_origin() -> None:
    def opens_a_scope() -> None:
        runtime._NO_RETRY.set(True)
        runtime._ACTIVE_DEADLINE.set(1.0)

    contextvars.copy_context().run(opens_a_scope)

    assert _scopes() == (None, False)


# ---------------------------------------------------------------------------
# (d) preview isolation through the public service calls
# ---------------------------------------------------------------------------


class _Wire:
    """Records what reaches the transport."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self._lock = threading.Lock()

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        with self._lock:
            self.sent.append((request.method, request.url.path))
        return httpx2.Response(200, json=_document_payload(request.url.path.rsplit("/", 1)[-1]))


def test_a_preview_in_one_thread_leaves_eight_reading_threads_alone() -> None:
    wire = _Wire()
    client = _client(wire)
    in_preview = threading.Event()
    release = threading.Event()
    captured: list[Any] = []

    def previewer() -> None:
        with client.preview_next() as capture:
            in_preview.set()
            release.wait(10)
            client.documents.get(entity_type_name="person", document_id="previewed")
        captured.append(capture.captured)

    def reader(index: int) -> str:
        in_preview.wait(10)
        document = client.documents.get(entity_type_name="person", document_id=f"doc-{index}")
        assert document is not None
        return document.document_id

    thread = threading.Thread(target=previewer)
    thread.start()
    try:
        ids = _in_threads(8, reader)
    finally:
        release.set()
        thread.join(10)

    assert ids == [f"doc-{index}" for index in range(8)]
    assert sorted(path for _method, path in wire.sent) == sorted(
        f"/svi-datahub/documents/person/doc-{index}" for index in range(8)
    )
    assert captured[0] is not None
    assert "/documents/person/previewed?" in captured[0].url


def test_a_preview_in_one_task_leaves_eight_reading_tasks_alone() -> None:
    wire = _Wire()
    client = _client(wire)

    async def scenario() -> tuple[Any, list[str]]:
        in_preview = asyncio.Event()
        release = asyncio.Event()

        async def previewer() -> Any:
            with client.preview_next() as capture:
                in_preview.set()
                await release.wait()
                await client.documents.get_async(entity_type_name="person", document_id="previewed")
            return capture.captured

        async def reader(index: int) -> str:
            await in_preview.wait()
            document = await client.documents.get_async(
                entity_type_name="person", document_id=f"doc-{index}"
            )
            assert document is not None
            return document.document_id

        async def readers() -> list[str]:
            try:
                return list(await asyncio.gather(*(reader(index) for index in range(8))))
            finally:
                release.set()

        preview, ids = await asyncio.gather(previewer(), readers())
        await client.close_async()
        return preview, ids

    preview, ids = shared_loop.run(scenario())

    assert ids == [f"doc-{index}" for index in range(8)]
    assert sorted(path for _method, path in wire.sent) == sorted(
        f"/svi-datahub/documents/person/doc-{index}" for index in range(8)
    )
    assert preview is not None
    assert "/documents/person/previewed?" in preview.url


# ---------------------------------------------------------------------------
# (e) 32 parallel reads on one client get their own documents back
# ---------------------------------------------------------------------------

PARALLEL_READS = 32


def _document_payload(document_id: str) -> dict[str, Any]:
    return {
        "objectTypeName": "person",
        "objectTypeId": 100,
        "objectTypeVersion": 1,
        "id": document_id,
        "fieldValues": {"person_id": document_id, "name": f"name of {document_id}", "version": 1},
    }


def _slow_document_handler(request: httpx2.Request) -> httpx2.Response:
    document_id = request.url.path.rsplit("/", 1)[-1]
    # A later request answers sooner, so responses come back out of order.
    time.sleep(RACE_WINDOW_SECONDS * (1 + (PARALLEL_READS - int(document_id.split("-")[1])) % 4))
    return httpx2.Response(200, json=_document_payload(document_id))


async def _slow_document_handler_async(request: httpx2.Request) -> httpx2.Response:
    document_id = request.url.path.rsplit("/", 1)[-1]
    await asyncio.sleep(
        RACE_WINDOW_SECONDS * (1 + (PARALLEL_READS - int(document_id.split("-")[1])) % 4)
    )
    return httpx2.Response(200, json=_document_payload(document_id))


def test_thirty_two_threads_each_get_their_own_document() -> None:
    with _client(_slow_document_handler) as client:

        def read(index: int) -> tuple[str, Any]:
            document = client.documents.get(entity_type_name="person", document_id=f"doc-{index}")
            assert document is not None
            return document.document_id, document.fields["name"]

        results = _in_threads(PARALLEL_READS, read)

    assert results == [(f"doc-{i}", f"name of doc-{i}") for i in range(PARALLEL_READS)]


def test_thirty_two_tasks_each_get_their_own_document() -> None:
    async def scenario() -> list[tuple[str, Any]]:
        client = _client(_slow_document_handler, _slow_document_handler_async)

        async def read(index: int) -> tuple[str, Any]:
            document = await client.documents.get_async(
                entity_type_name="person", document_id=f"doc-{index}"
            )
            assert document is not None
            return document.document_id, document.fields["name"]

        results = list(await asyncio.gather(*(read(i) for i in range(PARALLEL_READS))))
        await client.close_async()
        return results

    results = shared_loop.run(scenario())

    assert results == [(f"doc-{i}", f"name of doc-{i}") for i in range(PARALLEL_READS)]


# ---------------------------------------------------------------------------
# (f) the tolerant-parsing log-once set
# ---------------------------------------------------------------------------


def test_sixteen_threads_parsing_one_unknown_enum_value_log_one_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    value = "VALUE_ONLY_TEST_CONCURRENCY_SENDS"
    with caplog.at_level(logging.WARNING, logger=_tolerant.__name__):
        returned = _in_threads(
            THREADS, lambda _index: _tolerant.unknown_enum("ConcurrencyProbeEnum", value)
        )

    assert returned == [value] * THREADS
    warnings = [record for record in caplog.records if "ConcurrencyProbeEnum" in record.message]
    assert len(warnings) == 1

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the universal preview entry points.

`SVIClient.preview_next()` / `SVIClient.preview()` should:

- Capture exactly one request from any handwritten SDK call.
- Reflect the same wire shape (method, URL, headers, body) that the
  live call would fire.
- Raise PreviewMultiCallError when the call fires more than one
  request.
- Raise PreviewNotCapturedError when the call fires zero requests.
- Leave the shared HTTPX clients and ``raise_on_unexpected_status`` alone.

The capture is a ``ContextVar`` interceptor that every SDK retrying
client consults before it sends. A preview in one thread or task no longer
swallows the requests of another, overlapping sessions no longer leave a bare
``httpx2.Client`` behind, ``client.custom`` and the SAS Logon clients send
nothing, and a preview fetches no token.

These tests use a real :class:`SVIClient` over ``httpx2.MockTransport``. No
network call is made.
"""

from __future__ import annotations

import asyncio
import threading
import warnings
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._client import SERVICE_DEFINITIONS
from sasvi._preview import RequestPreview
from sasvi._preview_runtime import (
    PreviewCapture,
    PreviewIncompleteError,
    PreviewMultiCallError,
    PreviewNotCapturedError,
    _MultiCallDetected,
    preview_session,
)
from sasvi._runtime import _REQUEST_INTERCEPTOR
from sasvi.auth import ClientCredentialsTokenProvider, StaticTokenProvider
from sasvi.errors import DocumentOperationError, SVIError, ValidationError

# ---------------------------------------------------------------------------
# Fixture: SVIClient stub
# ---------------------------------------------------------------------------


@pytest.fixture
def svi_client(monkeypatch: pytest.MonkeyPatch) -> SVIClient:
    """A real SVIClient pointed at a stub host. No network is ever touched."""

    env = {
        "SASVI_BASE_URL": "https://stub.example.test",
        "SASVI_USERNAME": "u",
        "SASVI_PASSWORD": "p",
        "SASVI_VERIFY_SSL": "0",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return SVIClient.from_env()


# ---------------------------------------------------------------------------
# preview_next() — single-call capture across domains
# ---------------------------------------------------------------------------


def test_preview_next_captures_search_request(svi_client: SVIClient) -> None:
    with svi_client.preview_next() as capture:
        svi_client.search.text("alpha").summary(limit=5)
    preview = capture.captured
    assert isinstance(preview, RequestPreview)
    assert preview.method == "POST"
    assert "/searches" in preview.path
    assert preview.body_dict is not None
    assert preview.body_dict["query"]["text"] == "alpha"


def test_preview_next_captures_alerts_request(svi_client: SVIClient) -> None:
    with svi_client.preview_next() as capture:
        svi_client.alerts.list(limit=3)
    preview = capture.captured
    assert isinstance(preview, RequestPreview)
    # Alerts list hits the alerts service base URL.
    assert preview.method in {"GET", "POST"}
    assert preview.path  # non-empty path


def test_preview_next_captures_documents_request(svi_client: SVIClient) -> None:
    with svi_client.preview_next() as capture:
        svi_client.documents.get(entity_type_name="alerts", document_id="alert-1")
    preview = capture.captured
    assert isinstance(preview, RequestPreview)
    assert "alert-1" in preview.path or "alert-1" in preview.url


# ---------------------------------------------------------------------------
# preview() — functional form
# ---------------------------------------------------------------------------


def test_preview_functional_returns_preview(svi_client: SVIClient) -> None:
    preview = svi_client.preview(
        svi_client.alerts.list,
        limit=3,
    )
    assert isinstance(preview, RequestPreview)
    assert preview.method in {"GET", "POST"}


def test_preview_renders_curl(svi_client: SVIClient) -> None:
    preview = svi_client.preview(svi_client.search.text("foo").summary)
    curl = preview.to_curl()
    assert curl.startswith("curl -X POST ")
    assert "stub.example.test" in curl
    assert "Bearer $SASVI_ACCESS_TOKEN" in curl


def test_preview_renders_httpx(svi_client: SVIClient) -> None:
    preview = svi_client.preview(svi_client.search.text("foo").summary)
    snippet = preview.to_httpx()
    assert "import httpx2" in snippet
    assert "response = httpx2.post(" in snippet
    # Snippet must compile as valid Python.
    compile(snippet, "<smoke>", "exec")


# ---------------------------------------------------------------------------
# Multi-call methods
# ---------------------------------------------------------------------------


def test_preview_next_multi_call_raises() -> None:
    """The capture answers the first request and flags a genuine second one."""
    # The first request records a RequestPreview and returns a stand-in
    # response (status 418) so the previewed method keeps running. A second
    # request lands with ``captured`` already set and raises the internal
    # ``_MultiCallDetected`` sentinel, which ``preview_session`` surfaces as
    # ``PreviewMultiCallError``. The public end-to-end multi-call flow is
    # covered in test_request_preview.
    capture = PreviewCapture()
    first = capture.intercept(
        method="post",
        url="/first",
        params=None,
        headers={"Authorization": "Bearer secret", "authorization": "x", "X-Op": "1"},
        json={},
        base_url="https://stub.example.test",
    )
    assert first.status_code == 418
    assert first.extensions["sasvi_preview_stub"] is True
    assert str(first.request.url) == "https://stub.example.test/first"
    assert capture.captured is not None
    assert capture.captured.headers == {"X-Op": "1"}
    with pytest.raises(_MultiCallDetected):
        capture.intercept(
            method="POST",
            url="/second",
            params=None,
            headers=None,
            json={},
            base_url="https://stub.example.test",
        )


# ---------------------------------------------------------------------------
# Zero-call methods
# ---------------------------------------------------------------------------


def test_preview_functional_raises_when_no_request_fires(
    svi_client: SVIClient,
) -> None:
    """A callable that doesn't fire a request triggers PreviewNotCapturedError."""

    with pytest.raises(PreviewNotCapturedError, match="nothing to preview"):
        svi_client.preview(lambda: None)


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------


def test_preview_session_ignores_its_namespace_argument() -> None:
    """The positional parameter is kept for old callers and is not read."""
    with preview_session(object()) as capture:
        pass
    assert capture.captured is None
    with preview_session() as capture:
        pass
    assert capture.captured is None
    assert _REQUEST_INTERCEPTOR.get() is None


# ---------------------------------------------------------------------------
# Explicit *_preview() companions match preview_next() output
# ---------------------------------------------------------------------------


def test_alerts_list_preview_matches_preview_next(svi_client: SVIClient) -> None:
    explicit = svi_client.alerts.list_preview(limit=3, queue_id="q-1")
    with svi_client.preview_next() as capture:
        svi_client.alerts.list(limit=3, queue_id="q-1")
    via_universal = capture.captured
    assert via_universal is not None
    assert explicit.method == via_universal.method
    assert explicit.path == via_universal.path
    assert explicit.query_params == via_universal.query_params


def test_alerts_create_preview_matches_preview_next(svi_client: SVIClient) -> None:
    kwargs = dict(domain_id="domain-1", actionable_entity=("Person", "person-1"))
    explicit = svi_client.alerts.create_preview(**kwargs)  # type: ignore[arg-type]
    with svi_client.preview_next() as capture:
        try:
            svi_client.alerts.create(**kwargs)  # type: ignore[arg-type]
        except Exception:
            # The handwritten create() wraps the response after the call;
            # the request itself was captured before that runs.
            pass
    via_universal = capture.captured
    assert via_universal is not None
    assert explicit.method == via_universal.method == "POST"
    assert explicit.path == via_universal.path
    assert explicit.body_dict is not None
    assert explicit.body_dict.keys() == (via_universal.body_dict or {}).keys()


def test_alerts_ingest_preview_renders_curl(svi_client: SVIClient) -> None:
    preview = svi_client.alerts.ingest_preview(
        layout="nested",
        body={"alertingEventsInNestedAlertingDataRep": []},
    )
    curl = preview.to_curl()
    assert curl.startswith("curl -X POST ")
    assert "/alertingEvents" in curl
    httpx_snippet = preview.to_httpx()
    assert "import httpx2" in httpx_snippet
    compile(httpx_snippet, "<smoke>", "exec")


# ---------------------------------------------------------------------------
# The preview is scoped to the caller and covers every SDK client
# ---------------------------------------------------------------------------


class _Wire:
    """Counts what reaches the transport."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self._lock = threading.Lock()

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        with self._lock:
            self.sent.append((request.method, request.url.path))
        if request.method == "DELETE":
            return httpx2.Response(204)
        return httpx2.Response(200, json={"items": [], "count": 0})


def _wired_client(wire: _Wire, auth: Any = None) -> SVIClient:
    transport = httpx2.MockTransport(wire)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=auth or StaticTokenProvider("token"),
    )


def test_preview_in_one_thread_does_not_swallow_another_threads_delete() -> None:
    wire = _Wire()
    client = _wired_client(wire)
    generated = client.api.datahub._client
    in_preview = threading.Event()
    release = threading.Event()
    results: dict[str, Any] = {}

    def previewer() -> None:
        with client.preview_next() as capture:
            in_preview.set()
            release.wait(5)
            client.alerts.list(limit=1)
        results["preview"] = capture.captured

    def worker() -> None:
        in_preview.wait(5)
        try:
            response = generated.get_httpx_client().request("DELETE", "/documents/person/42")
            results["worker"] = response.status_code
        except BaseException as exc:  # noqa: BLE001 - the old code raised a sentinel here
            results["worker"] = exc
        finally:
            release.set()

    threads = [threading.Thread(target=previewer), threading.Thread(target=worker)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)

    assert results["worker"] == 204
    assert wire.sent == [("DELETE", "/svi-datahub/documents/person/42")]
    assert isinstance(results["preview"], RequestPreview)


def test_preview_in_one_task_does_not_swallow_another_tasks_delete() -> None:
    wire = _Wire()
    client = _wired_client(wire)
    generated = client.api.datahub._client

    async def scenario() -> tuple[RequestPreview | None, int]:
        in_preview = asyncio.Event()
        release = asyncio.Event()

        async def previewer() -> RequestPreview | None:
            with client.preview_next() as capture:
                in_preview.set()
                await release.wait()
                await client.alerts.list_async(limit=1)
            return capture.captured

        async def worker() -> int:
            await in_preview.wait()
            try:
                response = await generated.get_async_httpx_client().request(
                    "DELETE", "/documents/person/42"
                )
                return response.status_code
            finally:
                release.set()

        return await asyncio.gather(previewer(), worker())

    preview, status = asyncio.run(scenario())
    assert status == 204
    assert wire.sent == [("DELETE", "/svi-datahub/documents/person/42")]
    assert isinstance(preview, RequestPreview)


def test_gather_inside_the_block_shares_the_capture() -> None:
    wire = _Wire()
    client = _wired_client(wire)

    async def scenario() -> None:
        with client.preview_next():
            await asyncio.gather(
                client.alerts.list_async(limit=1),
                client.alerts.list_async(limit=2),
            )

    with pytest.raises(PreviewMultiCallError):
        asyncio.run(scenario())
    assert wire.sent == []


def test_nested_session_shadows_the_outer_one() -> None:
    wire = _Wire()
    client = _wired_client(wire)
    with client.preview_next() as outer:
        with client.preview_next() as inner:
            client.alerts.list(limit=1)
        assert outer.captured is None
        client.search.text("alpha").summary(limit=5)
    assert inner.captured is not None and "/svi-alert" in inner.captured.base_url
    assert outer.captured is not None and outer.captured.method == "POST"
    assert wire.sent == []


def test_sessions_left_out_of_order_leave_nothing_installed() -> None:
    """The old restore block left a bare httpx2.Client behind here."""
    wire = _Wire()
    client = _wired_client(wire)
    generated = client.api.datahub._client
    before = generated.get_httpx_client()
    first, second = client.preview_next(), client.preview_next()
    first.__enter__()
    second.__enter__()
    first.__exit__(None, None, None)
    second.__exit__(None, None, None)

    assert _REQUEST_INTERCEPTOR.get() is None
    assert generated.get_httpx_client() is before
    assert before.request("DELETE", "/documents/person/42").status_code == 204
    assert wire.sent == [("DELETE", "/svi-datahub/documents/person/42")]


def test_request_in_an_ended_block_context_is_refused_not_dropped() -> None:
    wire = _Wire()
    client = _wired_client(wire)

    async def scenario() -> None:
        with client.preview_next():
            started = asyncio.Event()
            proceed = asyncio.Event()

            async def late() -> None:
                started.set()
                await proceed.wait()
                await client.alerts.list_async(limit=1)

            task = asyncio.create_task(late())
            await started.wait()
        proceed.set()
        await task

    with pytest.raises(SVIError, match="already ended"):
        asyncio.run(scenario())
    assert wire.sent == []


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_custom_endpoint_is_previewed_and_sends_nothing(mode: str) -> None:
    wire = _Wire()
    client = _wired_client(wire)
    if mode == "sync":
        preview = client.preview(client.custom.post, "/svi-custom/things", json={"a": 1})
    else:

        async def scenario() -> RequestPreview | None:
            with client.preview_next() as capture:
                await client.custom.post_async("/svi-custom/things", json={"a": 1})
            return capture.captured

        found = asyncio.run(scenario())
        assert found is not None
        preview = found
    assert wire.sent == []
    assert preview.method == "POST"
    assert preview.base_url == "https://viya.example.test"
    assert preview.path == "/svi-custom/things"
    assert preview.body_dict == {"a": 1}


def test_shared_clients_are_untouched_by_a_preview() -> None:
    wire = _Wire()
    client = _wired_client(wire)
    generated = client.api.sand._client
    sync_before = generated.get_httpx_client()
    async_before = generated.get_async_httpx_client()
    assert generated.raise_on_unexpected_status is True

    with client.preview_next():
        client.search.text("foo").summary(limit=1)
        assert generated.get_httpx_client() is sync_before
        assert generated.get_async_httpx_client() is async_before
        assert generated.raise_on_unexpected_status is True

    assert generated.get_httpx_client() is sync_before
    assert generated.get_async_httpx_client() is async_before
    assert generated.raise_on_unexpected_status is True


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_preview_fetches_no_token(mode: str) -> None:
    token_calls: list[str] = []

    def token_handler(request: httpx2.Request) -> httpx2.Response:
        token_calls.append(request.url.path)
        return httpx2.Response(200, json={"access_token": "cc", "expires_in": 3600})

    class _SasLogon:
        def __init__(self) -> None:
            self._sync = httpx2.Client(
                base_url="https://viya.example.test/SASLogon",
                transport=httpx2.MockTransport(token_handler),
            )
            self._async = httpx2.AsyncClient(
                base_url="https://viya.example.test/SASLogon",
                transport=httpx2.MockTransport(token_handler),
            )

        def get_httpx_client(self) -> httpx2.Client:
            return self._sync

        def get_async_httpx_client(self) -> httpx2.AsyncClient:
            return self._async

    provider = ClientCredentialsTokenProvider(
        client_id="client-id",
        client_secret="super-secret",
        base_url="https://viya.example.test",
    )
    provider._saslogon_client = _SasLogon()
    wire = _Wire()
    client = _wired_client(wire, auth=provider)

    if mode == "sync":
        with client.preview_next() as capture:
            client.alerts.list(limit=1)
    else:

        async def scenario() -> PreviewCapture:
            with client.preview_next() as inner:
                await client.alerts.list_async(limit=1)
            return inner

        capture = asyncio.run(scenario())

    assert capture.captured is not None
    assert "Authorization" not in capture.captured.headers
    assert token_calls == []
    assert wire.sent == []


def test_to_thread_bridged_async_method_is_captured() -> None:
    wire = _Wire()
    client = _wired_client(wire)

    async def scenario() -> RequestPreview | None:
        with client.preview_next() as capture:
            await client.admin.reference_lists.create_async(name="colours")
        return capture.captured

    preview = asyncio.run(scenario())
    assert preview is not None
    assert preview.method == "POST"
    assert wire.sent == []


@pytest.mark.parametrize("service_name", sorted(SERVICE_DEFINITIONS))
@pytest.mark.parametrize("mode", ["sync", "async"])
def test_every_registered_service_sends_nothing_under_preview(service_name: str, mode: str) -> None:
    """Coverage comes from the retrying client itself, not from a list of services."""
    wire = _Wire()
    client = _wired_client(wire)
    generated = client._generated_clients[service_name]

    if mode == "sync":
        with client.preview_next() as capture:
            response = generated.get_httpx_client().request("DELETE", "/things/1")
    else:

        async def scenario() -> tuple[PreviewCapture, httpx2.Response]:
            with client.preview_next() as inner:
                answered = await generated.get_async_httpx_client().request("DELETE", "/things/1")
            return inner, answered

        capture, response = asyncio.run(scenario())

    assert wire.sent == []
    assert response.status_code == 418
    assert capture.captured is not None
    assert capture.captured.path == "/things/1"
    assert capture.captured.base_url.endswith(SERVICE_DEFINITIONS[service_name].default_path)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_direct_send_and_stream_are_intercepted(mode: str) -> None:
    wire = _Wire()
    client = _wired_client(wire)
    generated = client.api.files._client

    if mode == "sync":
        http = generated.get_httpx_client()
        with client.preview_next() as capture:
            with http.stream("POST", "/files", json={"a": 1}) as response:
                assert response.status_code == 418
    else:

        async def scenario() -> PreviewCapture:
            http = generated.get_async_httpx_client()
            with client.preview_next() as inner:
                async with http.stream("POST", "/files", json={"a": 1}) as response:
                    assert response.status_code == 418
            return inner

        capture = asyncio.run(scenario())

    assert wire.sent == []
    assert capture.captured is not None
    assert capture.captured.body_dict == {"a": 1}
    assert capture.captured.path == "/files/files"
    assert "authorization" not in {key.lower() for key in capture.captured.headers}


# ---------------------------------------------------------------------------
# A captured prerequisite read is never returned as the write
# ---------------------------------------------------------------------------

_ENTITY_TYPE = {
    "name": "investigation",
    "type": "MANAGED",
    "fields": [
        {"name": "status", "type": "STRING", "fieldType": "STRING"},
        {"name": "summary", "type": "STRING", "fieldType": "STRING"},
    ],
}
_DOCUMENT = {
    "objectTypeName": "investigation",
    "id": "doc-1",
    "fieldValues": {"status": "OPEN"},
    "version": 1,
}


class _DocumentWire(_Wire):
    """Serves one entity type and one document; refuses everything under preview."""

    def __init__(self) -> None:
        super().__init__()
        self.previewing = False

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        assert not self.previewing, f"{request.method} {request.url.path} left the process"
        with self._lock:
            self.sent.append((request.method, request.url.path))
        if "storedObjects" in request.url.path:
            return httpx2.Response(200, json=_ENTITY_TYPE)
        return httpx2.Response(200, json=_DOCUMENT)


def test_preview_of_a_fetch_then_update_flow_raises_rather_than_returning_the_read() -> None:
    """``Document.update`` reads entity metadata first, then builds the PATCH.

    Under preview the metadata read gets the stand-in response, the update
    raises while validating against it, and the read was returned as the
    request ``update`` would send.
    """
    wire = _DocumentWire()
    client = _wired_client(wire)
    document = client.documents.get(entity_type_name="investigation", document_id="doc-1")
    wire.previewing = True

    with pytest.raises(PreviewIncompleteError, match="prerequisite") as info:
        client.preview(document.update, {"status": "CLOSED"})

    assert info.value.captured.method == "GET"
    assert info.value.captured.path.endswith("/admin/storedObjects")
    assert isinstance(info.value.__cause__, DocumentOperationError)
    assert "captured GET" in str(info.value)


def test_async_preview_of_a_fetch_then_update_flow_raises_rather_than_returning_the_read() -> None:
    wire = _DocumentWire()
    client = _wired_client(wire)

    async def scenario() -> None:
        document = await client.documents.get_async(
            entity_type_name="investigation", document_id="doc-1"
        )
        wire.previewing = True
        with client.preview_next():
            await document.update_async({"status": "CLOSED"})

    with pytest.raises(PreviewIncompleteError) as info:
        asyncio.run(scenario())

    assert info.value.captured.method == "GET"
    assert info.value.captured.path.endswith("/admin/storedObjects")


def test_preview_still_returns_a_captured_write_that_raises_afterwards(
    svi_client: SVIClient,
) -> None:
    """A single-request write whose wrapper chokes on the stand-in still previews."""
    preview = svi_client.preview(
        svi_client.alerts.create,
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
    )
    assert preview.method == "POST"
    assert preview.path.endswith("/alertingEvents")


# ---------------------------------------------------------------------------
# preview() names the fix for an *_async callable
# ---------------------------------------------------------------------------


def test_preview_of_an_async_method_says_to_await_inside_preview_next(
    svi_client: SVIClient,
) -> None:
    """The coroutine was created and dropped, so the error said no request fired."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        with pytest.raises(ValidationError, match="await list_async") as info:
            svi_client.preview(svi_client.alerts.list_async, limit=1)
    assert "preview_next" in str(info.value)
    assert _REQUEST_INTERCEPTOR.get() is None

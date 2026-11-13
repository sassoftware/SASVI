# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: the deadline bounds a slow read, and a stray timeout is not one.

Sync ``request_deadline_seconds`` only capped the per-phase HTTPX timeouts, and
a read timeout restarts with every chunk. A server sending one byte every 0.4 s
under a 1.0 s deadline returned after 4.4 s. The body is now read chunk by
chunk whenever a deadline is active, and the clock is checked between chunks.

Async mapped every builtin ``TimeoutError`` to ``DeadlineExceededError``, so a
token provider whose keyring timed out produced "Request deadline of Nones
exhausted" with ``outcome_unknown=True`` for a request that was never sent.
Sync leaked the raw ``TimeoutError``.
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import AsyncIterator, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx2
import pytest

import sasvi._runtime as runtime
from sasvi import SVIClient, SVIConfig
from sasvi._runtime import RetryingAsyncClient, RetryingClient
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    DeadlineExceededError,
    NetworkError,
    ResponseTooLargeError,
    SVIError,
    TLSError,
)

BASE_URL = "https://viya.example.test"
_KINDS = ["sync", "async"]


class _SlowBody(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    """A body that arrives one chunk every ``pause`` seconds."""

    def __init__(self, chunks: int, pause: float) -> None:
        self._chunks = chunks
        self._pause = pause

    def __iter__(self) -> Iterator[bytes]:
        for _ in range(self._chunks):
            time.sleep(self._pause)
            yield b"x"

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for _ in range(self._chunks):
            await asyncio.sleep(self._pause)
            yield b"x"


def _slow_handler(chunks: int, pause: float, status: int = 200) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status, stream=_SlowBody(chunks, pause))

    return handler


def _settings(handler: Any, **overrides: Any) -> dict[str, Any]:
    settings: dict[str, Any] = {
        "transport": httpx2.MockTransport(handler),
        "max_retries": 0,
        "retry_statuses": frozenset({503}),
        "retry_methods": frozenset({"GET", "PUT"}),
        "retry_backoff_seconds": 0.0,
    }
    settings.update(overrides)
    return settings


def _send(kind: str, settings: dict[str, Any], method: str = "GET", **kwargs: Any) -> Any:
    """Return the response, or the exception the request raised."""
    if kind == "sync":
        with RetryingClient(**settings) as client:
            try:
                return client.request(method, f"{BASE_URL}/slow", **kwargs)
            except Exception as exc:  # noqa: BLE001 - the failure is the observation
                return exc

    async def run() -> Any:
        async with RetryingAsyncClient(**settings) as client:
            try:
                return await client.request(method, f"{BASE_URL}/slow", **kwargs)
            except Exception as exc:  # noqa: BLE001 - the failure is the observation
                return exc

    return asyncio.run(run())


@pytest.mark.parametrize("kind", _KINDS)
def test_a_trickling_body_stops_at_the_deadline(kind: str) -> None:
    settings = _settings(_slow_handler(chunks=40, pause=0.05), request_deadline_seconds=0.2)

    started = time.monotonic()
    result = _send(kind, settings)
    elapsed = time.monotonic() - started

    assert isinstance(result, DeadlineExceededError)
    assert result.outcome_unknown is True
    assert result.deadline_seconds == 0.2
    # The whole body takes 2 s. One chunk wait past the deadline is the bound.
    assert elapsed < 1.0


def test_sync_deadline_error_names_the_status_and_the_attempt() -> None:
    settings = _settings(_slow_handler(chunks=40, pause=0.05), request_deadline_seconds=0.2)

    result = _send("sync", settings)

    assert isinstance(result, DeadlineExceededError)
    assert result.status_code == 200
    assert result.attempts == 1


@pytest.mark.parametrize("kind", _KINDS)
def test_the_deadline_bounds_the_read_with_no_size_cap(kind: str) -> None:
    settings = _settings(
        _slow_handler(chunks=40, pause=0.05),
        request_deadline_seconds=0.2,
        max_response_bytes=None,
    )

    assert isinstance(_send(kind, settings), DeadlineExceededError)


@pytest.mark.parametrize("kind", _KINDS)
def test_the_size_cap_still_holds_under_a_deadline(kind: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, stream=_SlowBody(chunks=64, pause=0.0))

    settings = _settings(handler, request_deadline_seconds=30.0, max_response_bytes=16)

    assert isinstance(_send(kind, settings), ResponseTooLargeError)


@pytest.mark.parametrize("kind", _KINDS)
def test_a_body_inside_the_deadline_is_returned_whole(kind: str) -> None:
    settings = _settings(_slow_handler(chunks=4, pause=0.0), request_deadline_seconds=30.0)

    result = _send(kind, settings)

    assert isinstance(result, httpx2.Response)
    assert result.content == b"xxxx"


@pytest.mark.parametrize("kind", _KINDS)
def test_a_caller_stream_is_left_alone_under_a_deadline(kind: str) -> None:
    """``stream=True`` hands the body to the caller, so the SDK must not read it."""
    settings = _settings(_slow_handler(chunks=3, pause=0.0), request_deadline_seconds=30.0)
    request = httpx2.Request("GET", f"{BASE_URL}/slow")

    if kind == "sync":
        with RetryingClient(**settings) as client:
            token = runtime._ACTIVE_DEADLINE.set(time.monotonic() + 30.0)
            try:
                response = client.send(request, stream=True)
            finally:
                runtime._ACTIVE_DEADLINE.reset(token)
            assert response.is_stream_consumed is False
            response.close()
        return

    async def run() -> None:
        async with RetryingAsyncClient(**settings) as client:
            token = runtime._ACTIVE_DEADLINE.set(time.monotonic() + 30.0)
            try:
                response = await client.send(request, stream=True)
            finally:
                runtime._ACTIVE_DEADLINE.reset(token)
            assert response.is_stream_consumed is False
            await response.aclose()

    asyncio.run(run())


def test_the_slow_read_failure_writes_a_final_log_line(monkeypatch: pytest.MonkeyPatch) -> None:
    outcomes: list[str] = []
    monkeypatch.setattr(
        runtime,
        "log_http_transport_error",
        lambda *_args, outcome, **_kwargs: outcomes.append(outcome),
    )
    settings = _settings(_slow_handler(chunks=40, pause=0.05), request_deadline_seconds=0.2)

    assert isinstance(_send("sync", settings), DeadlineExceededError)
    assert outcomes == ["final:error"]


# ---------------------------------------------------------------------------
# A real socket: MockTransport never enforces a timeout, a loopback server does.
# ---------------------------------------------------------------------------


class _DripHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    body = b'{"a":"bbbb"}'
    pause = 0.2

    def log_message(self, *args: Any) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()
        for byte in self.body:
            try:
                self.wfile.write(bytes([byte]))
                self.wfile.flush()
            except OSError:
                return
            time.sleep(self.pause)


@pytest.fixture
def drip_server() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _DripHandler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def test_sync_drip_over_a_socket_stops_near_the_deadline(
    drip_server: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SASVI_ALLOW_INSECURE", "1")
    client = SVIClient(
        config=SVIConfig(
            base_url=drip_server, request_deadline_seconds=0.5, timeout=1.0, max_retries=0
        ),
        auth=StaticTokenProvider("fictional-token"),
        echo_connection=False,
    )

    started = time.monotonic()
    with client, pytest.raises(DeadlineExceededError) as caught:
        client.api.datahub._client.get_httpx_client().get("/drip")
    elapsed = time.monotonic() - started

    # The full body takes 2.4 s. The bound is the deadline plus one read wait,
    # and each read wait here is one 0.2 s drip.
    assert elapsed < 1.5
    assert caught.value.outcome_unknown is True
    assert caught.value.status_code == 200


# ---------------------------------------------------------------------------
# A builtin TimeoutError that is not the deadline
# ---------------------------------------------------------------------------


class _TimingOutProvider:
    """A provider whose local credential store times out."""

    def __init__(self, error: BaseException) -> None:
        self._error = error

    def get_token(self) -> str:
        raise self._error

    async def get_token_async(self) -> str:
        raise self._error


def _provider_client(error: BaseException, calls: list[str], **config: Any) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        return httpx2.Response(200, json={})

    return SVIClient(
        config=SVIConfig(
            base_url=BASE_URL,
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
            async_httpx_args={"transport": httpx2.MockTransport(handler)},
            **config,
        ),
        auth=_TimingOutProvider(error),
        echo_connection=False,
    )


def _call(client: SVIClient, kind: str, method: str) -> BaseException:
    generated = client.api.datahub._client
    try:
        if kind == "sync":
            generated.get_httpx_client().request(method, "/x")
        else:
            asyncio.run(generated.get_async_httpx_client().request(method, "/x"))
    except BaseException as exc:  # noqa: BLE001 - a leaked builtin is the old bug
        return exc
    raise AssertionError("the request should have failed")


@pytest.mark.parametrize(
    "error", [TimeoutError("keyring backend timed out"), OSError("keyring socket closed")]
)
@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize("kind", _KINDS)
def test_a_provider_timeout_is_a_request_that_never_left(
    kind: str, method: str, error: BaseException
) -> None:
    calls: list[str] = []
    client = _provider_client(error, calls, max_retries=0)

    failure = _call(client, kind, method)

    assert isinstance(failure, NetworkError)
    assert not isinstance(failure, DeadlineExceededError)
    assert failure.outcome_unknown is False
    assert "token" in str(failure).lower()
    assert "None" not in str(failure)
    assert calls == []


@pytest.mark.parametrize("kind", _KINDS)
def test_a_provider_timeout_under_a_deadline_is_still_not_the_deadline(kind: str) -> None:
    calls: list[str] = []
    client = _provider_client(
        TimeoutError("keyring backend timed out"),
        calls,
        max_retries=0,
        request_deadline_seconds=30.0,
    )

    failure = _call(client, kind, "POST")

    assert isinstance(failure, NetworkError)
    assert failure.outcome_unknown is False


@pytest.mark.parametrize("kind", _KINDS)
def test_a_provider_tls_failure_stays_a_tls_failure(kind: str) -> None:
    import ssl

    client = _provider_client(ssl.SSLError("certificate verify failed"), [], max_retries=2)

    assert isinstance(_call(client, kind, "GET"), TLSError)


@pytest.mark.parametrize("kind", _KINDS)
def test_a_stray_timeout_in_the_transport_is_final_and_typed(
    kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    outcomes: list[str] = []
    monkeypatch.setattr(
        runtime,
        "log_http_transport_error",
        lambda *_args, outcome, **_kwargs: outcomes.append(outcome),
    )

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        raise TimeoutError("local hook timed out")

    failure = _send(kind, _settings(handler, max_retries=2))

    assert isinstance(failure, SVIError)
    assert isinstance(failure, NetworkError)
    assert not isinstance(failure, DeadlineExceededError)
    assert "None" not in str(failure)
    # Final: a GET is retryable, and this was still sent once.
    assert calls == ["GET"]
    assert outcomes == ["final:error"]


def test_an_elapsed_async_deadline_is_still_a_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    outcomes: list[str] = []
    monkeypatch.setattr(
        runtime,
        "log_http_transport_error",
        lambda *_args, outcome, **_kwargs: outcomes.append(outcome),
    )

    async def handler(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        return httpx2.Response(200, json={})

    failure = _send("async", _settings(handler, request_deadline_seconds=0.05))

    assert isinstance(failure, DeadlineExceededError)
    assert failure.outcome_unknown is True
    assert outcomes == ["final:error"]


# The budget running out between an uncertain attempt and its retry keeps
# the uncertainty, and a deadline that fires mid-body is not chained from itself.
def _lost_response_handler(calls: list[int]) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(1)
        raise httpx2.ReadTimeout("response lost after the server got the PUT", request=request)

    return handler


def test_a_deadline_after_an_uncertain_attempt_keeps_outcome_unknown() -> None:
    calls: list[int] = []
    client = RetryingClient(
        **_settings(
            _lost_response_handler(calls),
            max_retries=2,
            retry_backoff_seconds=0.05,
            request_deadline_seconds=0.3,
        )
    )
    # The sleep wakes late, so the next attempt begins after the deadline.
    client._sleep = lambda delay: time.sleep(delay + 0.3)  # type: ignore[method-assign]
    with pytest.raises(DeadlineExceededError) as excinfo:
        client.request("PUT", f"{BASE_URL}/documents/person/1", content=b"replace-all")
    assert len(calls) == 1
    assert excinfo.value.outcome_unknown is True


def test_an_async_deadline_after_an_uncertain_attempt_keeps_outcome_unknown() -> None:
    calls: list[int] = []

    async def run() -> DeadlineExceededError:
        client = RetryingAsyncClient(
            **_settings(
                _lost_response_handler(calls),
                max_retries=2,
                retry_backoff_seconds=0.05,
                request_deadline_seconds=0.3,
            )
        )

        async def late(delay: float) -> None:
            await asyncio.sleep(delay + 0.3)

        client._sleep = late  # type: ignore[method-assign]
        with pytest.raises(DeadlineExceededError) as excinfo:
            await client.request("PUT", f"{BASE_URL}/documents/person/1", content=b"replace-all")
        return excinfo.value

    error = asyncio.run(run())
    assert len(calls) == 1
    assert error.outcome_unknown is True


def test_a_deadline_that_fires_mid_body_is_not_its_own_cause() -> None:
    client = RetryingClient(**_settings(_slow_handler(5, 0.2), request_deadline_seconds=0.3))
    with pytest.raises(DeadlineExceededError) as excinfo:
        client.request("GET", f"{BASE_URL}/x")
    assert excinfo.value.__cause__ is not excinfo.value
    assert excinfo.value.outcome_unknown is True

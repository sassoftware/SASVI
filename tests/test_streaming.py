# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for ``sasvi._streaming`` and the hardened clients' ``stream``."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx2
import pytest

from sasvi._runtime import RetryingAsyncClient, RetryingClient, _call_timeout
from sasvi._streaming import ERROR_BODY_BYTES, checked_stream, checked_stream_async
from sasvi.errors import AdminOperationError, NetworkError, ResponseTooLargeError
from tests import shared_loop

_POLICY: dict[str, Any] = {
    "max_retries": 0,
    "retry_statuses": frozenset({503}),
    "retry_methods": frozenset({"GET"}),
    "retry_backoff_seconds": 0.0,
}


def _clients(handler: Any, *, max_bytes: int | None = None) -> tuple[Any, Any]:
    transport = httpx2.MockTransport(handler)
    kwargs = {"transport": transport, "base_url": "https://t.example", **_POLICY}
    return (
        RetryingClient(max_response_bytes=max_bytes, **kwargs),
        RetryingAsyncClient(max_response_bytes=max_bytes, **kwargs),
    )


def _read(mode: str, sync_client: Any, async_client: Any, **kwargs: Any) -> bytes:
    """Read ``GET /x`` through checked_stream on the client for ``mode``."""
    options: dict[str, Any] = {
        "method": "GET",
        "url": "/x",
        "max_bytes": kwargs.pop("max_bytes", None),
        "failure": lambda status, body: AdminOperationError(
            f"failed {status} {len(body)}", status_code=status
        ),
    }
    if mode == "sync":
        with checked_stream(lambda: sync_client.stream("GET", "/x"), **options) as body:
            return b"".join(body.iter_bytes(4))

    async def run() -> bytes:
        async with checked_stream_async(
            lambda: async_client.stream("GET", "/x"), **options
        ) as body:
            return b"".join([chunk async for chunk in body.iter_bytes_async(4)])

    return shared_loop.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_call_timeout_reaches_a_stream(mode: str) -> None:
    """``stream`` ignored ``_call_timeout`` and ran under the client default."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, content=b"ok")

    sync_client, async_client = _clients(handler)
    with _call_timeout(12.5):
        assert _read(mode, sync_client, async_client) == b"ok"
    assert seen[0].extensions["timeout"]["read"] == 12.5


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_failed_status_raises_the_callers_error_with_a_capped_body(mode: str) -> None:
    body = b"x" * (ERROR_BODY_BYTES * 3)
    sync_client, async_client = _clients(lambda request: httpx2.Response(500, content=body))

    with pytest.raises(AdminOperationError, match=f"failed 500 {ERROR_BODY_BYTES}$"):
        _read(mode, sync_client, async_client)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_cap_stops_an_undeclared_body(mode: str) -> None:
    class _Chunks(httpx2.SyncByteStream, httpx2.AsyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield from [b"abcd"] * 4

        async def __aiter__(self) -> AsyncIterator[bytes]:
            for chunk in [b"abcd"] * 4:
                yield chunk

    sync_client, async_client = _clients(lambda request: httpx2.Response(200, stream=_Chunks()))
    with pytest.raises(ResponseTooLargeError):
        _read(mode, sync_client, async_client, max_bytes=10)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_transport_failure_on_open_is_the_sdks_error(mode: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused", request=request)

    sync_client, async_client = _clients(handler)
    with pytest.raises(NetworkError):
        _read(mode, sync_client, async_client)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_transport_failure_mid_read_is_the_sdks_error(mode: str) -> None:
    class _Broken(httpx2.SyncByteStream, httpx2.AsyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"abcd"
            raise httpx2.ReadError("reset")

        async def __aiter__(self) -> AsyncIterator[bytes]:
            yield b"abcd"
            raise httpx2.ReadError("reset")

    sync_client, async_client = _clients(lambda request: httpx2.Response(200, stream=_Broken()))
    with pytest.raises(NetworkError):
        _read(mode, sync_client, async_client)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A body that can be sent only once is never resent.

The retry loop and the 401 re-authentication both send the same request
again. For an iterator, a generator or a stream that cannot rewind, the second
send carried whatever was left of the body, often nothing, and a replacing PUT
returned 200 with an empty body. A generator could also leak a raw
``httpx2.StreamConsumed``. Bytes, paths and seekable files still retry.
"""

from __future__ import annotations

import asyncio
import io
import logging
from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._document_runtime_files import _UploadBody
from sasvi.auth import StaticTokenProvider
from sasvi.errors import NetworkError


class _RotatingTokens:
    """A provider that hands out a new token after each invalidation."""

    def __init__(self) -> None:
        self.issued = 0

    def get_token(self) -> str:
        return f"token-{self.issued}"

    async def get_token_async(self) -> str:
        return self.get_token()

    def invalidate(self) -> None:
        self.issued += 1


def _client(
    handler: Callable[[httpx2.Request], httpx2.Response], auth: object | None = None
) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        max_retries=2,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=auth or StaticTokenProvider("token"))  # type: ignore[arg-type]


def _recording(
    statuses: list[int],
) -> tuple[list[bytes], Callable[[httpx2.Request], httpx2.Response]]:
    bodies: list[bytes] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(request.read())
        status = statuses[min(len(bodies), len(statuses)) - 1]
        return httpx2.Response(status, json={})

    return bodies, handler


def _chunks() -> Iterator[bytes]:
    yield b"hello"
    yield b"world"


async def _async_chunks() -> AsyncIterator[bytes]:
    yield b"hello"
    yield b"world"


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(lambda: iter([b"hello", b"world"]), id="iterator"),
        pytest.param(_chunks, id="generator"),
        pytest.param(lambda: io.BufferedReader(io.BytesIO(b"helloworld")), id="stream"),
    ],
)
def test_a_one_shot_body_is_not_resent_after_a_retryable_status(content) -> None:
    bodies, handler = _recording([503, 200])
    with _client(handler) as client:
        response = client.custom.put("/x", content=content())
    assert bodies == [b"helloworld"]
    assert response.status_code == 503


def test_an_async_one_shot_body_is_not_resent_after_a_retryable_status() -> None:
    bodies, handler = _recording([503, 200])

    async def run() -> httpx2.Response:
        async with _client(handler) as client:
            return await client.custom.put_async("/x", content=_async_chunks())

    response = asyncio.run(run())
    assert bodies == [b"helloworld"]
    assert response.status_code == 503


def test_a_one_shot_body_is_not_resent_after_a_lost_response() -> None:
    sends: list[bytes] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sends.append(request.read())
        raise httpx2.ReadError("connection dropped mid-response", request=request)

    with _client(handler) as client, pytest.raises(NetworkError) as excinfo:
        client.custom.put("/x", content=_chunks())
    assert len(sends) == 1
    assert excinfo.value.outcome_unknown is True


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(lambda: b"helloworld", id="bytes"),
        pytest.param(lambda: _UploadBody(io.BytesIO(b"helloworld")), id="seekable-upload"),
    ],
)
def test_a_replayable_body_is_still_retried_with_the_same_bytes(content) -> None:
    bodies, handler = _recording([503, 200])
    with _client(handler) as client:
        response = client.custom.put("/x", content=content())
    assert bodies == [b"helloworld", b"helloworld"]
    assert response.status_code == 200


def _auth_handler(seen: list[tuple[str, bytes]]) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append((request.headers["Authorization"], request.read()))
        if request.headers["Authorization"] == "Bearer token-0":
            return httpx2.Response(401, json={})
        return httpx2.Response(200, json={})

    return handler


def test_a_401_returns_to_the_caller_when_the_body_is_spent(
    caplog: pytest.LogCaptureFixture,
) -> None:
    seen: list[tuple[str, bytes]] = []
    with (
        caplog.at_level(logging.WARNING, logger="sasvi.auth"),
        _client(_auth_handler(seen), auth=_RotatingTokens()) as client,
    ):
        response = client.custom.put("/x", content=_chunks())
    assert response.status_code == 401
    assert seen == [("Bearer token-0", b"helloworld")]
    assert "cannot be sent again" in caplog.text


def test_an_async_401_returns_to_the_caller_when_the_body_is_spent() -> None:
    seen: list[tuple[str, bytes]] = []

    async def run() -> httpx2.Response:
        async with _client(_auth_handler(seen), auth=_RotatingTokens()) as client:
            return await client.custom.put_async("/x", content=_async_chunks())

    response = asyncio.run(run())
    assert response.status_code == 401
    assert seen == [("Bearer token-0", b"helloworld")]


def test_a_401_with_a_replayable_body_is_retried_with_a_fresh_token() -> None:
    seen: list[tuple[str, bytes]] = []
    with _client(_auth_handler(seen), auth=_RotatingTokens()) as client:
        response = client.custom.put("/x", content=b"helloworld")
    assert response.status_code == 200
    assert seen == [("Bearer token-0", b"helloworld"), ("Bearer token-1", b"helloworld")]


class _Unseekable(io.RawIOBase):
    """A readable stream that cannot rewind: a pipe, a socket, another response."""

    def __init__(self, data: bytes) -> None:
        self._buffer = io.BytesIO(data)

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return False

    def seek(self, *args: object) -> int:
        raise io.UnsupportedOperation("seek")

    def readinto(self, target: Any) -> int:
        data = self._buffer.read(len(target))
        target[: len(data)] = data
        return len(data)


# A multipart part backed by an unseekable stream is one-shot too.
def test_an_unseekable_multipart_part_is_not_resent_after_a_retryable_status() -> None:
    bodies, handler = _recording([503, 200])
    with _client(handler) as client:
        response = client.custom.put(
            "/x", files={"file": ("payload.bin", _Unseekable(b"PAYLOAD-BYTES"))}
        )
    assert len(bodies) == 1
    assert b"PAYLOAD-BYTES" in bodies[0]
    assert response.status_code == 503


def test_an_async_unseekable_multipart_part_is_not_resent_after_a_retryable_status() -> None:
    bodies, handler = _recording([503, 200])

    async def run() -> httpx2.Response:
        async with _client(handler) as client:
            return await client.custom.put_async(
                "/x", files=[("file", ("payload.bin", _Unseekable(b"PAYLOAD-BYTES")))]
            )

    response = asyncio.run(run())
    assert len(bodies) == 1
    assert response.status_code == 503


def test_an_unseekable_multipart_part_returns_the_401_to_the_caller() -> None:
    seen: list[tuple[str, bytes]] = []
    with _client(_auth_handler(seen), auth=_RotatingTokens()) as client:
        response = client.custom.put("/x", files={"file": _Unseekable(b"PAYLOAD-BYTES")})
    assert response.status_code == 401
    assert len(seen) == 1 and b"PAYLOAD-BYTES" in seen[0][1]


@pytest.mark.parametrize(
    "part",
    [
        pytest.param(lambda: b"PAYLOAD-BYTES", id="bytes"),
        pytest.param(lambda: io.BytesIO(b"PAYLOAD-BYTES"), id="seekable"),
    ],
)
def test_a_replayable_multipart_part_is_still_retried_with_the_same_bytes(part) -> None:
    bodies, handler = _recording([503, 200])
    with _client(handler) as client:
        response = client.custom.put("/x", files={"file": ("payload.bin", part())})
    assert len(bodies) == 2
    assert all(b"PAYLOAD-BYTES" in body for body in bodies)
    assert response.status_code == 200

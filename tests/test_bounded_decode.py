# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A compressed body is decoded in pieces the response cap bounds.

HTTPX decoded a whole raw chunk before the budget saw it, so one 64 KiB socket
read of a highly compressible body allocated up to about 66 MiB under a 32 KiB
``max_response_bytes``. The SDK now drives ``zlib`` itself for gzip and deflate
bodies under a cap, with each decoded piece no larger than the room left.
"""

from __future__ import annotations

import asyncio
import gzip
import zlib
from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any

import httpx2
import pytest

import sasvi._runtime as runtime
from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import ResponseTooLargeError, SVIError

CAP = 32 * 1024
MODES = ["sync", "async"]


class _OneChunk(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    """A raw body handed over in one piece, as one socket read would."""

    def __init__(self, raw: bytes, *, pieces: int = 1) -> None:
        self._raw = raw
        self._pieces = pieces

    def _chunks(self) -> list[bytes]:
        size = max(1, len(self._raw) // self._pieces)
        return [self._raw[i : i + size] for i in range(0, len(self._raw), size)]

    def __iter__(self) -> Iterator[bytes]:
        yield from self._chunks()

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for chunk in self._chunks():
            yield chunk


def _client(handler: Callable[[httpx2.Request], httpx2.Response], **config: Any) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    settings: dict[str, Any] = {"max_retries": 0, "max_response_bytes": CAP}
    settings.update(config)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
            **settings,
        ),
        auth=StaticTokenProvider("t"),
        echo_connection=False,
    )


def _get(client: SVIClient, mode: str) -> httpx2.Response:
    if mode == "async":

        async def run() -> httpx2.Response:
            return await client.custom.get_async("/x")

        return asyncio.run(run())
    return client.custom.get("/x")


def _encoded(encoding: str, body: bytes) -> bytes:
    if encoding == "gzip":
        return gzip.compress(body)
    if encoding == "deflate":
        return zlib.compress(body)
    raw = zlib.compressobj(wbits=-zlib.MAX_WBITS)
    return raw.compress(body) + raw.flush()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("encoding", "header"),
    [("gzip", "gzip"), ("gzip", "x-gzip"), ("deflate", "deflate"), ("raw-deflate", "deflate")],
)
def test_a_compressed_body_under_the_cap_is_decoded_whole(
    mode: str, encoding: str, header: str
) -> None:
    body = bytes(range(256)) * 100
    raw = _encoded(encoding, body)

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, headers={"content-encoding": header}, stream=_OneChunk(raw))

    with _client(handler) as client:
        response = _get(client, mode)
    assert response.content == body


@pytest.mark.parametrize("mode", MODES)
def test_a_body_that_decodes_past_the_cap_never_allocates_more_than_the_room(
    mode: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw = gzip.compress(b"\0" * (64 * 1024 * 1024))
    pieces: list[int] = []
    original = runtime._BodyBudget.add

    def recording(self: Any, response: httpx2.Response, chunk: bytes) -> None:
        pieces.append(len(chunk))
        original(self, response, chunk)

    monkeypatch.setattr(runtime._BodyBudget, "add", recording)

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, headers={"content-encoding": "gzip"}, stream=_OneChunk(raw))

    with _client(handler) as client, pytest.raises(ResponseTooLargeError):
        _get(client, mode)
    assert pieces
    assert max(pieces) <= CAP + 1
    assert sum(pieces) <= 2 * CAP + 2


@pytest.mark.parametrize("mode", MODES)
def test_a_corrupt_compressed_body_is_a_typed_error(mode: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, headers={"content-encoding": "gzip"}, stream=_OneChunk(b"not gzip at all")
        )

    with _client(handler) as client, pytest.raises(SVIError):
        _get(client, mode)


@pytest.mark.parametrize("mode", MODES)
def test_a_compressed_body_split_across_reads_is_reassembled(mode: str) -> None:
    body = b"abcdefghij" * 2000
    raw = gzip.compress(body)

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, headers={"content-encoding": "gzip"}, stream=_OneChunk(raw, pieces=7)
        )

    with _client(handler) as client:
        response = _get(client, mode)
    assert response.content == body


def test_a_pre_read_mock_response_still_decodes_through_httpx() -> None:
    body = b"x" * 1000

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, headers={"content-encoding": "gzip"}, content=gzip.compress(body)
        )

    with _client(handler) as client:
        assert client.custom.get("/x").content == body


def test_an_uncapped_body_is_left_to_httpx() -> None:
    body = b"y" * 1000

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, headers={"content-encoding": "gzip"}, stream=_OneChunk(gzip.compress(body))
        )

    with _client(handler, max_response_bytes=None, request_deadline_seconds=5.0) as client:
        assert client.custom.get("/x").content == body

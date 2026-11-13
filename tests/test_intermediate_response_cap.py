# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``max_response_bytes`` also bounds the bodies HTTPX reads on its own.

The cap wrapped ``send()``, but HTTPX reads a redirect's body and a 401's body
inside ``send()`` before it follows or re-authenticates, so those bodies were
read whole whatever their size.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import httpx
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.errors import ResponseTooLargeError

_CAP = 32


class _Streamed(httpx.SyncByteStream, httpx.AsyncByteStream):
    """A body delivered in chunks, as from the network.

    ``httpx.Response(content=...)`` is read on construction, so it never
    reaches a transport-level counter; a real response is streamed.
    """

    def __init__(self, body: bytes) -> None:
        self._body = body

    def __iter__(self):  # type: ignore[no-untyped-def]
        for start in range(0, len(self._body), 16):
            yield self._body[start : start + 16]

    async def __aiter__(self):  # type: ignore[no-untyped-def]
        for start in range(0, len(self._body), 16):
            yield self._body[start : start + 16]


class _Rotating:
    def __init__(self) -> None:
        self.issued = 0

    def get_token(self) -> str:
        return f"t{self.issued}"

    async def get_token_async(self) -> str:
        return self.get_token()

    def invalidate(self) -> None:
        self.issued += 1


def _redirect_then_ok(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/x":
        return httpx.Response(302, headers={"Location": "/y"}, stream=_Streamed(b"r" * 128))
    return httpx.Response(200, content=b"ok")


def _unauthorized_then_ok(request: httpx.Request) -> httpx.Response:
    if request.headers["Authorization"] == "Bearer t0":
        return httpx.Response(401, stream=_Streamed(b"u" * 128))
    return httpx.Response(200, content=b"ok")


def _client(handler: Callable[[httpx.Request], httpx.Response], **config: object) -> SVIClient:
    transport = httpx.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example",
            max_retries=0,
            max_response_bytes=_CAP,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
            **config,  # type: ignore[arg-type]
        ),
        auth=_Rotating(),  # type: ignore[arg-type]
    )


@pytest.mark.parametrize(
    ("handler", "config"),
    [
        pytest.param(_redirect_then_ok, {"follow_redirects": True}, id="redirect"),
        pytest.param(_unauthorized_then_ok, {}, id="unauthorized"),
    ],
)
def test_an_oversized_intermediate_body_is_refused(
    handler: Callable[[httpx.Request], httpx.Response], config: dict[str, object]
) -> None:
    with _client(handler, **config) as client, pytest.raises(ResponseTooLargeError):
        client.custom.get("/x")


@pytest.mark.parametrize(
    ("handler", "config"),
    [
        pytest.param(_redirect_then_ok, {"follow_redirects": True}, id="redirect"),
        pytest.param(_unauthorized_then_ok, {}, id="unauthorized"),
    ],
)
def test_an_oversized_intermediate_body_is_refused_async(
    handler: Callable[[httpx.Request], httpx.Response], config: dict[str, object]
) -> None:
    async def run() -> None:
        async with _client(handler, **config) as client:
            await client.custom.get_async("/x")

    with pytest.raises(ResponseTooLargeError):
        asyncio.run(run())


def test_a_small_intermediate_body_still_follows() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/x":
            return httpx.Response(302, headers={"Location": "/y"}, stream=_Streamed(b"r"))
        return httpx.Response(200, content=b"ok")

    with _client(handler, follow_redirects=True) as client:
        assert client.custom.get("/x").content == b"ok"

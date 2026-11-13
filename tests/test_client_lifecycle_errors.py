# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A closed client and a second event loop fail as SDK errors.

HTTPX raises a bare ``RuntimeError`` when a closed client sends, and the pooled
connections of an async client raise ``RuntimeError: Event loop is closed`` on
the second ``asyncio.run()``. Both escaped ``except SVIError``, including from a
``Document`` handle kept after ``client.close()``.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import ClientClosedError, EventLoopChangedError, SVIError, TransientError

_DOC: dict[str, Any] = {
    "objectTypeName": "investigation",
    "id": "doc-1",
    "fieldValues": {"status": "OPEN"},
}


def _client(sent: list[str]) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(f"{request.method} {request.url.path}")
        return httpx2.Response(200, json=_DOC)

    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )


def test_second_asyncio_run_raises_a_typed_error_before_sending() -> None:
    sent: list[str] = []
    client = _client(sent)

    async def read() -> int:
        http = client.api.datahub._client.get_async_httpx_client()
        return (await http.get("/documents/investigation/doc-1")).status_code

    assert asyncio.run(read()) == 200
    with pytest.raises(EventLoopChangedError, match="one SVIClient per event loop") as caught:
        asyncio.run(read())
    assert isinstance(caught.value, SVIError)
    assert len(sent) == 1


def test_many_calls_on_one_loop_are_fine() -> None:
    sent: list[str] = []
    client = _client(sent)

    async def read_twice() -> None:
        http = client.api.datahub._client.get_async_httpx_client()
        await asyncio.gather(http.get("/a"), http.get("/b"))
        async with http.stream("GET", "/c") as response:
            assert response.status_code == 200

    asyncio.run(read_twice())
    assert len(sent) == 3


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_request_after_close_is_an_sdk_error(mode: str) -> None:
    sent: list[str] = []
    client = _client(sent)

    if mode == "sync":
        client.close()
        with pytest.raises(ClientClosedError, match="client is closed") as caught:
            client.documents.get(entity_type_name="investigation", document_id="doc-1")
    else:

        async def scenario() -> None:
            await client.close_async()
            await client.documents.get_async(entity_type_name="investigation", document_id="doc-1")

        with pytest.raises(ClientClosedError, match="client is closed") as caught:
            asyncio.run(scenario())

    assert isinstance(caught.value, SVIError)
    assert not isinstance(caught.value, TransientError)
    assert sent == []


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_direct_send_after_close_is_an_sdk_error(mode: str) -> None:
    sent: list[str] = []
    client = _client(sent)
    generated = client.api.datahub._client

    if mode == "sync":
        http = generated.get_httpx_client()
        client.close()
        with pytest.raises(ClientClosedError):
            http.send(http.build_request("GET", "/x"))
    else:

        async def scenario() -> None:
            http = generated.get_async_httpx_client()
            await client.close_async()
            await http.send(http.build_request("GET", "/x"))

        with pytest.raises(ClientClosedError):
            asyncio.run(scenario())
    assert sent == []


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_document_handle_kept_after_close_raises_an_sdk_error(mode: str) -> None:
    sent: list[str] = []
    client = _client(sent)

    if mode == "sync":
        document = client.documents.get(entity_type_name="investigation", document_id="doc-1")
        client.close()
        with pytest.raises(SVIError) as caught:
            document.refresh()
    else:

        async def scenario() -> None:
            document = await client.documents.get_async(
                entity_type_name="investigation", document_id="doc-1"
            )
            await client.close_async()
            await document.refresh_async()

        with pytest.raises(SVIError) as caught:
            asyncio.run(scenario())

    assert isinstance(caught.value, ClientClosedError)
    assert len(sent) == 1

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The first reference-list write after ``get()`` or ``create()`` is guarded.

``ReferenceListsService.get`` and the create paths seeded the record
with a snapshot and no ETag. ``_ensure_snapshot`` saw a snapshot and skipped the
ETag-capturing fetch, so ``get(name).items.append(x)`` sent a whole-list PUT
with no ``If-Match`` and erased any item a colleague added in between. Only the
second write on the same record was guarded.
"""

from __future__ import annotations

import asyncio
import json
import logging

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider

_LIST = {
    "id": 7,
    "name": "colors",
    "label": "Colors",
    "archived": False,
    "maxCodeLength": 10,
    "alphabeticalSort": False,
    "items": [{"id": 1, "code": "R", "label": "Red", "archived": False, "displayIndex": 0}],
}

Wire = list[tuple[str, str | None]]


def _tenant(wire: Wire, *, create_etag: str | None = '"v1"') -> httpx2.MockTransport:
    def handler(request: httpx2.Request) -> httpx2.Response:
        wire.append((request.method, request.headers.get("If-Match")))
        if request.method == "GET":
            return httpx2.Response(200, json=_LIST, headers={"ETag": '"v1"'})
        if request.method == "POST":
            headers = {"ETag": create_etag} if create_etag is not None else {}
            return httpx2.Response(201, json=_LIST, headers=headers)
        if request.method == "PUT":
            return httpx2.Response(200, json=json.loads(request.content), headers={"ETag": '"v2"'})
        return httpx2.Response(404)

    return httpx2.MockTransport(handler)


def _client(transport: httpx2.MockTransport) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _get_then_replace(client: sasvi.SVIClient, mode: str) -> None:
    lists = client.admin.reference_lists
    items = [{"code": "G", "label": "Green"}]
    if mode == "sync":
        record = lists.get(name="colors")
        assert record is not None
        record.items.replace(items)
        return

    async def run() -> None:
        record = await lists.get_async(name="colors")
        assert record is not None
        await record.items.replace_async(items)

    asyncio.run(run())


def _create_then_replace(client: sasvi.SVIClient, mode: str) -> None:
    lists = client.admin.reference_lists
    items = [{"code": "G", "label": "Green"}]
    if mode == "sync":
        lists.create(name="colors").items.replace(items)
        return

    async def run() -> None:
        record = await lists.create_async(name="colors")
        await record.items.replace_async(items)

    asyncio.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_first_write_after_get_carries_if_match(mode: str) -> None:
    wire: Wire = []
    _get_then_replace(_client(_tenant(wire)), mode)
    # One GET, one PUT. The ETag comes from the read the caller already paid for.
    assert wire == [("GET", None), ("PUT", '"v1"')]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_first_write_after_create_carries_if_match(mode: str) -> None:
    wire: Wire = []
    _create_then_replace(_client(_tenant(wire)), mode)
    assert wire == [("POST", None), ("PUT", '"v1"')]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_create_without_an_etag_reads_before_the_first_write(mode: str) -> None:
    """A 201 with no ETag costs one GET, so body and ETag come from one read."""
    wire: Wire = []
    _create_then_replace(_client(_tenant(wire, create_etag=None)), mode)
    assert wire == [("POST", None), ("GET", None), ("PUT", '"v1"')]


def test_second_write_on_the_same_record_stays_guarded() -> None:
    wire: Wire = []
    record = _client(_tenant(wire)).admin.reference_lists.get(name="colors")
    assert record is not None
    record.items.append({"code": "G", "label": "Green"})
    record.items.append({"code": "B", "label": "Blue"})
    assert [entry for entry in wire if entry[0] == "PUT"] == [("PUT", '"v1"'), ("PUT", '"v1"')]


def test_a_write_without_an_etag_logs_a_warning(caplog: pytest.LogCaptureFixture) -> None:
    """A tenant that sends no ETag leaves the write unguarded, and the log says so."""
    wire: Wire = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        wire.append((request.method, request.headers.get("If-Match")))
        if request.method == "GET":
            return httpx2.Response(200, json=_LIST)
        return httpx2.Response(200, json=json.loads(request.content))

    record = _client(httpx2.MockTransport(handler)).admin.reference_lists.get(name="colors")
    assert record is not None
    with caplog.at_level(logging.WARNING, logger="sasvi"):
        record.items.append({"code": "G", "label": "Green"})
    assert wire[-1] == ("PUT", None)
    assert any("colors" in message and "If-Match" in message for message in caplog.messages), (
        caplog.messages
    )

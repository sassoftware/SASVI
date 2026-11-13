# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`clear_fields` has an async twin on a document and on a child.

`Document.clear_fields` and `ChildDocument.clear_fields` were sync-only writes,
so an async caller that cleared a field blocked the event loop for a locked
read-modify-write. The twins here send the same requests as the sync methods,
both natively on the event loop.
"""

from __future__ import annotations

import asyncio
import json
import threading

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from tests.test_child_write_precondition import BASE_URL, PARENT_PATH, FakeDataHub

MODES = ["sync", "async"]
_LOCKED_WRITE = ["POST lock", "HEAD parent", "GET parent", "PUT parent", "DELETE lock"]


def _client(server: FakeDataHub) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        # The shared fake describes the child's fields only. A parent field
        # write needs the parent's too.
        if (
            request.url.path == "/svi-datahub/admin/storedObjects"
            and request.url.params.get("name") == "parent"
        ):
            fields = [
                {"name": "parent_id", "dataType": "STRING"},
                {"name": "label", "dataType": "STRING"},
            ]
            return httpx2.Response(
                200, json={"name": "parent", "type": "MANAGED", "fields": fields}
            )
        if request.method == "PATCH" and request.url.path == PARENT_PATH:
            operations = json.loads(request.content)
            server.wire.append(f"PATCH parent {json.dumps(operations, sort_keys=True)}")
            for operation in operations:
                name = operation["path"].rsplit("/", 1)[-1]
                server.state["fieldValues"][name] = operation.get("value")
            return httpx2.Response(200, json=server.state)
        return server.handler(request)

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


@pytest.mark.parametrize("mode", MODES)
def test_document_clear_fields_writes_null_under_the_lock(mode: str) -> None:
    server = FakeDataHub(mode="if_match")
    with _client(server) as client:
        document = client.documents.get(entity_type_name="parent", document_id="p1")
        assert document is not None
        server.wire.clear()

        if mode == "sync":
            returned = document.clear_fields("label")
        else:
            returned = asyncio.run(document.clear_fields_async("label"))

    assert returned is document
    assert server.state["fieldValues"]["label"] is None
    assert document.fields["label"] is None
    assert server.wire == [
        "POST lock",
        "HEAD parent",
        'PATCH parent [{"op": "replace", "path": "/fieldValues/label", "value": null}]',
        "DELETE lock",
    ]


@pytest.mark.parametrize("mode", MODES)
def test_clear_fields_with_no_names_sends_nothing(mode: str) -> None:
    server = FakeDataHub(mode="if_match")
    with _client(server) as client:
        document = client.documents.get(entity_type_name="parent", document_id="p1")
        assert document is not None
        child = document.children.of("child").get(child_id="c1")
        assert child is not None
        server.wire.clear()

        if mode == "sync":
            assert document.clear_fields() is document
            assert child.clear_fields() is child
        else:

            async def both() -> None:
                assert await document.clear_fields_async() is document
                assert await child.clear_fields_async() is child

            asyncio.run(both())

    assert server.wire == []


@pytest.mark.parametrize("mode", MODES)
def test_child_clear_fields_writes_null_under_the_parent_lock(mode: str) -> None:
    server = FakeDataHub(mode="if_match")
    with _client(server) as client:
        document = client.documents.get(entity_type_name="parent", document_id="p1")
        assert document is not None
        child = document.children.of("child").get(child_id="c1")
        assert child is not None
        server.wire.clear()

        if mode == "sync":
            returned = child.clear_fields("name")
        else:
            returned = asyncio.run(child.clear_fields_async("name"))

    assert returned is child
    assert server.children[0]["fieldValues"]["name"] is None
    assert server.wire == _LOCKED_WRITE


def test_child_clear_fields_async_sends_on_the_event_loop_without_a_worker_thread() -> None:
    server = FakeDataHub(mode="if_match")
    threads: list[int] = []
    inner = server.handler

    def recording(request: httpx2.Request) -> httpx2.Response:
        if request.method == "PUT":
            threads.append(threading.get_ident())
        return inner(request)

    server.handler = recording  # type: ignore[method-assign]
    with _client(server) as client:
        document = client.documents.get(entity_type_name="parent", document_id="p1")
        assert document is not None
        child = document.children.of("child").get(child_id="c1")
        assert child is not None

        async def run() -> int:
            await child.clear_fields_async("name")
            return threading.get_ident()

        loop_thread = asyncio.run(run())

    # The child write goes through the async transport on the loop thread; no
    # worker thread carries a sync request any more.
    assert threads == [loop_thread]
    assert server.children[0]["fieldValues"]["name"] is None

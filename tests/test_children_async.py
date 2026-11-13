# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Child-document collections and child handles have native async twins.

``ChildDocumentCollection.list/get/create/delete`` and ``ChildrenManager.types/
list_all`` were sync-only, and the ``ChildDocument`` async writes ran the sync
runtime on a worker thread. Each async twin now awaits the async transport and
must send exactly the requests its sync method sends: the same paging, the same
lock window around the parent (lock, ETag read, locked read, write, unlock), the
same If-Match, and the same cleanup and logging when something fails.

Every test runs in both modes over one ``httpx2.MockTransport``.
"""

from __future__ import annotations

import copy
import json
import logging
import threading
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.documents import ChildDocument, Document
from sasvi.errors import (
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
)
from tests import shared_loop
from tests.test_child_write_precondition import PARENT_PATH, FakeDataHub

MODES = ["sync", "async"]
BASE_URL = "https://viya.example.test"
PNG = b"\x89PNG\r\n\x1a\nimage"
FILE_ID = "11111111-2222-3333-4444-555555555555"

_LOCKED_PUT = ["POST lock", "HEAD parent", "GET parent", "PUT parent", "DELETE lock"]
_LOCKED_PATCH = ["POST lock", "HEAD parent", "GET parent", "PATCH parent", "DELETE lock"]


class _Hub(FakeDataHub):
    """The fake plus the Files, Folders and PATCH routes an image create uses."""

    def __init__(self, *, mode: Any = "if_match", send_etag: bool = True) -> None:
        super().__init__(mode=mode, send_etag=send_etag)
        self.source_types: set[str] = set()
        self.patch_status: int | None = None
        self.detached_status = 204
        self.uploads: list[bytes] = []
        self.detached_deletes: list[str] = []
        self.threads: list[int] = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.threads.append(threading.get_ident())
        path, method = request.url.path, request.method
        if method == "GET" and path == "/svi-datahub/admin/storedObjects":
            name = request.url.params.get("name")
            if name in self.source_types:
                return httpx2.Response(200, json={"name": name, "type": "SOURCE"})
        if path.startswith("/folders/"):
            return httpx2.Response(
                200,
                json={
                    "id": "f1",
                    "name": "upload",
                    "links": [{"rel": "self", "uri": "/folders/folders/f1", "method": "GET"}],
                },
            )
        if method == "POST" and path == "/files/files":
            self.wire.append("POST file")
            self.uploads.append(request.content)
            return httpx2.Response(
                201,
                json={"id": FILE_ID, "name": "a.png", "contentType": "image/png", "size": 5},
            )
        if method == "DELETE" and path == f"/svi-datahub/files/{FILE_ID}":
            self.wire.append("DELETE detached file")
            self.detached_deletes.append(FILE_ID)
            return httpx2.Response(self.detached_status, json={"message": "refused"})
        if method == "PATCH" and path == PARENT_PATH:
            self.wire.append("PATCH parent")
            if self.patch_status is not None:
                return httpx2.Response(self.patch_status, json={"message": "patch refused"})
            if_match = request.headers.get("If-Match")
            current = int(self.state["fieldValues"]["version"])
            if if_match is not None and if_match != str(current):
                return httpx2.Response(412, json={"message": "If-Match mismatch"})
            for operation in json.loads(request.content):
                if operation["path"] == "/fieldValues/child/-":
                    child = copy.deepcopy(operation["value"])
                    self._next_child_id += 1
                    child["id"] = f"server-{self._next_child_id}"
                    self.state["fieldValues"]["child"].append(child)
            self.state["fieldValues"]["version"] = current + 1
            return httpx2.Response(200, json=copy.deepcopy(self.state))
        return super().handler(request)


def _client(hub: _Hub) -> SVIClient:
    transport = httpx2.MockTransport(hub.handler)
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _run(mode: str, target: Any, method: str, *args: Any, **kwargs: Any) -> Any:
    if mode == "sync":
        return getattr(target, method)(*args, **kwargs)
    return shared_loop.run(getattr(target, f"{method}_async")(*args, **kwargs))


def _parent(client: SVIClient) -> Document:
    parent = client.documents.get(entity_type_name="parent", document_id="p1")
    assert parent is not None
    return parent


def _child(client: SVIClient) -> ChildDocument:
    child = _parent(client).children.of("child").get(child_id="c1")
    assert child is not None
    return child


def _many_children(hub: _Hub, count: int) -> None:
    hub.state["fieldValues"]["child"] = [
        {"id": f"c{n}", "objectTypeName": "child", "fieldValues": {"child_id": f"c{n}"}}
        for n in range(1, count + 1)
    ]


# -- reads ------------------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_list_returns_one_page_of_bound_children(mode: str) -> None:
    hub = _Hub()
    _many_children(hub, 45)
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        page = _run(mode, collection, "list", start=40, limit=10)

    assert [child.child_id for child in page] == ["c41", "c42", "c43", "c44", "c45"]
    assert all(child.parent_id == "p1" and child.child_type == "child" for child in page)
    assert hub.wire == ["GET children start=40 limit=10"]


@pytest.mark.parametrize("mode", MODES)
def test_get_pages_past_the_first_forty_children(mode: str) -> None:
    hub = _Hub()
    _many_children(hub, 45)
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        found = _run(mode, collection, "get", child_id="c45")
        missing = _run(mode, collection, "get", child_id="nope")

    assert found is not None and found.child_id == "c45"
    assert missing is None
    pages = ["GET children start=0 limit=40", "GET children start=40 limit=40"]
    assert hub.wire == pages + pages


@pytest.mark.parametrize("mode", MODES)
def test_types_lists_the_child_types_of_the_parent(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        assert _run(mode, _parent(client).children, "types") == ["child"]


@pytest.mark.parametrize("mode", MODES)
def test_list_all_pages_every_child_type(mode: str) -> None:
    hub = _Hub()
    _many_children(hub, 45)
    with _client(hub) as client:
        children = _parent(client).children
        hub.wire.clear()
        grouped = _run(mode, children, "list_all")
        hub.wire.clear()
        capped = _run(mode, children, "list_all", batch_size=10, max_items=15)
        capped_wire = list(hub.wire)
        with pytest.raises(DocumentOperationError, match="batch_size"):
            _run(mode, children, "list_all", batch_size=0)

    assert [child.child_id for child in grouped["child"]] == [f"c{n}" for n in range(1, 46)]
    assert len(capped["child"]) == 15
    assert capped_wire == ["GET children start=0 limit=10", "GET children start=10 limit=10"]


@pytest.mark.parametrize("mode", MODES)
def test_refresh_reads_the_child_past_the_first_page(mode: str) -> None:
    hub = _Hub()
    _many_children(hub, 45)
    with _client(hub) as client:
        child = _run(mode, _parent(client).children.of("child"), "get", child_id="c45")
        assert child is not None
        hub.state["fieldValues"]["child"][44]["fieldValues"]["name"] = "renamed elsewhere"
        returned = _run(mode, child, "refresh")

    assert returned is child
    assert child.get_field("name") == "renamed elsewhere"


@pytest.mark.parametrize("mode", MODES)
def test_refresh_of_a_child_that_is_gone_raises(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        child = _child(client)
        hub.state["fieldValues"]["child"] = []
        with pytest.raises(DocumentOperationError, match="was not found"):
            _run(mode, child, "refresh")


@pytest.mark.parametrize("mode", MODES)
def test_fetch_entity_type_mode_reads_once_then_uses_the_cache(mode: str) -> None:
    hub = _Hub()
    reads: list[str] = []
    inner = hub.handler

    def counting(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/svi-datahub/admin/storedObjects":
            reads.append(str(request.url.params.get("name")))
        return inner(request)

    hub.handler = counting  # type: ignore[method-assign]
    with _client(hub) as client:
        child = _child(client)
        reads.clear()
        assert _run(mode, child, "fetch_entity_type_mode") == "MANAGED"
        assert _run(mode, child, "fetch_entity_type_mode") == "MANAGED"

    assert reads == ["child"]


# -- writes on a child handle ------------------------------------------------

_WRITES: dict[str, tuple[str, tuple[Any, ...], dict[str, Any]]] = {
    "update": ("update", ({"name": "renamed"},), {}),
    "update_fields": ("update_fields", (), {"name": "renamed"}),
    "set_field": ("set_field", ("name", "renamed"), {}),
    "clear_fields": ("clear_fields", ("name",), {}),
    "delete": ("delete", (), {}),
}


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("write", sorted(_WRITES))
def test_a_child_write_runs_one_locked_put_of_the_parent(mode: str, write: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        child = _child(client)
        hub.wire.clear()
        method, args, kwargs = _WRITES[write]
        _run(mode, child, method, *args, **kwargs)

    assert hub.wire == _LOCKED_PUT
    if write == "delete":
        assert hub.children == []
    else:
        expected = None if write == "clear_fields" else "renamed"
        assert hub.children[0]["fieldValues"]["name"] == expected
        assert child.get_field("name") == expected


@pytest.mark.parametrize("mode", MODES)
def test_the_put_carries_the_etag_read_under_the_lock(mode: str) -> None:
    hub = _Hub()
    if_matches: list[str | None] = []
    inner = hub.handler

    def recording(request: httpx2.Request) -> httpx2.Response:
        if request.method == "PUT":
            if_matches.append(request.headers.get("If-Match"))
        return inner(request)

    hub.handler = recording  # type: ignore[method-assign]
    with _client(hub) as client:
        child = _child(client)
        # Another writer commits before the lock: the precondition is the
        # version read under the lock, not the one the handle was bound to.
        hub.before_lock = lambda server: server.commit_other_writer()
        _run(mode, child, "set_field", "name", "renamed")

    assert if_matches == ["2"]
    assert hub.label == "edited by other writer"


@pytest.mark.parametrize("mode", MODES)
def test_without_an_etag_the_precondition_is_the_locked_body_version(mode: str) -> None:
    hub = _Hub(mode="body_version", send_etag=False)
    if_matches: list[str | None] = []
    inner = hub.handler

    def recording(request: httpx2.Request) -> httpx2.Response:
        if request.method == "PUT":
            if_matches.append(request.headers.get("If-Match"))
        return inner(request)

    hub.handler = recording  # type: ignore[method-assign]
    with _client(hub) as client:
        child = _child(client)
        hub.before_lock = lambda server: server.commit_other_writer()
        _run(mode, child, "update_fields", name="renamed")

    assert if_matches == ["2"]
    assert hub.children[0]["fieldValues"]["name"] == "renamed"


@pytest.mark.parametrize("mode", MODES)
def test_a_conflicting_writer_gets_a_typed_conflict_and_the_lock_is_released(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        child = _child(client)
        hub.wire.clear()
        hub.before_put = lambda server: server.commit_other_writer()
        with pytest.raises(DocumentConflictError) as raised:
            _run(mode, child, "update_fields", name="renamed")

    assert raised.value.status_code == 412
    assert hub.wire == _LOCKED_PUT
    assert hub.children[0]["fieldValues"]["name"] == "one"


@pytest.mark.parametrize("mode", MODES)
def test_a_child_removed_under_the_lock_raises_not_found_and_unlocks(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        child = _child(client)
        hub.wire.clear()
        hub.before_lock = lambda server: server.commit_other_writer(drop_child=True)
        with pytest.raises(DocumentNotFoundError, match="was not found"):
            _run(mode, child, "update_fields", name="renamed")

    assert hub.wire == ["POST lock", "HEAD parent", "GET parent", "DELETE lock"]


@pytest.mark.parametrize("mode", MODES)
def test_a_failed_unlock_is_logged_and_the_write_stands(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    hub = _Hub()
    hub.unlock_fails = True
    with _client(hub) as client:
        child = _child(client)
        with caplog.at_level(logging.WARNING, logger="sasvi"):
            _run(mode, child, "update_fields", name="renamed")

    assert hub.children[0]["fieldValues"]["name"] == "renamed"
    assert any(
        "Failed to release the document lock on parent/p1" in record.getMessage()
        for record in caplog.records
    )


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("source", ["parent", "child"])
def test_a_source_type_is_refused_before_the_lock(mode: str, source: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        child = _child(client)
        hub.source_types.add(source)
        hub.wire.clear()
        with pytest.raises(DocumentOperationError, match="SOURCE"):
            _run(mode, child, "update_fields", name="renamed")
        with pytest.raises(DocumentOperationError, match="SOURCE"):
            _run(mode, child, "delete")

    assert "POST lock" not in hub.wire


@pytest.mark.parametrize("mode", MODES)
def test_an_unknown_field_is_refused_before_the_lock(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        child = _child(client)
        hub.wire.clear()
        with pytest.raises(DocumentOperationError, match="Unknown field 'nope'"):
            _run(mode, child, "update_fields", nope=1)

    assert hub.wire == []


# -- collection writes -------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_create_binds_the_child_it_created_not_a_concurrent_sibling(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        hub.before_lock = lambda server: server.commit_other_writer(add_sibling=True)
        created = _run(mode, collection, "create", field_values={"name": "created"})

    assert isinstance(created, ChildDocument)
    assert created.get_field("name") == "created"
    assert created.child_id.startswith("server-")
    assert hub.wire == _LOCKED_PUT
    assert hub.label == "edited by other writer"
    assert {child["fieldValues"].get("name") for child in hub.children} == {
        "one",
        "sibling",
        "created",
    }


@pytest.mark.parametrize("mode", MODES)
def test_create_refuses_an_unknown_field_before_any_write(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        with pytest.raises(DocumentOperationError, match="Unknown field 'nope'"):
            _run(mode, collection, "create", field_values={"nope": 1})

    assert hub.wire == []
    assert len(hub.children) == 1


@pytest.mark.parametrize("mode", MODES)
def test_create_refuses_a_source_parent_before_the_lock(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.source_types.add("parent")
        hub.wire.clear()
        with pytest.raises(DocumentOperationError, match="SOURCE"):
            _run(mode, collection, "create", field_values={"name": "x"})

    assert "POST lock" not in hub.wire


@pytest.mark.parametrize("mode", MODES)
def test_delete_by_id_finds_the_child_then_runs_one_locked_put(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        _run(mode, collection, "delete", child_id="c1")
        with pytest.raises(DocumentOperationError, match="was not found"):
            _run(mode, collection, "delete", child_id="c1")

    assert hub.children == []
    assert hub.wire[: len(_LOCKED_PUT) + 1] == ["GET children start=0 limit=40", *_LOCKED_PUT]


@pytest.mark.parametrize("mode", MODES)
def test_create_with_images_uploads_then_patches_under_the_lock(mode: str) -> None:
    hub = _Hub()
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        created = _run(
            mode,
            collection,
            "create",
            field_values={"name": "with image"},
            images=[{"file": PNG, "name": "a.png", "content_type": "image/png"}],
        )

    assert created.get_field("name") == "with image"
    assert hub.uploads == [PNG]
    assert hub.wire == ["GET parent", "POST file", *_LOCKED_PATCH]
    added = hub.children[-1]
    (operation,) = added["fileOperations"]
    assert operation["method"] == "CREATE"
    assert operation["body"]["id"] == FILE_ID
    assert operation["body"]["location"] == f"/files/files/{FILE_ID}/content"
    assert hub.detached_deletes == []


@pytest.mark.parametrize("mode", MODES)
def test_create_with_a_file_object_streams_it(mode: str, tmp_path: Any) -> None:
    hub = _Hub()
    image = tmp_path / "a.png"
    image.write_bytes(PNG)
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        _run(
            mode,
            collection,
            "create",
            field_values={"name": "from a path"},
            images=[{"file": str(image), "content_type": "image/png"}],
        )

    assert hub.uploads == [PNG]


@pytest.mark.parametrize("mode", MODES)
def test_a_failed_image_create_deletes_the_uploaded_file_and_unlocks(mode: str) -> None:
    hub = _Hub()
    hub.patch_status = 500
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        hub.wire.clear()
        with pytest.raises(DocumentOperationError, match="patch refused"):
            _run(
                mode,
                collection,
                "create",
                field_values={"name": "x"},
                images=[{"file": PNG, "name": "a.png", "content_type": "image/png"}],
            )

    assert hub.wire == ["GET parent", "POST file", *_LOCKED_PATCH, "DELETE detached file"]
    assert hub.detached_deletes == [FILE_ID]
    assert len(hub.children) == 1


@pytest.mark.parametrize("mode", MODES)
def test_a_failed_cleanup_is_logged_and_the_original_error_raised(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    hub = _Hub()
    hub.patch_status = 500
    hub.detached_status = 500
    with _client(hub) as client:
        collection = _parent(client).children.of("child")
        with (
            caplog.at_level(logging.WARNING),
            pytest.raises(DocumentOperationError, match="patch refused"),
        ):
            _run(
                mode,
                collection,
                "create",
                field_values={"name": "x"},
                images=[{"file": PNG, "name": "a.png", "content_type": "image/png"}],
            )

    assert hub.detached_deletes == [FILE_ID]
    assert f"Failed to delete detached uploaded file {FILE_ID}" in caplog.text


# -- the async twins do not leave the event loop -----------------------------


def test_the_async_child_operations_send_on_the_event_loop_thread() -> None:
    hub = _Hub()
    with _client(hub) as client:
        parent = _parent(client)

        async def run() -> int:
            collection = parent.children.of("child")
            await parent.children.types_async()
            await parent.children.list_all_async()
            child = await collection.get_async(child_id="c1")
            assert child is not None
            await child.refresh_async()
            await child.update_fields_async(name="renamed")
            created = await collection.create_async(
                field_values={"name": "img"},
                images=[{"file": PNG, "name": "a.png", "content_type": "image/png"}],
            )
            await collection.delete_async(child_id=created.child_id)
            return threading.get_ident()

        hub.threads.clear()
        loop_thread = shared_loop.run(run())

    assert hub.threads and set(hub.threads) == {loop_thread}

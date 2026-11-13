# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: a child write cannot clobber a parent edit.

Child mutations send the whole parent document back. The parent used to be read
*before* its lock while the ETag was read *after* it, so a write that landed in
between produced a precondition that could not fail: the stale body went to the
server with a matching If-Match, and the other writer's edit was overwritten.

The fake Data Hub below runs in both modes a real tenant could be in — one that
enforces only the If-Match header, and one that enforces the ``version`` inside
the body — because the fix has to hold either way.
"""

from __future__ import annotations

import copy
import json
import logging
from collections.abc import Callable
from typing import Any, Literal

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.documents import ChildDocument, Document
from sasvi.errors import DocumentConflictError, DocumentNotFoundError, DocumentOperationError
from tests import shared_loop

BASE_URL = "https://viya.example.test"
PARENT_PATH = "/svi-datahub/documents/parent/p1"
LOCK_PATH = "/svi-datahub/locks/documents"

ServerMode = Literal["if_match", "body_version"]


class FakeDataHub:
    """One parent document with one child, plus a competing writer."""

    def __init__(self, *, mode: ServerMode, send_etag: bool = True) -> None:
        self.mode = mode
        self.send_etag = send_etag
        self.wire: list[str] = []
        self.before_lock: Callable[[FakeDataHub], None] | None = None
        self.before_put: Callable[[FakeDataHub], None] | None = None
        self.unlock_fails = False
        self._next_child_id = 0
        self.state: dict[str, Any] = {
            "id": "p1",
            "objectTypeName": "parent",
            "fieldValues": {
                "parent_id": "p1",
                "label": "original",
                "version": 1,
                "child": [
                    {
                        "id": "c1",
                        "objectTypeName": "child",
                        "fieldValues": {"child_id": "c1", "name": "one"},
                    }
                ],
            },
        }

    # -- helpers used by tests ------------------------------------------
    @property
    def label(self) -> str:
        return str(self.state["fieldValues"]["label"])

    @property
    def children(self) -> list[dict[str, Any]]:
        return list(self.state["fieldValues"]["child"])

    def commit_other_writer(self, *, drop_child: bool = False, add_sibling: bool = False) -> None:
        """Apply another writer's change, exactly as the server would."""
        values = self.state["fieldValues"]
        values["label"] = "edited by other writer"
        values["version"] = int(values["version"]) + 1
        if drop_child:
            values["child"] = []
        if add_sibling:
            values["child"] = [
                *values["child"],
                {
                    "id": "c2",
                    "objectTypeName": "child",
                    "fieldValues": {"child_id": "c2", "name": "sibling"},
                },
            ]

    # -- transport ------------------------------------------------------
    def handler(self, request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if method == "GET" and path == "/svi-datahub/admin/storedObjects":
            name = request.url.params.get("name")
            body: dict[str, Any] = {"name": name, "type": "MANAGED"}
            if name == "child":
                body["parentName"] = "parent"
                body["fields"] = [
                    {"name": "child_id", "dataType": "STRING"},
                    {"name": "name", "dataType": "STRING"},
                ]
            return httpx2.Response(200, json=body)
        if method == "GET" and path == "/svi-datahub/admin/storedObjects/all":
            return httpx2.Response(
                200,
                json=[
                    {"name": "parent", "type": "MANAGED"},
                    {"name": "child", "type": "MANAGED", "parentName": "parent"},
                ],
            )
        if method == "GET" and path == f"{PARENT_PATH}/child":
            children = self.children
            start = int(request.url.params.get("start", 0))
            limit = int(request.url.params.get("limit", 40))
            self.wire.append(f"GET children start={start} limit={limit}")
            page = copy.deepcopy(children[start : start + limit])
            return httpx2.Response(
                200, json={"items": page, "count": len(children), "start": start}
            )
        if method == "GET" and path == PARENT_PATH:
            self.wire.append("GET parent")
            return httpx2.Response(200, json=copy.deepcopy(self.state))
        if method == "POST" and path == LOCK_PATH:
            if self.before_lock is not None:
                self.before_lock(self)
                self.before_lock = None
            self.wire.append("POST lock")
            return httpx2.Response(201)
        if method == "HEAD" and path == PARENT_PATH:
            self.wire.append("HEAD parent")
            headers = {"ETag": str(self.state["fieldValues"]["version"])} if self.send_etag else {}
            return httpx2.Response(200, headers=headers)
        if method == "PUT" and path == PARENT_PATH:
            if self.before_put is not None:
                self.before_put(self)
                self.before_put = None
            body = json.loads(request.content)
            self.wire.append("PUT parent")
            current = int(self.state["fieldValues"]["version"])
            if_match = request.headers.get("If-Match")
            if if_match is not None and if_match != str(current):
                return httpx2.Response(412, json={"message": "If-Match mismatch"})
            if self.mode == "body_version":
                sent = body.get("fieldValues", {}).get("version")
                if sent is None:
                    return httpx2.Response(428, json={"message": "no version"})
                if sent != current:
                    return httpx2.Response(
                        412, json={"message": "The document in the request body was out of date"}
                    )
            body["fieldValues"]["version"] = current + 1
            # The server assigns ids to children that arrive without one.
            for child in body["fieldValues"].get("child", []):
                if not child.get("id"):
                    self._next_child_id += 1
                    child["id"] = f"server-{self._next_child_id}"
                    child.setdefault("fieldValues", {})["child_id"] = child["id"]
            self.state = body
            return httpx2.Response(200, json=copy.deepcopy(self.state))
        if method == "DELETE" and path == LOCK_PATH:
            self.wire.append("DELETE lock")
            if self.unlock_fails:
                return httpx2.Response(500, json={"message": "lock service down"})
            return httpx2.Response(204)
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})


def _client(server: FakeDataHub, *, every_request: list[str] | None = None) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if every_request is not None:
            name = request.url.params.get("name")
            suffix = f"?name={name}" if name else ""
            every_request.append(f"{request.method} {request.url.path}{suffix}")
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


def _parent(client: SVIClient) -> Document:
    parent = client.documents.get(entity_type_name="parent", document_id="p1")
    assert parent is not None
    return parent


def _child(client: SVIClient) -> ChildDocument:
    child = _parent(client).children.of("child").get(child_id="c1")
    assert child is not None
    return child


_MUTATIONS: dict[str, Callable[[ChildDocument], Any]] = {
    "update": lambda child: child.update_fields(name="renamed"),
    "update_async": lambda child: shared_loop.run(child.update_fields_async(name="renamed")),
    "set_field_async": lambda child: shared_loop.run(child.set_field_async("name", "renamed")),
    "clear_fields": lambda child: child.clear_fields("name"),
    "clear_fields_async": lambda child: shared_loop.run(child.clear_fields_async("name")),
    "delete": lambda child: child.delete(),
    "delete_async": lambda child: shared_loop.run(child.delete_async()),
}


@pytest.mark.parametrize("mode", ["if_match", "body_version"])
@pytest.mark.parametrize("operation", sorted(_MUTATIONS))
def test_a_parent_edit_before_the_lock_survives_the_child_write(
    mode: ServerMode, operation: str
) -> None:
    server = FakeDataHub(mode=mode)
    with _client(server) as client:
        child = _child(client)
        server.wire.clear()
        server.before_lock = lambda hub: hub.commit_other_writer()
        _MUTATIONS[operation](child)

    # The other writer's field is still there: the child write was applied on
    # top of it, not over it.
    assert server.label == "edited by other writer"
    assert server.wire == ["POST lock", "HEAD parent", "GET parent", "PUT parent", "DELETE lock"]

    if operation.startswith("delete"):
        assert server.children == []
    else:
        expected = None if operation.startswith("clear_fields") else "renamed"
        assert server.children[0]["fieldValues"]["name"] == expected


@pytest.mark.parametrize("mode", ["if_match", "body_version"])
def test_a_writer_that_ignores_the_lock_gets_a_typed_conflict(mode: ServerMode) -> None:
    server = FakeDataHub(mode=mode)
    with _client(server) as client:
        child = _child(client)
        server.wire.clear()
        # Commits after the SDK has read the parent, so no ordering can save it.
        server.before_put = lambda hub: hub.commit_other_writer()

        with pytest.raises(DocumentConflictError) as raised:
            child.update_fields(name="renamed")

    assert raised.value.status_code == 412
    assert server.label == "edited by other writer"
    # The lock is released even when the write fails.
    assert server.wire[-1] == "DELETE lock"


def test_without_an_etag_the_precondition_is_the_locked_body_version() -> None:
    server = FakeDataHub(mode="body_version", send_etag=False)
    sent: list[dict[str, Any]] = []
    original_handler = server.handler

    def recording(request: httpx2.Request) -> httpx2.Response:
        if request.method == "PUT":
            sent.append(dict(request.headers))
        return original_handler(request)

    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(recording)},
    )
    with SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
        child = _child(client)
        server.before_lock = lambda hub: hub.commit_other_writer()
        child.update_fields(name="renamed")

    # Version 2 is what the locked read returned, not the version 1 the handle
    # was bound to.
    assert sent[0]["if-match"] == "2"
    assert server.label == "edited by other writer"


def test_a_child_deleted_under_the_sdk_raises_not_found() -> None:
    server = FakeDataHub(mode="body_version")
    with _client(server) as client:
        child = _child(client)
        server.before_lock = lambda hub: hub.commit_other_writer(drop_child=True)

        with pytest.raises(DocumentNotFoundError, match="was not found"):
            child.update_fields(name="renamed")

    assert server.wire[-1] == "DELETE lock"


def test_a_failed_unlock_does_not_mask_the_write(caplog: pytest.LogCaptureFixture) -> None:
    server = FakeDataHub(mode="body_version")
    server.unlock_fails = True
    with _client(server) as client:
        child = _child(client)
        with caplog.at_level(logging.WARNING, logger="sasvi"):
            child.update_fields(name="renamed")

    assert server.children[0]["fieldValues"]["name"] == "renamed"
    assert any(
        "Failed to release the document lock on parent/p1" in record.getMessage()
        for record in caplog.records
    )


@pytest.mark.parametrize("mode", ["if_match", "body_version"])
def test_create_binds_the_child_it_created_not_a_concurrent_sibling(mode: ServerMode) -> None:
    server = FakeDataHub(mode=mode)
    with _client(server) as client:
        parent = _parent(client)
        server.wire.clear()
        # Another writer adds a sibling in the same window.
        server.before_lock = lambda hub: hub.commit_other_writer(add_sibling=True)

        created = parent.children.of("child").create(field_values={"name": "created"})

    # The binding must be the child this call created, never the sibling that
    # appeared in the same window.
    assert created.get_field("name") == "created"
    assert created.child_id not in {"c1", "c2"}
    assert server.label == "edited by other writer"
    names = {child["fieldValues"].get("name") for child in server.children}
    assert {"one", "sibling", "created"} <= names


# A plain child create fetched the child type twice (once for the SOURCE
# check, once for the payload) and read the parent once more than the locked
# write used; a child field update fetched the child type twice as well.

_LOCKED_WRITE = [
    f"POST {LOCK_PATH}",
    f"HEAD {PARENT_PATH}",
    f"GET {PARENT_PATH}",
    f"PUT {PARENT_PATH}",
    f"DELETE {LOCK_PATH}",
]


def test_a_plain_child_create_reads_each_type_once_and_the_parent_only_under_the_lock() -> None:
    server = FakeDataHub(mode="if_match")
    wire: list[str] = []
    with _client(server, every_request=wire) as client:
        parent = _parent(client)
        wire.clear()
        created = parent.children.of("child").create(field_values={"name": "created"})

    assert created.get_field("name") == "created"
    assert wire == [
        "GET /svi-datahub/admin/storedObjects?name=child",
        "GET /svi-datahub/admin/storedObjects?name=parent",
        *_LOCKED_WRITE,
    ]


def test_a_child_field_update_reads_the_child_type_once() -> None:
    server = FakeDataHub(mode="if_match")
    wire: list[str] = []
    with _client(server, every_request=wire) as client:
        child = _child(client)
        wire.clear()
        child.update_fields(name="renamed")

    assert wire == [
        "GET /svi-datahub/admin/storedObjects?name=child",
        "GET /svi-datahub/admin/storedObjects?name=parent",
        *_LOCKED_WRITE,
    ]
    assert server.children[0]["fieldValues"]["name"] == "renamed"


# `children.list_all()` returned one page of 40 per child type and
# nothing said the listing was partial.


def _with_many_children(server: FakeDataHub, count: int) -> None:
    server.state["fieldValues"]["child"] = [
        {"id": f"c{n}", "objectTypeName": "child", "fieldValues": {"child_id": f"c{n}"}}
        for n in range(1, count + 1)
    ]


def test_children_list_all_pages_every_child_type_until_exhausted() -> None:
    server = FakeDataHub(mode="if_match")
    _with_many_children(server, 45)
    with _client(server) as client:
        parent = _parent(client)
        server.wire.clear()
        grouped = parent.children.list_all()

    assert list(grouped) == ["child"]
    assert [child.child_id for child in grouped["child"]] == [f"c{n}" for n in range(1, 46)]
    assert server.wire == ["GET children start=0 limit=40", "GET children start=40 limit=40"]


def test_children_list_all_honours_batch_size_and_max_items() -> None:
    server = FakeDataHub(mode="if_match")
    _with_many_children(server, 45)
    with _client(server) as client:
        parent = _parent(client)
        server.wire.clear()
        grouped = parent.children.list_all(batch_size=10, max_items=15)
        assert len(grouped["child"]) == 15
        assert server.wire == [
            "GET children start=0 limit=10",
            "GET children start=10 limit=10",
        ]
        with pytest.raises(DocumentOperationError, match="batch_size"):
            parent.children.list_all(batch_size=0)


def _insert_idless_sibling_first(hub: FakeDataHub) -> None:
    hub.state["fieldValues"]["child"] = [
        {"objectTypeName": "child", "fieldValues": {"child_id": "c9", "name": "no id"}},
        *hub.state["fieldValues"]["child"],
    ]


@pytest.mark.parametrize("operation", sorted(_MUTATIONS))
def test_a_child_write_never_lands_on_a_sibling_without_an_id(operation: str) -> None:
    """The id was defaulted before matching, so an id-less sibling matched first."""
    server = FakeDataHub(mode="if_match")
    with _client(server) as client:
        child = _child(client)
        server.before_lock = _insert_idless_sibling_first
        _MUTATIONS[operation](child)

    # The server assigns the sibling an id on the PUT; its name is untouched.
    assert [e["fieldValues"]["name"] for e in server.children if e.get("id") != "c1"] == ["no id"]
    remaining = [entry for entry in server.children if entry.get("id") == "c1"]
    if operation.startswith("delete"):
        assert remaining == []
    else:
        expected = None if operation.startswith("clear_fields") else "renamed"
        assert remaining[0]["fieldValues"]["name"] == expected


def test_a_child_that_only_exists_without_its_id_is_not_found() -> None:
    server = FakeDataHub(mode="if_match")
    with _client(server) as client:
        child = _child(client)

        def strip_ids(hub: FakeDataHub) -> None:
            for entry in hub.state["fieldValues"]["child"]:
                entry.pop("id", None)

        server.before_lock = strip_ids
        with pytest.raises(DocumentNotFoundError):
            child.update_fields(name="renamed")
    assert server.children[0]["fieldValues"]["name"] == "one"


# Child create sent an unknown or read-only field to the server, while
# child update refused it before any request; and both create and the first
# update read the child entity type twice.
class _MetadataServer(FakeDataHub):
    """The fake hub plus a child type with a read-only field, counting metadata reads."""

    def __init__(self) -> None:
        super().__init__(mode="if_match")
        self.metadata_reads: list[str] = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/svi-datahub/admin/storedObjects":
            name = str(request.url.params.get("name"))
            self.metadata_reads.append(name)
            body: dict[str, Any] = {"name": name, "type": "MANAGED"}
            if name == "child":
                body["parentName"] = "parent"
                body["fields"] = [
                    {"name": "child_id", "dataType": "STRING"},
                    {"name": "name", "dataType": "STRING"},
                    {"name": "created_by", "dataType": "STRING", "readOnly": True},
                ]
            return httpx2.Response(200, json=body)
        return super().handler(request)


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"name": "n", "no_such_field": 1}, "Unknown field 'no_such_field'"),
        ({"name": "n", "created_by": "me"}, "read-only"),
    ],
    ids=["unknown", "read-only"],
)
def test_child_create_refuses_what_child_update_refuses(
    values: dict[str, Any], message: str
) -> None:
    server = _MetadataServer()
    with _client(server) as client:
        collection = _parent(client).children.of("child")
        with pytest.raises(DocumentOperationError, match=message):
            collection.create(field_values=values)

    assert "PUT parent" not in server.wire
    assert len(server.children) == 1


def test_child_create_and_update_read_the_child_type_once() -> None:
    server = _MetadataServer()
    with _client(server) as client:
        collection = _parent(client).children.of("child")
        server.metadata_reads.clear()
        collection.create(field_values={"name": "n"})
        create_reads = list(server.metadata_reads)

        child = collection.get(child_id="c1")
        assert child is not None
        server.metadata_reads.clear()
        child.update({"name": "first"})
        first_update_reads = list(server.metadata_reads)
        server.metadata_reads.clear()
        child.update({"name": "second"})
        second_update_reads = list(server.metadata_reads)

    assert create_reads.count("child") == 1
    assert first_update_reads.count("child") == 1
    assert second_update_reads.count("child") == 1

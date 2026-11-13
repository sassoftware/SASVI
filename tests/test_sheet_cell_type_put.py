# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: a saved sheet must not break child writes.

Child create, update and delete PUT the whole parent document, sheets included.
The generated model reads a stored worksheet cell's ``"Live"`` as ``"LIVE"``,
and the Data Hub answers a PUT carrying the upper-case value with 400 DH9032
("The request is malformed"). So once a parent had one workspace or insight
page, every child write on it failed. The fake Data Hub below rejects an
upper-case cell type the way the live service does.
"""

from __future__ import annotations

import asyncio
import copy
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._document_write import PutDocumentWrite, _put_kwargs
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.auth import StaticTokenProvider
from sasvi.documents import ChildDocument, Document

BASE_URL = "https://viya.example.test"
PARENT_PATH = "/svi-datahub/documents/parent/p1"
LOCK_PATH = "/svi-datahub/locks/documents"

_STORED_CELL_TYPES = {"Live", "Static", "Text", "Image"}


def _sheets() -> list[dict[str, Any]]:
    """One workspace and one insight page, as the Data Hub stores them."""
    return [
        {
            "id": 101,
            "type": "WORKSHEET",
            "name": "Initial Workspace",
            "version": 0,
            "cells": [
                {
                    "id": 201,
                    "type": "Live",
                    "row": 0,
                    "position": 0,
                    "version": 1,
                    "visualizationType": "Network",
                    "networkData": {
                        "links": [],
                        "nodes": {
                            "other~d1": {
                                "id": "other~d1",
                                "type": "other",
                                "entityTypeName": "other",
                                "documentId": "d1",
                                "x": 100,
                                "y": 100,
                                "userXY": True,
                            }
                        },
                        "numNodes": 1,
                    },
                }
            ],
        },
        {
            "id": 102,
            "type": "NOTESHEET",
            "name": "Notes",
            "version": 0,
            "cells": [
                {"id": 202, "type": "Static", "row": 0, "position": 0, "version": 1},
                {"id": 203, "type": "Text", "row": 1, "position": 0, "version": 1},
            ],
        },
    ]


class FakeDataHub:
    """A parent with one child and two saved sheets."""

    def __init__(self) -> None:
        self.puts: list[dict[str, Any]] = []
        self._next_child_id = 0
        self.state: dict[str, Any] = {
            "id": "p1",
            "objectTypeName": "parent",
            "fieldValues": {
                "parent_id": "p1",
                "version": 1,
                "child": [
                    {
                        "id": "c1",
                        "objectTypeName": "child",
                        "fieldValues": {"child_id": "c1", "name": "one"},
                    }
                ],
            },
            "sheets": _sheets(),
        }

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
        if method == "GET" and path == f"{PARENT_PATH}/child":
            children = self.state["fieldValues"]["child"]
            return httpx2.Response(
                200, json={"items": copy.deepcopy(children), "count": len(children), "start": 0}
            )
        if method == "GET" and path == PARENT_PATH:
            return httpx2.Response(200, json=copy.deepcopy(self.state))
        if method == "POST" and path == LOCK_PATH:
            return httpx2.Response(201)
        if method == "HEAD" and path == PARENT_PATH:
            return httpx2.Response(200, headers={"ETag": str(self.state["fieldValues"]["version"])})
        if method == "PUT" and path == PARENT_PATH:
            body = json.loads(request.content)
            self.puts.append(body)
            for sheet in body.get("sheets", []):
                for cell in sheet.get("cells", []):
                    if cell.get("type") not in _STORED_CELL_TYPES:
                        return httpx2.Response(
                            400,
                            json={
                                "httpStatusCode": 400,
                                "errorCode": "DH9032",
                                "message": "The request is malformed",
                            },
                        )
            body["fieldValues"]["version"] = int(self.state["fieldValues"]["version"]) + 1
            for child in body["fieldValues"].get("child", []):
                if not child.get("id"):
                    self._next_child_id += 1
                    child["id"] = f"server-{self._next_child_id}"
                    child.setdefault("fieldValues", {})["child_id"] = child["id"]
            self.state = body
            return httpx2.Response(200, json=copy.deepcopy(self.state))
        if method == "DELETE" and path == LOCK_PATH:
            return httpx2.Response(204)
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})


def _client(server: FakeDataHub) -> SVIClient:
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": httpx2.MockTransport(server.handler)},
        async_httpx_args={"transport": httpx2.MockTransport(server.handler)},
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


_WRITES: dict[str, Callable[[SVIClient], Any]] = {
    "create": lambda client: (
        _parent(client).children.of("child").create(field_values={"name": "created"})
    ),
    "update": lambda client: _child(client).update_fields(name="renamed"),
    "update_async": lambda client: asyncio.run(_child(client).update_fields_async(name="renamed")),
    "delete": lambda client: _child(client).delete(),
    "delete_async": lambda client: asyncio.run(_child(client).delete_async()),
}


@pytest.mark.parametrize("operation", sorted(_WRITES))
def test_child_write_on_a_parent_with_sheets_keeps_the_stored_cell_types(operation: str) -> None:
    server = FakeDataHub()
    with _client(server) as client:
        _WRITES[operation](client)

    assert server.puts, "the child write never reached the Data Hub"
    sent = [[cell["type"] for cell in sheet["cells"]] for sheet in server.puts[-1]["sheets"]]
    assert sent == [["Live"], ["Static", "Text"]]
    # The sheets themselves come back untouched.
    assert server.state["sheets"] == _sheets()


class _FakeApi:
    _client = object()


def test_put_body_restores_the_stored_casing_of_every_cell_type() -> None:
    document = EnrichedDocument.from_dict({
        "id": "p1",
        "objectTypeName": "parent",
        "fieldValues": {"version": 1},
        "sheets": [
            {
                "id": 1,
                "type": "NOTESHEET",
                "name": "all types",
                "cells": [
                    {"id": n, "type": cell_type, "row": n, "position": 0}
                    for n, cell_type in enumerate(["Live", "Static", "Text", "Image"])
                ],
            }
        ],
    })
    # The generated model is what upper-cases the value; the wire body must not.
    assert document.to_dict()["sheets"][0]["cells"][0]["type"] == "LIVE"

    # The PUT now goes through the generated operation, which serializes
    # the body it is handed with to_dict().
    kwargs = _put_kwargs(
        _FakeApi(), PutDocumentWrite(document), "7", document_type="parent", document_id="p1"
    )
    body = kwargs["body"].to_dict()

    assert kwargs["if_match"] == "7"
    assert [cell["type"] for cell in body["sheets"][0]["cells"]] == [
        "Live",
        "Static",
        "Text",
        "Image",
    ]


def test_put_body_without_sheets_is_unchanged() -> None:
    document = EnrichedDocument.from_dict({
        "id": "p1",
        "objectTypeName": "parent",
        "fieldValues": {"version": 1},
    })

    kwargs = _put_kwargs(
        _FakeApi(), PutDocumentWrite(document), None, document_type="parent", document_id="p1"
    )

    assert kwargs["body"].to_dict() == document.to_dict()

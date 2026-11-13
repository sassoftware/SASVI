# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``client.documents.create`` has an async twin.

``DocumentCollection.create`` had no ``create_async``, so an async caller had to
block its event loop on the sync method or drop to the raw facade and parse the
``EnrichedDocument`` or ``DocumentAndLink`` answer by hand. The async guide
listed only ``ChildDocumentCollection.create`` as sync-only, so nothing told the
caller either.

Both paths are driven over ``httpx2.MockTransport`` and must send the same
requests and bind the same handle.
"""

from __future__ import annotations

import json
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.documents import Document
from sasvi.errors import DocumentOperationError, MalformedResponseError, SVIError
from tests import shared_loop

BASE_URL = "https://viya.example.test"

_MODES = ["sync", "async"]

_CREATED: dict[str, Any] = {
    "id": "P1",
    "objectTypeName": "person",
    "fieldValues": {"name": "Ada", "version": 1},
}


class _Tenant:
    """Answer the two requests a create sends, and record them."""

    def __init__(
        self,
        *,
        created: httpx2.Response | None = None,
        entity_type_code: str = "MANAGED",
    ) -> None:
        self.requests: list[tuple[str, str, Any]] = []
        self._created = created or httpx2.Response(201, json=_CREATED)
        self._entity_type_code = entity_type_code

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content) if request.content else None
        self.requests.append((request.method, request.url.path, body))
        if request.url.path == "/svi-datahub/admin/storedObjects":
            return httpx2.Response(
                200,
                json={
                    "name": "person",
                    "type": self._entity_type_code,
                    "fields": [{"name": "name", "dataType": "STRING"}],
                },
            )
        if request.url.path == "/svi-datahub/documents" and request.method == "POST":
            return self._created
        return httpx2.Response(404, json={"message": f"unrouted {request.method} {request.url}"})


def _client(tenant: _Tenant) -> SVIClient:
    transport = {"transport": httpx2.MockTransport(tenant)}
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _create(client: SVIClient, mode: str, **kwargs: Any) -> Document:
    if mode == "sync":
        return client.documents.create(**kwargs)
    return shared_loop.run(client.documents.create_async(**kwargs))


@pytest.mark.parametrize("mode", _MODES)
def test_create_posts_the_document_and_binds_the_answer(mode: str) -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        document = _create(
            client, mode, entity_type_name="person", field_values={"name": "Ada"}, comment="hi"
        )
    assert type(document) is Document
    assert document.document_id == "P1"
    assert document.document_type == "person"
    assert document.get_field("name") == "Ada"
    posts = [entry for entry in tenant.requests if entry[0] == "POST"]
    assert len(posts) == 1
    _, path, body = posts[0]
    assert path == "/svi-datahub/documents"
    assert body["objectTypeName"] == "person"
    assert body["fieldValues"] == {"name": "Ada"}
    assert body["comment"] == "hi"


# `fieldValues=` and `objectTypeName=` passed as extras were overwritten
# by the modelled attributes on the wire, so a caller who used the wire name got
# a document with empty field values and no error.


@pytest.mark.parametrize("mode", _MODES)
def test_create_accepts_the_wire_name_for_field_values(mode: str) -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        _create(client, mode, entity_type_name="person", fieldValues={"name": "Ada"}, comment="hi")
    _, _, body = [entry for entry in tenant.requests if entry[0] == "POST"][0]
    assert body["fieldValues"] == {"name": "Ada"}
    assert body["comment"] == "hi"


@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ({"field_values": {"a": 1}, "fieldValues": {"b": 2}}, "not both"),
        ({"fieldValues": ["a"]}, "must be a mapping"),
        ({"objectTypeName": "evil"}, "does not match entity_type_name"),
    ],
)
def test_create_refuses_extras_that_collide_with_the_modelled_keys(
    mode: str, extra: dict[str, Any], message: str
) -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        with pytest.raises(DocumentOperationError, match=message):
            _create(client, mode, entity_type_name="person", **extra)
    assert tenant.requests == []


@pytest.mark.parametrize("mode", _MODES)
def test_create_accepts_a_matching_object_type_name_extra(mode: str) -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        document = _create(
            client, mode, entity_type_name="person", objectTypeName="person", field_values={}
        )
    assert document.document_id == "P1"


def test_the_two_paths_send_the_same_requests() -> None:
    sent: dict[str, list[tuple[str, str, Any]]] = {}
    for mode in _MODES:
        tenant = _Tenant()
        with _client(tenant) as client:
            _create(client, mode, entity_type_name="person", field_values={"name": "Ada"})
        sent[mode] = tenant.requests
    assert sent["sync"] == sent["async"]
    # The SOURCE check and the field serialization each read the entity
    # type, so a create sent three requests where the guide promises two.
    assert [method for method, _, _ in sent["sync"]] == ["GET", "POST"]


@pytest.mark.parametrize("mode", _MODES)
def test_create_unwraps_a_document_and_link_answer(mode: str) -> None:
    wrapped = httpx2.Response(201, json={"document": _CREATED, "documentLink": {"id": "L1"}})
    with _client(_Tenant(created=wrapped)) as client:
        document = _create(client, mode, entity_type_name="person", field_values={"name": "Ada"})
    assert document.document_id == "P1"


@pytest.mark.parametrize("mode", _MODES)
def test_create_refuses_a_source_entity_type_before_it_posts(mode: str) -> None:
    tenant = _Tenant(entity_type_code="SOURCE")
    with _client(tenant) as client, pytest.raises(DocumentOperationError, match="SOURCE"):
        _create(client, mode, entity_type_name="person", field_values={"name": "Ada"})
    assert not [entry for entry in tenant.requests if entry[0] == "POST"]


@pytest.mark.parametrize("mode", _MODES)
def test_a_failing_status_raises_one_typed_error(mode: str) -> None:
    refused = httpx2.Response(400, json={"message": "name is required", "httpStatusCode": 400})
    with _client(_Tenant(created=refused)) as client, pytest.raises(SVIError) as caught:
        _create(client, mode, entity_type_name="person", field_values={})
    assert "name is required" in str(caught.value)


@pytest.mark.parametrize("mode", _MODES)
def test_an_unreadable_201_says_the_outcome_is_unknown(mode: str) -> None:
    unreadable = httpx2.Response(201, content=b"<html>proxy</html>")
    with _client(_Tenant(created=unreadable)) as client, pytest.raises(SVIError):
        _create(client, mode, entity_type_name="person", field_values={"name": "Ada"})


@pytest.mark.parametrize("mode", _MODES)
def test_a_created_document_without_an_id_is_refused(mode: str) -> None:
    no_id = httpx2.Response(201, json={"objectTypeName": "person", "fieldValues": {}})
    with (
        _client(_Tenant(created=no_id)) as client,
        pytest.raises(MalformedResponseError, match="id") as raised,
    ):
        _create(client, mode, entity_type_name="person", field_values={"name": "Ada"})
    # The create was accepted, so the outcome is uncertain, with its status.
    assert raised.value.status_code == 201

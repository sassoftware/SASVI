# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An accepted create whose answer names no id reports an uncertain outcome.

A 201 to ``POST /documents`` whose document had a missing, null or empty id
raised ``DocumentOperationError`` with no status. Only the message said the
document was probably created: ``_outcome_unknown`` returned ``False``, so a
caller reading the structured fields resent the create and duplicated the
record. Child creates had the same gap, and an empty child id bound a handle.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.auth import StaticTokenProvider
from sasvi.documents._bulk import _outcome_unknown
from sasvi.documents._children import ChildDocumentCollection
from sasvi.documents._create import _created_child_id
from sasvi.errors import DocumentOperationError, MalformedResponseError
from tests.test_docruntime_coverage import _api_with_children, _bound_document

# The six missing-id cases of the reverify probe: three bodies, each
# driven through create and create_async.
_ID_LESS_CREATES = {
    "id-missing": {"objectTypeName": "person", "fieldValues": {}},
    "id-null": {"objectTypeName": "person", "id": None, "fieldValues": {}},
    "id-empty": {"objectTypeName": "person", "id": "", "fieldValues": {}},
}

# The malformed-body cases the probe already accepted, kept as the control.
_MALFORMED_CREATES = {
    "fieldValues-list": {"objectTypeName": "person", "id": "p1", "fieldValues": [1]},
    "wrapper-document-null": {"document": None},
}


def _client(created: Any) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json={"name": "person", "type": "MANAGED", "fields": []})
        return httpx2.Response(201, json=created)

    transport = httpx2.MockTransport(handler)
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _create_sync(client: SVIClient) -> Any:
    return client.documents.create(entity_type_name="person", field_values={})


def _create_async(client: SVIClient) -> Any:
    return asyncio.run(client.documents.create_async(entity_type_name="person", field_values={}))


_MODES: dict[str, Callable[[SVIClient], Any]] = {"sync": _create_sync, "async": _create_async}


@pytest.mark.parametrize("mode", sorted(_MODES))
@pytest.mark.parametrize("case", sorted(_ID_LESS_CREATES))
def test_a_create_answer_without_an_id_is_an_uncertain_outcome(case: str, mode: str) -> None:
    # Same structured signal as an unreadable 201 body.
    client = _client(_ID_LESS_CREATES[case])
    with pytest.raises(MalformedResponseError, match="probably created") as raised:
        _MODES[mode](client)
    assert raised.value.status_code == 201
    assert _outcome_unknown(raised.value) is True
    assert not isinstance(raised.value, DocumentOperationError)


@pytest.mark.parametrize("mode", sorted(_MODES))
@pytest.mark.parametrize("case", sorted(_MALFORMED_CREATES))
def test_a_malformed_create_answer_stays_an_uncertain_outcome(case: str, mode: str) -> None:
    client = _client(_MALFORMED_CREATES[case])
    with pytest.raises(MalformedResponseError) as raised:
        _MODES[mode](client)
    assert raised.value.status_code == 201
    assert _outcome_unknown(raised.value) is True


def test_a_create_answer_with_an_id_still_binds_the_document() -> None:
    created = _client({"objectTypeName": "person", "id": "p1", "fieldValues": {}})
    assert _create_sync(created).document_id == "p1"
    assert _create_async(created).document_id == "p1"


def _id_less(child: dict[str, Any], case: str) -> dict[str, Any]:
    child = dict(child)
    if case == "id-missing":
        child.pop("id", None)
    else:
        child["id"] = None if case == "id-null" else ""
    return child


@pytest.mark.parametrize("case", sorted(_ID_LESS_CREATES))
def test_a_child_create_answer_without_an_id_is_an_uncertain_outcome(case: str) -> None:
    # The parent write landed. An empty id used to bind a handle.
    api = _api_with_children()

    def write(**kwargs: Any) -> Any:
        body = kwargs["body"]
        children = body.field_values.additional_properties.get("person_address", [])
        children[-1] = _id_less(children[-1], case)
        api.field_values = dict(body.field_values.additional_properties)
        return api.get_document(
            entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
        )

    api.update_internal_document = write  # type: ignore[assignment]
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    with pytest.raises(MalformedResponseError, match="probably created") as raised:
        collection.create(field_values={"city": "Longmont"})
    assert _outcome_unknown(raised.value) is True


@pytest.mark.parametrize("case", sorted(_ID_LESS_CREATES))
def test_a_child_create_with_images_without_an_id_is_an_uncertain_outcome(
    case: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The image path reads the created child the same way.
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    created_child = _id_less(
        {"id": "x", "objectTypeName": "person_address", "fieldValues": {"city": "X"}}, case
    )

    def apply(*, operation: str, build: Any) -> Any:
        build(api.get_document(entity_type_name="person", document_id="parent-1"))
        api.field_values = {
            **api.field_values,
            "person_address": [*api.field_values["person_address"], created_child],
        }
        return api.get_document(entity_type_name="person", document_id="parent-1")

    monkeypatch.setattr(runtime, "_apply_patch_operations_locked", apply)
    with pytest.raises(MalformedResponseError, match="probably created") as raised:
        collection.create(
            field_values={"city": "X"},
            images=[{"file": b"\x89PNG\r\n\x1a\n", "name": "p.png", "content_type": "image/png"}],
        )
    assert _outcome_unknown(raised.value) is True


def test_a_child_create_whose_answer_cannot_be_matched_is_an_uncertain_outcome() -> None:
    # Two id-less children appeared, so the new one cannot be told apart.
    api = _api_with_children()

    def write(**kwargs: Any) -> Any:
        body = kwargs["body"]
        children = body.field_values.additional_properties.get("person_address", [])
        children.append({"fieldValues": {"city": "Other"}})
        api.field_values = dict(body.field_values.additional_properties)
        return api.get_document(
            entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
        )

    api.update_internal_document = write  # type: ignore[assignment]
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    with pytest.raises(MalformedResponseError, match="unambiguously"):
        collection.create(field_values={"city": "Longmont"})


def test_a_child_create_whose_answer_has_no_children_is_an_uncertain_outcome() -> None:
    api = _api_with_children()

    def write(**kwargs: Any) -> Any:
        body = kwargs["body"]
        body.field_values.additional_properties["person_address"] = []
        api.field_values = dict(body.field_values.additional_properties)
        return api.get_document(
            entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
        )

    api.update_internal_document = write  # type: ignore[assignment]
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    with pytest.raises(MalformedResponseError, match="no child documents"):
        collection.create(field_values={"city": "Longmont"})


def test_a_child_create_racing_another_writer_is_an_uncertain_outcome() -> None:
    # Two new children appeared (another writer added one). Ours was
    # created, so the error must not read as safe to resend.
    api = _api_with_children()

    def write(**kwargs: Any) -> Any:
        body = kwargs["body"]
        children = body.field_values.additional_properties.get("person_address", [])
        children[-1] = {**children[-1], "id": "mine"}
        children.append({"id": "carol", "fieldValues": {"city": "Other"}})
        api.field_values = dict(body.field_values.additional_properties)
        return api.get_document(
            entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
        )

    api.update_internal_document = write  # type: ignore[assignment]
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    with pytest.raises(MalformedResponseError, match="cannot tell which is yours") as raised:
        collection.create(field_values={"city": "Longmont"})
    assert _outcome_unknown(raised.value) is True


# The child-id rule has one owner, shared by the plain and the image create
# paths, and it needs no client to test.
@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"id": "c1", "fieldValues": {"person_address_id": "nested"}}, "c1"),
        ({"id": "", "fieldValues": {"person_address_id": "nested"}}, "nested"),
        ({"fieldValues": {"person_address_id": "nested"}}, "nested"),
    ],
)
def test_the_created_child_id_prefers_the_payload_id(
    payload: dict[str, Any], expected: str
) -> None:
    assert _created_child_id(payload, child_type_name="person_address") == expected


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"id": None},
        {"id": "", "fieldValues": {"person_address_id": ""}},
        {"fieldValues": ["not", "a", "mapping"]},
    ],
)
def test_a_created_child_without_any_id_is_an_uncertain_outcome(payload: dict[str, Any]) -> None:
    with pytest.raises(MalformedResponseError, match="probably created") as raised:
        _created_child_id(payload, child_type_name="person_address")
    assert _outcome_unknown(raised.value) is True

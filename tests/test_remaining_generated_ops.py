# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Wire parity for the calls moved onto generated operations.

Each call used to be sent by hand beside a generated operation that could not
send or read it. These tests pin what reaches the wire through the generated
operation, and that a server error still raises when
``raise_on_unexpected_status`` is off, where the parsed model would be ``None``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.admin import SuppressedScenarioInput
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError, BulkRequestError
from tests import shared_loop

MODES = ["sync", "async"]
_LINK = {
    "relationshipTypeName": "knows",
    "fromObjectTypeName": "person",
    "fromObjectId": "1",
    "toObjectTypeName": "person",
    "toObjectId": "2",
}


def _client(
    handler: Callable[[httpx2.Request], httpx2.Response], *, raise_on_unexpected: bool = True
) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        max_retries=0,
        raise_on_unexpected_status=raise_on_unexpected,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _run(mode: str, sync: Callable[[], Any], async_: Callable[[], Any]) -> Any:
    return sync() if mode == "sync" else shared_loop.run(async_())


# --- Request media types ---------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_bulk_links_send_the_json_collection_through_the_generated_operation(
    mode: str,
) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"items": [{"id": "L1", "operation": "CREATE"}]})

    documents = _client(handler).documents
    _run(
        mode,
        lambda: documents.bulk_upsert_links([_LINK]),
        lambda: documents.bulk_upsert_links_async([_LINK]),
    )

    (request,) = seen
    assert request.method == "POST"
    assert request.url.path == "/svi-datahub/links/bulk"
    assert request.headers["Content-Type"] == "application/vnd.sas.collection+json"
    assert request.headers["Accept"] == "application/json"
    sent = json.loads(request.content)
    assert sent["name"] == "links"
    assert sent["items"] == [{"@type": "DocumentLink", **_LINK}]


@pytest.mark.parametrize("mode", MODES)
def test_a_bulk_link_server_error_raises_with_unexpected_statuses_off(mode: str) -> None:
    documents = _client(lambda r: httpx2.Response(500), raise_on_unexpected=False).documents

    with pytest.raises(BulkRequestError) as raised:
        _run(
            mode,
            lambda: documents.bulk_upsert_links([_LINK]),
            lambda: documents.bulk_upsert_links_async([_LINK]),
        )
    assert raised.value.outcome_unknown is True


def _suppression() -> SuppressedScenarioInput:
    return SuppressedScenarioInput(
        domain_id="dom-1",
        scenario_id="sc-9",
        scenario_fired_entity_id="p-9",
        scenario_fired_entity_type="person",
        time_to_restore="2026-12-31T23:59:00Z",
        suppression_comment="pause",
    )


@pytest.mark.parametrize("mode", MODES)
def test_the_suppressed_scenario_create_sends_the_version_2_collection(mode: str) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        item = json.loads(request.content)["items"][0]
        return httpx2.Response(201, json={"items": [{**item, "suppressedScenarioId": "sup-new"}]})

    service = _client(handler).admin.suppressed_scenarios
    created = _run(
        mode,
        lambda: service.create(spec=_suppression()),
        lambda: service.create_async(spec=_suppression()),
    )

    assert created.id == "sup-new"
    (request,) = seen
    assert request.url.path == "/svi-alert/suppressedScenarios"
    assert request.headers["Content-Type"] == "application/vnd.sas.collection+json;version=2"
    assert request.headers["Accept"] == "application/json"
    sent = json.loads(request.content)
    assert sent["version"] == 2
    assert sent["items"][0]["scenarioId"] == "sc-9"


@pytest.mark.parametrize("mode", MODES)
def test_a_raw_suppressed_scenario_body_reaches_the_wire_unchanged(mode: str) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(201, json={"items": [{"id": "sup-raw"}]})

    raw = {"scenarioId": "sc-1", "custom": {"nested": [1, 2]}}
    service = _client(handler).admin.suppressed_scenarios
    _run(mode, lambda: service.create(body=raw), lambda: service.create_async(body=raw))

    assert json.loads(seen[0].content)["items"] == [raw]


@pytest.mark.parametrize("mode", MODES)
def test_a_suppressed_scenario_server_error_raises_with_unexpected_statuses_off(
    mode: str,
) -> None:
    service = _client(
        lambda r: httpx2.Response(500, json={"message": "boom"}), raise_on_unexpected=False
    ).admin.suppressed_scenarios

    with pytest.raises(AdminOperationError) as raised:
        _run(
            mode,
            lambda: service.create(spec=_suppression()),
            lambda: service.create_async(spec=_suppression()),
        )
    assert raised.value.status_code == 500


# --- Replies the bindings cannot read ----------------------------------

_TASK = {"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "person"}}


@pytest.mark.parametrize("mode", MODES)
def test_an_async_job_is_submitted_through_the_generated_operation(mode: str) -> None:
    """The documented task has no top-level name, so the generated parser refuses the echo."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        echo = json.loads(request.content)
        return httpx2.Response(201, json={**echo, "id": "job-1", "status": "pending"})

    documents = _client(handler).documents
    job = _run(
        mode,
        lambda: documents.submit_async_job(parameters={"mode": "full"}, tasks=[_TASK]),
        lambda: documents.submit_async_job_async(parameters={"mode": "full"}, tasks=[_TASK]),
    )

    assert job.id == "job-1"
    (request,) = seen
    assert request.url.path == "/svi-datahub/admin/asyncJobs"
    assert request.url.params["new"] == "true"
    assert request.headers["Content-Type"] == "application/json"
    assert request.headers["Accept"] == "application/json"
    sent = json.loads(request.content)
    assert sent["tasks"] == [_TASK]
    assert sent["parameters"] == {"mode": "full"}


@pytest.mark.parametrize("mode", MODES)
def test_an_async_job_server_error_raises_with_unexpected_statuses_off(mode: str) -> None:
    from sasvi.errors import DocumentOperationError

    documents = _client(
        lambda r: httpx2.Response(500, json={"message": "boom"}), raise_on_unexpected=False
    ).documents
    with pytest.raises(DocumentOperationError) as raised:
        _run(
            mode,
            lambda: documents.submit_async_job(parameters={"mode": "full"}),
            lambda: documents.submit_async_job_async(parameters={"mode": "full"}),
        )
    assert raised.value.status_code == 500


@pytest.mark.parametrize("mode", MODES)
def test_relationship_types_read_a_bare_list_through_the_generated_operation(
    mode: str,
) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=[{"name": "knows", "type": "LINK"}])

    service = _client(handler).admin.relationship_types
    records = _run(
        mode,
        lambda: service.list(type_="LINK"),
        lambda: service.list_async(type_="LINK"),
    )

    assert [record.name for record in records] == ["knows"]
    (request,) = seen
    assert request.url.path == "/svi-datahub/admin/relationships"
    assert dict(request.url.params) == {"type": "LINK"}


@pytest.mark.parametrize("mode", MODES)
def test_a_search_type_keeps_its_etag_when_the_model_refuses_its_body(mode: str) -> None:
    """The ETag rides on MalformedResponse, so ``update`` still has its If-Match."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        # A link that is not an object: the generated Type model refuses it
        # (MalformedResponse), and the record is bound from the raw body.
        return httpx2.Response(
            200,
            json={"name": "person", "label": "Person", "links": [1]},
            headers={"ETag": '"t-7"'},
        )

    service = _client(handler).admin.search_types
    record = _run(
        mode,
        lambda: service.get(name="person"),
        lambda: service.get_async(name="person"),
    )

    assert record is not None
    assert record.etag == '"t-7"'
    assert seen[0].url.path == "/svi-sand/admin/config/types/person"
    assert "params" not in str(seen[0].url.query)


def test_malformed_response_carries_the_etag_through_pickling() -> None:
    import pickle

    from sasvi._generated.sand import errors as sand_errors

    class _Refuses:
        @classmethod
        def from_dict(cls, data: dict[str, Any]) -> Any:
            raise TypeError("not a type")

    response = httpx2.Response(200, json={"a": 1}, headers={"ETag": '"e-1"'})
    with pytest.raises(sand_errors.MalformedResponse) as raised:
        sand_errors.checked_parse(
            lambda *, client, response: _Refuses.from_dict(response.json()),
            client=None,
            response=response,
        )
    assert raised.value.etag == '"e-1"'
    assert pickle.loads(pickle.dumps(raised.value)).etag == '"e-1"'


# --- The sheet PATCH ------------------------------------------------------

_SHEET_OPERATIONS = [
    {
        "op": "add",
        "path": "/sheets/-",
        "value": {"type": "NOTESHEET", "cells": [{"type": "Live", "content": {"a": [1, 2]}}]},
    },
    {"op": "replace", "path": "/sheets/0/name", "value": "Notes"},
    {"op": "remove", "path": "/sheets/1"},
]


@pytest.mark.parametrize("mode", MODES)
def test_the_sheet_patch_is_the_generated_operation_with_the_body_as_given(
    mode: str,
) -> None:
    from sasvi._document_write import RawJsonPatchWrite, _send_once, _send_once_async

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"id": "c-1", "objectTypeName": "case", "fieldValues": {}})

    datahub = _client(handler).api.datahub
    request = RawJsonPatchWrite(_SHEET_OPERATIONS)
    kwargs: dict[str, Any] = {
        "operation": "adding a sheet",
        "document_type": "case",
        "document_id": "c-1",
    }
    document = _run(
        mode,
        lambda: _send_once(datahub, request, '"v1"', **kwargs),
        lambda: _send_once_async(datahub, request, '"v1"', **kwargs),
    )

    assert document is not None
    (sent,) = seen
    assert sent.method == "PATCH"
    assert sent.url.path == "/svi-datahub/documents/case/c-1"
    assert sent.headers["Content-Type"] == "application/json-patch+json"
    assert sent.headers["Accept"] == "application/json"
    assert sent.headers["If-Match"] == '"v1"'
    # The cell type keeps the casing the service stores ("Live").
    assert json.loads(sent.content) == _SHEET_OPERATIONS


@pytest.mark.parametrize("mode", MODES)
def test_a_sheet_patch_server_error_raises_with_unexpected_statuses_off(mode: str) -> None:
    from sasvi._document_write import RawJsonPatchWrite, _send_once, _send_once_async
    from sasvi.errors import DocumentOperationError

    datahub = _client(
        lambda r: httpx2.Response(500, json={"message": "boom"}), raise_on_unexpected=False
    ).api.datahub
    request = RawJsonPatchWrite(_SHEET_OPERATIONS)
    kwargs: dict[str, Any] = {
        "operation": "adding a sheet",
        "document_type": "case",
        "document_id": "c-1",
    }
    with pytest.raises(DocumentOperationError) as raised:
        _run(
            mode,
            lambda: _send_once(datahub, request, None, **kwargs),
            lambda: _send_once_async(datahub, request, None, **kwargs),
        )
    assert raised.value.status_code == 500

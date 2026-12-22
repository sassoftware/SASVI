# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: the raw layer raises typed SDK errors.

Two holes fed each other. The generated parsers assumed every documented error
body matched its model and every status was in ``HTTPStatus``, so an HTML 404,
an empty body or a proxy's 520 escaped as ``JSONDecodeError``/``ValueError``.
Undocumented statuses escaped as the generated ``UnexpectedStatus``. Neither
derives from ``SVIError``, so ``except SVIError`` missed a plain 403.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._generated.datahub import errors as datahub_errors
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    AdminOperationError,
    AlertOperationError,
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
    MalformedResponseError,
    SearchOperationError,
    SVIError,
    WorkflowNotFoundError,
    WorkflowOperationError,
)

BASE_URL = "https://viya.example.test"


def _client(handler: Any, **overrides: Any) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
        **overrides,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _responder(status: int, *, body: Any = None, content_type: str = "application/json") -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if body is None:
            return httpx2.Response(status)
        if isinstance(body, (dict, list)):
            return httpx2.Response(status, json=body)
        return httpx2.Response(status, text=body, headers={"Content-Type": content_type})

    return handler


def test_undocumented_status_raises_the_service_family_error() -> None:
    body = {"message": "forbidden by proxy", "httpStatusCode": 403, "errorCode": 4321}
    with _client(_responder(403, body=body)) as client:
        with pytest.raises(DocumentOperationError) as raised:
            client.documents.list(entity_type_name="person")

    error = raised.value
    assert error.status_code == 403
    assert error.error_code == "4321"
    assert "forbidden by proxy" in str(error)
    assert isinstance(error.__cause__, datahub_errors.UnexpectedStatus)


@pytest.mark.parametrize("status", [400, 401, 403, 500, 503])
def test_every_unmodeled_error_status_is_an_svi_error(status: int) -> None:
    with _client(_responder(status, body={"message": "nope"})) as client:
        with pytest.raises(SVIError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.status_code == status


def test_documented_status_maps_to_the_typed_subclass() -> None:
    body = {"message": "missing", "httpStatusCode": 404}
    with _client(_responder(404, body=body)) as client:
        with pytest.raises(DocumentNotFoundError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.status_code == 404


@pytest.mark.parametrize(
    ("label", "handler"),
    [
        ("html", _responder(404, body="<html>ingress 404</html>", content_type="text/html")),
        ("empty", _responder(404)),
        ("no status field", _responder(404, body={"message": "missing"})),
    ],
)
def test_unreadable_404_bodies_still_answer_the_documented_contract(
    label: str, handler: Any
) -> None:
    # `.get()` promises None on 404. Before patch P-46 an HTML body raised
    # JSONDecodeError here, which is neither None nor an SVIError.
    with _client(handler) as client:
        assert client.documents.get(entity_type_name="person", document_id="d1") is None

    with _client(handler) as client:
        with pytest.raises(DocumentNotFoundError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.status_code == 404, label


def test_non_standard_status_codes_do_not_crash_the_parser() -> None:
    # HTTPStatus(520) raises ValueError, which used to escape _build_response
    # before any error handling ran.
    handler = _responder(520, body="<html>origin down</html>", content_type="text/html")
    with _client(handler) as client:
        with pytest.raises(DocumentOperationError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.status_code == 520


def test_malformed_success_body_is_reported_as_such() -> None:
    with _client(_responder(200, body="not json at all", content_type="text/plain")) as client:
        with pytest.raises(MalformedResponseError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.status_code == 200
    assert raised.value.raw == b"not json at all"


def test_conflict_status_maps_to_the_conflict_marker() -> None:
    body = {"message": "stale", "httpStatusCode": 412}
    with _client(_responder(412, body=body)) as client:
        with pytest.raises(DocumentConflictError):
            client.documents.list(entity_type_name="person")


@pytest.mark.parametrize(
    ("call", "expected"),
    [
        (lambda c: c.alerts.list(), AlertOperationError),
        (lambda c: c.search.types("person").text("x").summary(), SearchOperationError),
        (lambda c: c.workflows.definitions.list(), WorkflowOperationError),
        (lambda c: c.admin.entity_types.list(), AdminOperationError),
    ],
    ids=["alerts", "search", "workflows", "admin"],
)
def test_each_service_family_keeps_its_own_error_type(call: Any, expected: type[SVIError]) -> None:
    with _client(_responder(503, body={"message": "unavailable"})) as client:
        with pytest.raises(expected) as raised:
            call(client)

    assert raised.value.status_code == 503


def test_admin_services_raise_admin_errors_even_through_other_services() -> None:
    # admin.search_types reaches SAND; the family follows the manager.
    with _client(_responder(500, body={"message": "boom"})) as client:
        with pytest.raises(AdminOperationError):
            client.admin.search_types.list()


def test_workflow_404_keeps_its_typed_subclass() -> None:
    with _client(_responder(404, body={"message": "no such definition"})) as client:
        with pytest.raises(WorkflowNotFoundError):
            client.workflows.definitions.list()


def test_async_paths_translate_the_same_way() -> None:
    async def run() -> None:
        with _client(_responder(503, body={"message": "unavailable"})) as client:
            with pytest.raises(DocumentOperationError) as raised:
                await client.documents.list_async(entity_type_name="person")
        assert raised.value.status_code == 503

    asyncio.run(run())


def test_detailed_raw_calls_translate_too() -> None:
    with _client(_responder(503, body={"message": "unavailable"})) as client:
        with pytest.raises(DocumentOperationError):
            client.api.datahub.get_documents_detailed(entity_type_name="person")


def test_raise_on_unexpected_status_off_still_returns_none() -> None:
    # The preview runtime depends on this: an unmodeled status resolves to
    # None so the capture can continue instead of aborting.
    with _client(_responder(418), raise_on_unexpected_status=False) as client:
        assert client.api.datahub.get_documents(entity_type_name="person") is None


_BLOCKED_FIELD_DELETE = {
    "version": 1,
    "httpStatusCode": 400,
    "errorCode": "DH3353",
    "message": "The field cannot be deleted because it is being used in:",
    "details": ['Condition "validate_email" on "address" references this field.'],
    "references": [
        {
            "type": "ENTITY_CONDITION",
            "owner": {"type": "CHILD_ENTITY", "name": "address", "storage": "EXTERNAL"},
            "parameters": {"ownerName": "address", "conditionName": "validate_email"},
            "message": 'Condition "validate_email" on "address" references this field.',
        }
    ],
}


def test_a_refused_entity_type_delete_raises_over_the_wire() -> None:
    """F-582: Data Hub v12's DH3353 body on a delete is an error, not a success."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            400,
            json=_BLOCKED_FIELD_DELETE,
            headers={"Content-Type": "application/vnd.sas.error+json"},
        )

    with _client(handler) as client:
        with pytest.raises(AdminOperationError) as raised:
            client.admin.entity_types.delete(name="person")

    assert raised.value.status_code == 400
    assert raised.value.error_code == "DH3353"
    assert "cannot be deleted" in str(raised.value)
    # The SDK's delete never names a field, so it never narrows to a field delete.
    assert dict(seen[0].url.params) == {"name": "person"}

    async def run() -> None:
        with _client(handler) as client:
            with pytest.raises(AdminOperationError) as async_raised:
                await client.admin.entity_types.delete_async(name="person")
        assert async_raised.value.error_code == "DH3353"

    asyncio.run(run())


def test_an_unreadable_400_on_an_entity_type_delete_is_still_an_svi_error() -> None:
    # FieldDeletionError requires errorCode and details, so a proxy page cannot
    # be read as one. It must still surface as an SDK error, not as success.
    handler = _responder(400, body="<html>bad gateway</html>", content_type="text/html")
    with _client(handler) as client:
        with pytest.raises(AdminOperationError) as raised:
            client.admin.entity_types.delete(name="person")

    assert raised.value.status_code == 400

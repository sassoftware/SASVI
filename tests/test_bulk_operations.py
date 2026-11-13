# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, cast

import httpx2
import pytest

import sasvi
from sasvi import SVIClient
from sasvi._generated.datahub.models.bulk_operation_result import BulkOperationResult as _RawBulk
from sasvi._generated.datahub.models.bulk_operation_result_collection import (
    BulkOperationResultCollection,
)
from sasvi._generated.datahub.models.link_bulk_operation_result_collection import (
    LinkBulkOperationResultCollection,
)
from sasvi._generated.datahub.models.sas_collection import SasCollection
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.auth import StaticTokenProvider
from sasvi.documents import (
    BulkLinkOperationResult,
    BulkOperationResult,
    JobHandle,
    raise_on_errors,
)
from sasvi.entities.base import BaseVIEntity
from sasvi.errors import (
    BulkOperationError,
    BulkRequestError,
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
    MalformedResponseError,
)


def _client(
    handler: Callable[[httpx2.Request], httpx2.Response] | None = None,
) -> SVIClient:
    handler = handler or (lambda r: httpx2.Response(500))
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


class _MyDoc(BaseVIEntity):
    object_type_name: str
    field_values: dict[str, Any]


def test_bulk_upsert_documents_round_trips_inputs_and_surfaces_partial_errors() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    captured: dict[str, Any] = {}

    def _bulk(**kwargs: Any) -> Any:
        captured.update(kwargs)
        body_dict = kwargs["body"].to_dict()
        assert body_dict["items"] == [
            {"object_type_name": "person", "field_values": {"name": "Alice"}},
            {"objectTypeName": "person", "fieldValues": {"name": "Bob"}},
        ]
        ok = _RawBulk(id="1", entity_type="person", operation="CREATE")  # type: ignore[arg-type]
        bad = _RawBulk(  # type: ignore[arg-type]
            id="2",
            entity_type="person",
            operation="CREATE",
            error=SasCollection(name="errors"),
        )
        return BulkOperationResultCollection(items=[ok, bad])

    datahub_api.bulk_upload_internal_documents = _bulk

    results = client.documents.bulk_upsert([
        _MyDoc(object_type_name="person", field_values={"name": "Alice"}),
        {"objectTypeName": "person", "fieldValues": {"name": "Bob"}},
    ])
    assert len(results) == 2
    assert results[0].succeeded is True
    assert results[1].succeeded is False
    assert results[1].id == "2"
    assert "content_item_type" not in captured


def _transport_client(handler: Any) -> SVIClient:
    """Client whose datahub calls go through a real generated-parser path."""
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


@pytest.mark.parametrize("status_code", [200, 201])
def test_bulk_upsert_documents_accepts_both_documented_and_real_success_codes(
    status_code: int,
) -> None:
    """P-35: the service answers 200 but the spec documents only 201.

    Every other bulk test stubs the raw API method out, so the generated
    status-code parser never runs and a wrong-status defect stays invisible.
    This one drives a real transport: before P-35 the 200 case raised
    ``UnexpectedStatus`` even though the documents had already been created.
    """
    payload = {
        "links": [],
        "name": "entities",
        "count": 1,
        "items": [{"id": "abc", "entityType": "person", "operation": "CREATE"}],
        "version": 2,
    }

    def _handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path.endswith("/documents/bulk")
        return httpx2.Response(status_code, json=payload)

    client = _transport_client(_handler)

    results = client.documents.bulk_upsert([
        {"objectTypeName": "person", "fieldValues": {"name": "Alice"}}
    ])

    assert len(results) == 1
    assert results[0].id == "abc"
    assert results[0].entity_type == "person"
    assert results[0].operation == "CREATE"
    assert results[0].succeeded is True


def test_bulk_upsert_documents_surfaces_per_item_errors_on_a_200() -> None:
    """A 200 carrying per-item errors reaches the caller as failed rows."""

    def _handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            json={
                "name": "entities",
                "count": 1,
                "items": [{"error": {"message": "no such entity type", "id": "DH3007"}}],
                "version": 2,
            },
        )

    client = _transport_client(_handler)

    results = client.documents.bulk_upsert([{"objectTypeName": "nope", "fieldValues": {}}])

    assert len(results) == 1
    assert results[0].succeeded is False
    assert results[0].error is not None

    with pytest.raises(BulkOperationError) as excinfo:
        raise_on_errors(results)
    assert len(excinfo.value.failures) == 1


def test_bulk_upsert_documents_with_masked_sends_content_item_type_header() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    captured: dict[str, Any] = {}

    def _bulk(**kwargs: Any) -> Any:
        captured.update(kwargs)
        # The spec promises one row per item, and the SDK now enforces that.
        items = kwargs["body"].to_dict()["items"]
        return BulkOperationResultCollection(
            items=[_RawBulk(id=str(index)) for index, _ in enumerate(items)]
        )

    datahub_api.bulk_upload_internal_documents = _bulk
    client.documents.bulk_upsert([{"objectTypeName": "person"}], masked=True)
    assert (
        captured["content_item_type"]
        == "application/vnd.sas.investigation.data.masked.document+json"
    )


def _link_item(from_id: str = "1", to_id: str = "2") -> dict[str, Any]:
    """Return a create item in the Data Hub DocumentLink shape."""
    return {
        "relationshipTypeName": "knows",
        "fromObjectTypeName": "person",
        "fromObjectId": from_id,
        "toObjectTypeName": "person",
        "toObjectId": to_id,
    }


def _link_bulk_recorder(
    rows_for: Callable[[list[dict[str, Any]]], list[dict[str, Any]]] | None = None,
) -> tuple[list[httpx2.Request], Callable[[httpx2.Request], httpx2.Response]]:
    """Record POSTs to /links/bulk and answer with one row per posted item.

    Args:
        rows_for: Optional builder turning the posted items into result rows.

    Returns:
        The list every recorded request lands in, and the handler.
    """
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if not request.url.path.endswith("/links/bulk"):
            return httpx2.Response(500)
        seen.append(request)
        items = json.loads(request.content)["items"]
        rows = (
            rows_for(items)
            if rows_for is not None
            else [{"id": item["toObjectId"], "operation": "CREATE"} for item in items]
        )
        return httpx2.Response(200, json={"items": rows})

    return seen, handler


@pytest.mark.parametrize("chunk_size", [None, 5])
@pytest.mark.parametrize("operation", ["bulk_upsert", "bulk_upsert_links"])
def test_an_empty_bulk_input_sends_no_request(operation: str, chunk_size: int | None) -> None:
    """An empty unchunked input used to send one empty POST."""
    posts: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(request.url.path)
        return httpx2.Response(200, json={"name": "x", "items": []})

    with _client(handler) as client:
        assert getattr(client.documents, operation)([], chunk_size=chunk_size) == []
    assert posts == []


def test_bulk_upsert_links_returns_typed_rows() -> None:
    seen, handler = _link_bulk_recorder(
        lambda items: [
            {
                "id": "L1",
                "fromEntityType": "person",
                "fromId": "1",
                "toEntityType": "person",
                "toId": "2",
                "relationshipTypeName": "knows",
                "operation": "CREATE",
            }
        ]
    )
    client = _client(handler)

    results = client.documents.bulk_upsert_links([_link_item()])
    assert json.loads(seen[0].content)["items"] == [{"@type": "DocumentLink", **_link_item()}]
    assert isinstance(results[0], BulkLinkOperationResult)
    assert results[0].id == "L1"
    assert results[0].relationship_type_name == "knows"
    assert results[0].succeeded is True


def test_bulk_upsert_links_sends_the_media_type_the_service_accepts() -> None:
    # The definition declares application/vnd.sas.collection, which the
    # service answers with 415; only the +json suffix is accepted.
    seen, handler = _link_bulk_recorder()
    client = _client(handler)

    client.documents.bulk_upsert_links([_link_item()])
    assert seen[0].headers["Content-Type"] == "application/vnd.sas.collection+json"


def test_bulk_upsert_links_failure_keeps_the_status_for_outcome_unknown() -> None:
    # A 5xx may still have been applied, so the status must reach
    # _outcome_unknown rather than being flattened into a message.
    client = _client(lambda r: httpx2.Response(503, text="upstream down"))
    with pytest.raises(BulkRequestError) as raised:
        client.documents.bulk_upsert_links([_link_item()])
    assert raised.value.outcome_unknown is True


def test_raw_write_rejections_keep_the_typed_error_contract() -> None:
    # A write the SDK drives over raw HTTP must fail with the same
    # subclass, status and server error code as any other Data Hub call, so a
    # caller can branch on it without knowing which transport was used.
    # A bulk chunk failure is wrapped in BulkRequestError, which carries the
    # resume offset, so the typed rejection travels as its cause.
    not_found = _client(
        lambda r: httpx2.Response(404, json={"errorCode": "DH404", "message": "no such link"})
    )
    with pytest.raises(BulkRequestError) as missing:
        not_found.documents.bulk_upsert_links([_link_item()])
    cause = missing.value.__cause__
    assert isinstance(cause, DocumentNotFoundError)
    assert cause.status_code == 404
    assert cause.error_code == "DH404"
    assert missing.value.outcome_unknown is False

    conflict = _client(
        lambda r: httpx2.Response(409, json={"errorCode": "DH409", "message": "version moved on"})
    )
    with pytest.raises(BulkRequestError) as clash:
        conflict.documents.bulk_upsert_links([_link_item()])
    assert isinstance(clash.value.__cause__, DocumentConflictError)

    rejected = _client(
        lambda r: httpx2.Response(400, json={"errorCode": "DH400", "message": "bad job"})
    )
    with pytest.raises(DocumentOperationError) as bad_job:
        rejected.documents.submit_async_job(parameters={"type": "SEARCH_INDEX_LOADER"})
    assert bad_job.value.status_code == 400
    assert bad_job.value.error_code == "DH400"


def _async_job_recorder() -> tuple[
    list[httpx2.Request], Callable[[httpx2.Request], httpx2.Response]
]:
    """Record POSTs to /admin/asyncJobs and echo the submitted job back.

    Returns:
        The list every recorded request lands in, and the handler.
    """
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if not request.url.path.endswith("/admin/asyncJobs"):
            return httpx2.Response(500)
        seen.append(request)
        body = json.loads(request.content)
        return httpx2.Response(201, json={**body, "id": "job-1", "status": "pending"})

    return seen, handler


def test_submit_async_job_constructs_job_payload_and_returns_handle() -> None:
    seen, handler = _async_job_recorder()
    client = _client(handler)

    handle = client.documents.submit_async_job(
        parameters={"foo": "bar"}, name="nightly", tags=["bulk"]
    )
    assert isinstance(handle, JobHandle)
    assert handle.id == "job-1"
    assert handle.status == "pending"

    body = json.loads(seen[0].content)
    assert body["version"] == 1
    assert body["parameters"] == {"foo": "bar"}
    assert body["name"] == "nightly"
    assert body["tags"] == ["bulk"]
    # The definition declares `new` a required *string*.
    assert seen[0].url.params["new"] == "true"


def test_submit_async_job_sends_tasks_and_reads_back_a_job_that_carries_them() -> None:
    # The documented indexing task keeps its name inside `parameters`,
    # which the generated Task model cannot express or parse, so the task list
    # travels as a plain payload in both directions.
    seen, handler = _async_job_recorder()
    client = _client(handler)

    tasks = [{"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "person"}}]
    handle = client.documents.submit_async_job(
        parameters={"type": "SEARCH_INDEX_LOADER"},
        tasks=tasks,
        name="reindex",
    )
    assert json.loads(seen[0].content)["tasks"] == tasks
    assert handle.id == "job-1"


def test_submit_async_job_reports_a_rejected_submission() -> None:
    client = _client(lambda r: httpx2.Response(400, text="bad job"))
    with pytest.raises(DocumentOperationError, match="HTTP 400"):
        client.documents.submit_async_job(parameters={"type": "SEARCH_INDEX_LOADER"})


def test_raise_on_errors_raises_for_failed_rows() -> None:
    ok = BulkOperationResult(_RawBulk(id="1", entity_type="person", operation="CREATE"))  # type: ignore[arg-type]
    bad = BulkOperationResult(  # type: ignore[arg-type]
        _RawBulk(
            id="2",
            entity_type="person",
            operation="CREATE",
            error=SasCollection(name="errors"),
        )
    )
    raise_on_errors([ok])  # no-op
    # Back-compat: existing `except DocumentOperationError` handlers still work.
    with pytest.raises(DocumentOperationError, match="1 of 2 rows failed") as excinfo:
        raise_on_errors([ok, bad])
    # Every failed row is attached, not just the first.
    assert isinstance(excinfo.value, BulkOperationError)
    assert excinfo.value.failures == (bad,)


def test_raise_on_errors_attaches_all_failures() -> None:
    ok = BulkOperationResult(_RawBulk(id="1", entity_type="person", operation="CREATE"))  # type: ignore[arg-type]
    bad_rows = [
        BulkOperationResult(  # type: ignore[arg-type]
            _RawBulk(
                id=str(index),
                entity_type="person",
                operation="CREATE",
                error=SasCollection(name="errors"),
            )
        )
        for index in (2, 3)
    ]
    with pytest.raises(BulkOperationError, match="first failure id='2'") as excinfo:
        raise_on_errors([ok, *bad_rows])
    assert excinfo.value.failures == tuple(bad_rows)

    # Default construction keeps failures empty for request-level errors.
    assert BulkOperationError("request failed").failures == ()


def test_bulk_upsert_documents_chunk_size_splits_into_multiple_posts() -> None:
    # chunk_size streams the input into ceil(N/chunk_size) POSTs instead
    # of one giant in-memory request body.
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    call_sizes: list[int] = []

    def _bulk(**kwargs: Any) -> Any:
        items = kwargs["body"].to_dict()["items"]
        call_sizes.append(len(items))
        return BulkOperationResultCollection(
            items=[
                _RawBulk(id=item["fieldValues"]["n"], entity_type="person", operation="CREATE")  # type: ignore[arg-type]
                for item in items
            ]
        )

    datahub_api.bulk_upload_internal_documents = _bulk
    docs = [{"objectTypeName": "person", "fieldValues": {"n": str(i)}} for i in range(5)]
    results = client.documents.bulk_upsert(docs, chunk_size=2)
    # 5 rows / chunk_size 2 => ceil(5/2) == 3 POSTs of sizes 2, 2, 1.
    assert call_sizes == [2, 2, 1]
    assert [row.id for row in results] == ["0", "1", "2", "3", "4"]


def test_bulk_upsert_documents_aggregates_failures_across_chunks() -> None:
    # Failures from every chunk are aggregated so raise_on_errors sees
    # all failed rows, not just the last chunk's.
    client = _client()
    datahub_api = cast(Any, client.api.datahub)

    def _bulk(**kwargs: Any) -> Any:
        items = kwargs["body"].to_dict()["items"]
        rows = []
        for index, item in enumerate(items):
            # First item of each chunk fails; the rest succeed.
            error = SasCollection(name="errors") if index == 0 else None
            rows.append(
                _RawBulk(  # type: ignore[arg-type]
                    id=item["fieldValues"]["n"],
                    entity_type="person",
                    operation="CREATE",
                    error=error,
                )
            )
        return BulkOperationResultCollection(items=rows)

    datahub_api.bulk_upload_internal_documents = _bulk
    docs = [{"objectTypeName": "person", "fieldValues": {"n": str(i)}} for i in range(4)]
    results = client.documents.bulk_upsert(docs, chunk_size=2)
    # Two chunks => one failure per chunk => two aggregated failures.
    with pytest.raises(BulkOperationError) as excinfo:
        raise_on_errors(results)
    assert [row.id for row in excinfo.value.failures] == ["0", "2"]


def test_bulk_upsert_documents_chunk_size_none_uses_single_request() -> None:
    # chunk_size=None preserves the original single-request path.
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    call_sizes: list[int] = []

    def _bulk(**kwargs: Any) -> Any:
        items = kwargs["body"].to_dict()["items"]
        call_sizes.append(len(items))
        return BulkOperationResultCollection(
            items=[_RawBulk(id=str(index)) for index, _ in enumerate(items)]
        )

    datahub_api.bulk_upload_internal_documents = _bulk
    docs = [{"objectTypeName": "person"} for _ in range(5)]
    client.documents.bulk_upsert(docs)
    assert call_sizes == [5]


def test_bulk_upsert_documents_rejects_non_positive_chunk_size() -> None:
    # A non-positive chunk size is rejected before any request is made.
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    datahub_api.bulk_upload_internal_documents = lambda **kwargs: BulkOperationResultCollection(
        items=[]
    )
    for bad in (0, -3):
        with pytest.raises(DocumentOperationError, match="chunk_size"):
            client.documents.bulk_upsert([{"objectTypeName": "person"}], chunk_size=bad)


def test_bulk_upsert_links_chunk_size_splits_into_multiple_posts() -> None:
    # The links path chunks the same way as the documents path.
    seen, handler = _link_bulk_recorder()
    client = _client(handler)
    links = [_link_item(to_id=str(i)) for i in range(3)]
    results = client.documents.bulk_upsert_links(links, chunk_size=2)
    assert [len(json.loads(request.content)["items"]) for request in seen] == [2, 1]
    assert [row.id for row in results] == ["0", "1", "2"]


def test_bulk_upsert_links_rejects_non_positive_chunk_size() -> None:
    # Non-positive chunk size rejected for links too.
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    datahub_api.bulk_upsert_links = lambda **kwargs: LinkBulkOperationResultCollection(items=[])
    with pytest.raises(DocumentOperationError, match="chunk_size"):
        client.documents.bulk_upsert_links([_link_item(to_id="1")], chunk_size=0)


def test_bulk_upsert_documents_rejects_non_mapping_inputs() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    datahub_api.bulk_upload_internal_documents = lambda **kwargs: BulkOperationResultCollection(
        items=[]
    )
    with pytest.raises(DocumentOperationError, match="Mapping or BaseVIEntity"):
        client.documents.bulk_upsert([object()])  # type: ignore[list-item]


def test_bulk_upsert_propagates_sas_error_as_document_operation_error() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    datahub_api.bulk_upload_internal_documents = lambda **kwargs: SasError(
        message="bad request", http_status_code=400
    )
    with pytest.raises(DocumentOperationError, match="bad request"):
        client.documents.bulk_upsert([{"objectTypeName": "person"}])


# ---------------------------------------------------------------------------
# A failed request must not discard the rows already confirmed
# ---------------------------------------------------------------------------


def _chunk_failure_client(failure: Any, *, rows_per_chunk: int = 1) -> tuple[Any, list[int]]:
    """Build a client whose second bulk request fails."""
    posts: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        items = body["items"]
        posts.append(len(items))
        if len(posts) == 2:
            if isinstance(failure, httpx2.Response):
                return failure
            raise failure
        return httpx2.Response(
            201,
            json={
                "name": "documents",
                "items": [
                    {"id": f"created-{len(posts)}-{index}", "entityType": "person"}
                    for index in range(rows_per_chunk)
                ],
            },
        )

    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")), posts


@pytest.mark.parametrize(
    ("label", "failure", "outcome_unknown", "status"),
    [
        ("timeout", httpx2.ReadTimeout("response lost"), True, None),
        ("server error", httpx2.Response(503, json={"message": "unavailable"}), True, 503),
        ("rejected", httpx2.Response(400, json={"message": "bad row"}), False, 400),
    ],
)
def test_a_failed_chunk_keeps_the_rows_already_written(
    label: str, failure: Any, outcome_unknown: bool, status: int | None
) -> None:
    client, posts = _chunk_failure_client(failure)
    rows = [
        {"objectTypeName": "person", "fieldValues": {"name": f"row{index}"}} for index in range(3)
    ]

    with client:
        with pytest.raises(BulkRequestError) as raised:
            client.documents.bulk_upsert(rows, chunk_size=1)

    error = raised.value
    assert len(posts) == 2, label
    # The first chunk's row is recoverable, and the caller is told where to resume.
    assert [row.id for row in error.completed] == ["created-1-0"]
    assert error.input_offset == 1
    assert error.item_count == 1
    assert error.outcome_unknown is outcome_unknown
    assert error.status_code == status
    # Still a DocumentOperationError, so existing handlers keep working.
    assert isinstance(error, BulkOperationError)


def test_a_short_response_is_reported_instead_of_silently_accepted() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(201, json={"name": "documents", "items": []})

    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    with sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
        with pytest.raises(BulkRequestError) as raised:
            client.documents.bulk_upsert([{"objectTypeName": "person"}], chunk_size=1)

    # Zero rows for one item used to come back as an empty success.
    assert raised.value.outcome_unknown is True
    assert raised.value.item_count == 1


def test_a_bad_row_in_a_later_chunk_keeps_the_earlier_ones() -> None:
    client, posts = _chunk_failure_client(
        httpx2.Response(201, json={"name": "documents", "items": []})
    )
    rows: list[Any] = [
        {"objectTypeName": "person"},
        "not a mapping",
    ]

    with client:
        with pytest.raises(BulkRequestError) as raised:
            client.documents.bulk_upsert(rows, chunk_size=1)

    error = raised.value
    assert [row.id for row in error.completed] == ["created-1-0"]
    assert error.input_offset == 1
    # Nothing was sent for the bad row, so the outcome is known.
    assert error.item_count == 0
    assert error.outcome_unknown is False


def test_link_upserts_report_the_same_way() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if len(body["items"]) and body["items"][0].get("fromObjectId") == "bad":
            return httpx2.Response(500, json={"message": "boom"})
        return httpx2.Response(
            200,
            json={"name": "links", "items": [{"id": "link-1"}]},
        )

    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    with sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
        with pytest.raises(BulkRequestError) as raised:
            client.documents.bulk_upsert_links(
                [_link_item(from_id="ok"), _link_item(from_id="bad")], chunk_size=1
            )

    assert [row.id for row in raised.value.completed] == ["link-1"]
    assert raised.value.outcome_unknown is True


def test_unreadable_success_body_after_a_link_write_is_uncertain() -> None:
    """A 200 the SDK cannot read is not proof that nothing was written."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if body["items"] and body["items"][0].get("fromObjectId") == "bad":
            # A proxy rewrote the body; the server still accepted the write.
            return httpx2.Response(200, text="<html>gateway error page</html>")
        return httpx2.Response(200, json={"name": "links", "items": [{"id": "link-1"}]})

    with _client(handler) as client:
        with pytest.raises(BulkRequestError) as raised:
            client.documents.bulk_upsert_links(
                [_link_item(from_id="ok"), _link_item(from_id="bad")], chunk_size=1
            )

    error = raised.value
    # The JSONDecodeError used to escape the chunk writer. _outcome_unknown
    # recognises neither a decode error nor a status of None, so it answered
    # False and the message told the caller to resend -- duplicating the links
    # the server had just created.
    assert error.outcome_unknown is True
    assert error.status_code == 200
    assert [row.id for row in error.completed] == ["link-1"]
    assert error.input_offset == 1
    assert "read the records back before resending" in str(error)


def test_unreadable_success_body_after_a_job_submit_is_uncertain() -> None:
    """An unreadable 201 means the job may be running, not that it never started."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(201, text="not json")

    with _client(handler) as client:
        with pytest.raises(MalformedResponseError) as raised:
            client.documents.submit_async_job(parameters={"entityTypeName": "alerts"})

    assert raised.value.status_code == 201
    assert "may have been applied" in str(raised.value)


def test_bulk_links_carry_the_document_link_type() -> None:
    """Without "@type" the service rejects the whole request as malformed."""
    seen, handler = _link_bulk_recorder()
    with _client(handler) as client:
        client.documents.bulk_upsert_links([_link_item(), {"@type": "Custom", **_link_item()}])

    items = json.loads(seen[0].content)["items"]
    assert [item["@type"] for item in items] == ["DocumentLink", "Custom"]


def test_an_update_item_needs_only_its_id() -> None:
    seen, handler = _link_bulk_recorder(lambda items: [{"id": "L1", "operation": "UPDATE"}])
    with _client(handler) as client:
        rows = client.documents.bulk_upsert_links([{"id": "L1", "fieldValues": {"note": "x"}}])

    assert json.loads(seen[0].content)["items"] == [
        {"id": "L1", "fieldValues": {"note": "x"}, "@type": "DocumentLink"}
    ]
    assert rows[0].operation == "UPDATE"


def test_result_row_keys_fail_before_sending_and_name_the_fix() -> None:
    """A create item in the result-row shape drew an opaque 400 for every item."""
    seen, handler = _link_bulk_recorder()
    result_shaped = {
        "relationshipTypeName": "knows",
        "fromEntityType": "person",
        "fromId": "1",
        "toEntityType": "person",
        "toId": "2",
    }
    with _client(handler) as client:
        with pytest.raises(BulkRequestError) as raised:
            client.documents.bulk_upsert_links([_link_item(), result_shaped], chunk_size=1)

    error = raised.value
    assert "item 1 is missing fromObjectTypeName, fromObjectId" in str(error)
    assert "fromEntityType -> fromObjectTypeName" in str(error)
    assert "toId -> toObjectId" in str(error)
    # The first chunk was sent and confirmed; nothing was sent for the bad item.
    assert len(seen) == 1
    assert len(error.completed) == 1
    assert error.input_offset == 1
    assert error.item_count == 0
    assert error.outcome_unknown is False


def test_a_create_item_without_a_relationship_type_is_refused() -> None:
    seen, handler = _link_bulk_recorder()
    item = _link_item()
    del item["relationshipTypeName"]
    with _client(handler) as client:
        with pytest.raises(BulkRequestError, match="item 0 is missing relationshipTypeName"):
            client.documents.bulk_upsert_links([item])
    assert seen == []
    qualified = {**item, "qualifiedTypeName": "person__knows"}
    with _client(handler) as client:
        client.documents.bulk_upsert_links([qualified])
    assert len(seen) == 1


def test_a_non_mapping_link_item_is_refused() -> None:
    with _client() as client:
        with pytest.raises(BulkRequestError, match="item 0 must be a Mapping"):
            client.documents.bulk_upsert_links([cast(Any, ["not", "a", "mapping"])])

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``bulk_upsert``, ``bulk_upsert_links`` and ``submit_async_job`` have native async twins.

Each twin sends the same requests as its sync method over the async transport,
splits the input into the same chunks, keeps the rows earlier chunks confirmed
when a later one fails, and reports the same outcome-unknown verdicts
Every test runs both modes over one ``httpx2.MockTransport``.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.documents import JobHandle
from sasvi.errors import (
    BulkOperationError,
    BulkRequestError,
    DocumentOperationError,
    MalformedResponseError,
)
from tests import shared_loop

MODES = ["sync", "async"]

Handler = Callable[[httpx2.Request], httpx2.Response]


def _client(handler: Handler) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _call(client: SVIClient, mode: str, method: str, *args: Any, **kwargs: Any) -> Any:
    if mode == "sync":
        return getattr(client.documents, method)(*args, **kwargs)
    return shared_loop.run(getattr(client.documents, f"{method}_async")(*args, **kwargs))


def _link(from_id: str = "1", to_id: str = "2") -> dict[str, Any]:
    return {
        "relationshipTypeName": "knows",
        "fromObjectTypeName": "person",
        "fromObjectId": from_id,
        "toObjectTypeName": "person",
        "toObjectId": to_id,
    }


def _rows(count: int) -> list[dict[str, Any]]:
    return [{"objectTypeName": "person", "fieldValues": {"name": f"row{n}"}} for n in range(count)]


def _echo_documents(posts: list[httpx2.Request]) -> Handler:
    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(request)
        items = json.loads(request.content)["items"]
        rows = [
            {"id": item["fieldValues"]["name"], "entityType": "person", "operation": "CREATE"}
            for item in items
        ]
        return httpx2.Response(201, json={"name": "documents", "items": rows})

    return handler


@pytest.mark.parametrize("mode", MODES)
def test_bulk_upsert_chunks_and_keeps_input_order(mode: str) -> None:
    posts: list[httpx2.Request] = []
    with _client(_echo_documents(posts)) as client:
        results = _call(client, mode, "bulk_upsert", _rows(5), chunk_size=2)

    assert [row.id for row in results] == ["row0", "row1", "row2", "row3", "row4"]
    assert all(row.succeeded for row in results)
    assert [len(json.loads(post.content)["items"]) for post in posts] == [2, 2, 1]
    assert {post.url.path for post in posts} == {"/svi-datahub/documents/bulk"}


@pytest.mark.parametrize("mode", MODES)
def test_bulk_upsert_masked_sends_the_content_item_type(mode: str) -> None:
    posts: list[httpx2.Request] = []
    with _client(_echo_documents(posts)) as client:
        _call(client, mode, "bulk_upsert", _rows(1), masked=True)

    assert posts[0].headers["Content-Item-Type"] == (
        "application/vnd.sas.investigation.data.masked.document+json"
    )


@pytest.mark.parametrize("mode", MODES)
def test_bulk_upsert_surfaces_every_per_row_error(mode: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        rows = [
            {"id": "1", "entityType": "person", "operation": "CREATE"},
            {"id": "2", "entityType": "person", "error": {"message": "bad row 2"}},
            {"id": "3", "entityType": "person", "error": {"message": "bad row 3"}},
        ]
        return httpx2.Response(200, json={"name": "documents", "items": rows})

    with _client(handler) as client:
        results = _call(client, mode, "bulk_upsert", _rows(3))

    assert [row.succeeded for row in results] == [True, False, False]
    assert [row.error for row in results if row.error] == [
        {"message": "bad row 2"},
        {"message": "bad row 3"},
    ]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("operation", ["bulk_upsert", "bulk_upsert_links"])
@pytest.mark.parametrize("chunk_size", [None, 3])
def test_an_empty_input_sends_no_request(mode: str, operation: str, chunk_size: int | None) -> None:
    posts: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(request)
        return httpx2.Response(200, json={"name": "x", "items": []})

    with _client(handler) as client:
        assert _call(client, mode, operation, [], chunk_size=chunk_size) == []
    assert posts == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("operation", ["bulk_upsert", "bulk_upsert_links"])
def test_a_non_positive_chunk_size_is_refused_before_any_request(mode: str, operation: str) -> None:
    posts: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(request)
        return httpx2.Response(500)

    with _client(handler) as client:
        with pytest.raises(DocumentOperationError, match="chunk_size"):
            _call(client, mode, operation, _rows(1), chunk_size=0)
    assert posts == []


def _second_chunk_fails(
    failure: Callable[[], httpx2.Response] | Exception,
) -> tuple[Handler, list[int]]:
    # A response is built per request: a shared one is consumed by the first mode.
    posts: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        items = json.loads(request.content)["items"]
        posts.append(len(items))
        if len(posts) == 2:
            if isinstance(failure, Exception):
                raise failure
            return failure()
        return httpx2.Response(
            201, json={"name": "documents", "items": [{"id": "created-1", "entityType": "person"}]}
        )

    return handler, posts


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("failure", "outcome_unknown", "status"),
    [
        (httpx2.ReadTimeout("response lost"), True, None),
        (lambda: httpx2.Response(503, json={"message": "unavailable"}), True, 503),
        (lambda: httpx2.Response(400, json={"message": "bad row"}), False, 400),
    ],
    ids=["timeout", "server-error", "rejected"],
)
def test_a_failed_chunk_keeps_the_rows_already_written(
    mode: str, failure: Any, outcome_unknown: bool, status: int | None
) -> None:
    handler, posts = _second_chunk_fails(failure)
    with _client(handler) as client:
        with pytest.raises(BulkRequestError) as raised:
            _call(client, mode, "bulk_upsert", _rows(3), chunk_size=1)

    error = raised.value
    assert posts == [1, 1]
    assert [row.id for row in error.completed] == ["created-1"]
    assert error.input_offset == 1
    assert error.item_count == 1
    assert error.outcome_unknown is outcome_unknown
    assert error.status_code == status
    assert isinstance(error, BulkOperationError)


@pytest.mark.parametrize("mode", MODES)
def test_every_failed_row_confirmed_before_a_failed_chunk_is_attached(mode: str) -> None:
    posts: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(1)
        if len(posts) == 3:
            return httpx2.Response(500, json={"message": "boom"})
        row = {"id": f"r{len(posts)}", "entityType": "person", "error": {"message": "dup"}}
        return httpx2.Response(201, json={"name": "documents", "items": [row]})

    with _client(handler) as client:
        with pytest.raises(BulkRequestError) as raised:
            _call(client, mode, "bulk_upsert", _rows(3), chunk_size=1)

    assert [row.id for row in raised.value.failures] == ["r1", "r2"]


@pytest.mark.parametrize("mode", MODES)
def test_a_short_response_is_an_unknown_outcome(mode: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(201, json={"name": "documents", "items": []})

    with _client(handler) as client:
        with pytest.raises(BulkRequestError) as raised:
            _call(client, mode, "bulk_upsert", _rows(1), chunk_size=1)

    assert raised.value.outcome_unknown is True
    assert raised.value.item_count == 1


@pytest.mark.parametrize("mode", MODES)
def test_a_bad_row_in_a_later_chunk_keeps_the_earlier_ones(mode: str) -> None:
    handler, posts = _second_chunk_fails(lambda: httpx2.Response(500))
    rows: list[Any] = [{"objectTypeName": "person"}, "not a mapping"]
    with _client(handler) as client:
        with pytest.raises(BulkRequestError) as raised:
            _call(client, mode, "bulk_upsert", rows, chunk_size=1)

    assert posts == [1]
    assert [row.id for row in raised.value.completed] == ["created-1"]
    assert raised.value.item_count == 0
    assert raised.value.outcome_unknown is False


def _links_handler(posts: list[httpx2.Request]) -> Handler:
    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(request)
        items = json.loads(request.content)["items"]
        if items and items[0].get("fromObjectId") == "bad":
            return httpx2.Response(500, json={"message": "boom"})
        if items and items[0].get("fromObjectId") == "garbled":
            return httpx2.Response(200, text="<html>gateway error page</html>")
        rows = [{"id": f"link-{item['toObjectId']}", "operation": "CREATE"} for item in items]
        return httpx2.Response(200, json={"name": "links", "items": rows})

    return handler


@pytest.mark.parametrize("mode", MODES)
def test_bulk_upsert_links_chunks_with_the_accepted_media_type(mode: str) -> None:
    posts: list[httpx2.Request] = []
    links = [_link(to_id=str(n)) for n in range(3)]
    with _client(_links_handler(posts)) as client:
        results = _call(client, mode, "bulk_upsert_links", links, chunk_size=2)

    assert [row.id for row in results] == ["link-0", "link-1", "link-2"]
    assert [len(json.loads(post.content)["items"]) for post in posts] == [2, 1]
    assert {post.headers["Content-Type"] for post in posts} == {
        "application/vnd.sas.collection+json"
    }
    sent = json.loads(posts[0].content)["items"][0]
    assert sent["@type"] == "DocumentLink"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("second", "status"), [("bad", 500), ("garbled", 200)], ids=["server-error", "unreadable"]
)
def test_a_failed_link_chunk_is_an_unknown_outcome(mode: str, second: str, status: int) -> None:
    posts: list[httpx2.Request] = []
    with _client(_links_handler(posts)) as client:
        with pytest.raises(BulkRequestError) as raised:
            _call(
                client,
                mode,
                "bulk_upsert_links",
                [_link(from_id="ok"), _link(from_id=second)],
                chunk_size=1,
            )

    error = raised.value
    assert [row.id for row in error.completed] == ["link-2"]
    assert error.outcome_unknown is True
    assert error.status_code == status


@pytest.mark.parametrize("mode", MODES)
def test_a_link_create_missing_a_field_is_refused_before_sending(mode: str) -> None:
    posts: list[httpx2.Request] = []
    with _client(_links_handler(posts)) as client:
        with pytest.raises(BulkRequestError, match="missing fromObjectTypeName, fromObjectId"):
            _call(client, mode, "bulk_upsert_links", [{"relationshipTypeName": "knows"}])
    assert posts == []


def _jobs_handler(posts: list[httpx2.Request], answer: httpx2.Response | None = None) -> Handler:
    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(request)
        if answer is not None:
            return answer
        body = json.loads(request.content)
        return httpx2.Response(201, json={**body, "id": "job-1", "status": "pending"})

    return handler


@pytest.mark.parametrize("mode", MODES)
def test_submit_async_job_sends_the_job_and_returns_a_handle(mode: str) -> None:
    posts: list[httpx2.Request] = []
    tasks = [{"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "person"}}]
    with _client(_jobs_handler(posts)) as client:
        handle = _call(
            client,
            mode,
            "submit_async_job",
            parameters={"type": "SEARCH_INDEX_LOADER", "deep": True},
            tasks=tasks,
            name="reindex",
            tags=["bulk"],
        )

    assert isinstance(handle, JobHandle)
    assert handle.id == "job-1"
    (post,) = posts
    assert post.url.path == "/svi-datahub/admin/asyncJobs"
    assert post.url.params["new"] == "true"
    body = json.loads(post.content)
    assert body["parameters"] == {"type": "SEARCH_INDEX_LOADER", "deep": "true"}
    assert body["tasks"] == tasks
    assert body["name"] == "reindex"
    assert body["tags"] == ["bulk"]


@pytest.mark.parametrize("mode", MODES)
def test_submit_async_job_reports_a_rejected_submission(mode: str) -> None:
    posts: list[httpx2.Request] = []
    with _client(_jobs_handler(posts, httpx2.Response(400, text="bad job"))) as client:
        with pytest.raises(DocumentOperationError, match="HTTP 400"):
            _call(client, mode, "submit_async_job", parameters={"type": "SEARCH_INDEX_LOADER"})


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("body", ["not json", "[1, 2]"], ids=["unreadable", "not-an-object"])
def test_an_unreadable_job_answer_is_an_uncertain_outcome(mode: str, body: str) -> None:
    posts: list[httpx2.Request] = []
    with _client(_jobs_handler(posts, httpx2.Response(201, text=body))) as client:
        with pytest.raises(MalformedResponseError) as raised:
            _call(client, mode, "submit_async_job", parameters={"entityTypeName": "alerts"})

    assert raised.value.status_code == 201
    assert "may have been applied" in str(raised.value)


@pytest.mark.parametrize("operation", ["bulk_upsert", "bulk_upsert_links", "submit_async_job"])
def test_the_async_twins_send_on_the_event_loop_thread(operation: str) -> None:
    threads: list[int] = []
    posts: list[httpx2.Request] = []
    handlers = {
        "bulk_upsert": _echo_documents(posts),
        "bulk_upsert_links": _links_handler(posts),
        "submit_async_job": _jobs_handler(posts),
    }
    inner = handlers[operation]

    def recording(request: httpx2.Request) -> httpx2.Response:
        threads.append(threading.get_ident())
        return inner(request)

    arguments: dict[str, tuple[tuple[Any, ...], dict[str, Any]]] = {
        "bulk_upsert": ((_rows(2),), {"chunk_size": 1}),
        "bulk_upsert_links": (([_link(), _link(to_id="3")],), {"chunk_size": 1}),
        "submit_async_job": ((), {"parameters": {"type": "SEARCH_INDEX_LOADER"}}),
    }
    args, kwargs = arguments[operation]

    async def run() -> int:
        await getattr(client.documents, f"{operation}_async")(*args, **kwargs)
        return threading.get_ident()

    with _client(recording) as client:
        loop_thread = shared_loop.run(run())

    assert threads and set(threads) == {loop_thread}

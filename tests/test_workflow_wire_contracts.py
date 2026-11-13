# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Workflow calls checked on the wire, through the generated request builders.

The service tests drive a fake API that never runs the generated
``_get_kwargs`` or ``_parse_response``. Two defects lived exactly there:
starting a process by definition id raised ``TypeError`` before anything was
sent, and an error response with an empty body parsed to ``None``, which the
workflow layer read as success. These tests go through ``SVIClient`` and a
mock transport so the generated code runs.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import WorkflowNotFoundError, WorkflowOperationError

_DEFINITION = {
    "id": "wf-1",
    "name": "investigation_workflow",
    "entityName": "investigation",
    "lastUpdatedAt": "2026-03-01T10:00:00Z",
}
_TASK = {
    "id": "task-1",
    "name": "Review",
    "processInstanceId": "process-1",
    "assignee": "analyst",
    "actions": [{"id": "approve", "name": "Approve"}],
}


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("token"))


def _start_handler(seen: list[httpx2.Request]) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        if request.method == "GET" and request.url.path.endswith("/workflows/wf-1"):
            return httpx2.Response(200, json=_DEFINITION)
        if request.method == "POST" and request.url.path.endswith("/workflows/wf-1/processes"):
            return httpx2.Response(200, json={"items": [{"id": "process-1"}], "count": 1})
        return httpx2.Response(404, json={"message": "unexpected", "httpStatusCode": 404})

    return handler


def _assert_started(seen: list[httpx2.Request], process_id: Any) -> None:
    assert process_id == "process-1"
    post = seen[-1]
    assert post.method == "POST"
    assert json.loads(post.content) == [
        {"entityTypeName": "investigation", "entityInstanceId": "inv-1"}
    ]


def test_start_by_definition_id_sends_the_process_context() -> None:
    seen: list[httpx2.Request] = []
    with _client(_start_handler(seen)) as client:
        process = client.workflows.start(definition_id="wf-1", document_id="inv-1")
    _assert_started(seen, process.id)


def test_start_async_by_definition_id_sends_the_process_context() -> None:
    seen: list[httpx2.Request] = []

    async def run() -> Any:
        async with _client(_start_handler(seen)) as client:
            return await client.workflows.start_async(definition_id="wf-1", document_id="inv-1")

    process = asyncio.run(run())
    _assert_started(seen, process.id)


def test_definition_start_sends_the_process_context() -> None:
    seen: list[httpx2.Request] = []
    with _client(_start_handler(seen)) as client:
        definition = client.workflows.definitions.get(definition_id="wf-1")
        assert definition is not None
        process = definition.start(document_id="inv-1")
    _assert_started(seen, process.id)


def _task_handler(
    status: int, writes: list[httpx2.Request]
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path.endswith("/tasks/task-1"):
            return httpx2.Response(200, json=_TASK)
        writes.append(request)
        return httpx2.Response(status, content=b"")

    return handler


_TASK_WRITES: list[tuple[str, Callable[[Any], Any]]] = [
    ("assign", lambda task: task.assign("other")),
    ("claim", lambda task: task.claim(assignee="analyst")),
    ("release", lambda task: task.release()),
    ("complete", lambda task: task.complete(action={"id": "approve", "name": "Approve"})),
]


@pytest.mark.parametrize("status", [400, 500])
@pytest.mark.parametrize(("name", "write"), _TASK_WRITES, ids=[name for name, _ in _TASK_WRITES])
def test_task_write_with_an_empty_error_body_raises(
    status: int, name: str, write: Callable[[Any], Any]
) -> None:
    writes: list[httpx2.Request] = []
    with _client(_task_handler(status, writes)) as client:
        task = client.workflows.tasks.get(task_id="task-1")
        assert task is not None
        with pytest.raises(WorkflowOperationError) as excinfo:
            write(task)
    assert excinfo.value.status_code == status
    # A 500 on a PUT is retried by the transport; a 400 is not. Either way the
    # rejection is final: no refresh GET follows, as it did when it read as success.
    assert {request.method for request in writes} == {"PUT"}
    if status == 400:
        assert len(writes) == 1


_ASYNC_TASK_WRITES: list[tuple[str, Callable[[Any], Any]]] = [
    ("assign", lambda task: task.assign_async("other")),
    ("claim", lambda task: task.claim_async(assignee="analyst")),
    ("release", lambda task: task.release_async()),
    ("complete", lambda task: task.complete_async(action={"id": "approve", "name": "Approve"})),
]


@pytest.mark.parametrize(
    ("name", "write"), _ASYNC_TASK_WRITES, ids=[name for name, _ in _ASYNC_TASK_WRITES]
)
def test_async_task_write_with_an_empty_error_body_raises(
    name: str, write: Callable[[Any], Any]
) -> None:
    writes: list[httpx2.Request] = []

    async def run() -> None:
        async with _client(_task_handler(400, writes)) as client:
            task = await client.workflows.tasks.get_async(task_id="task-1")
            assert task is not None
            await write(task)

    with pytest.raises(WorkflowOperationError) as excinfo:
        asyncio.run(run())
    assert excinfo.value.status_code == 400
    assert [request.method for request in writes] == ["PUT"]


def test_an_empty_404_still_reads_as_missing_where_missing_is_tolerated() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(404, content=b"")

    with _client(handler) as client:
        assert client.workflows.definitions.get(definition_id="gone") is None


def test_an_empty_412_on_a_definition_update_is_not_a_success() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json=_DEFINITION)
        return httpx2.Response(412, content=b"")

    with _client(handler) as client, pytest.raises(WorkflowOperationError) as excinfo:
        client.workflows.definitions.delete(definition_id="wf-1")
    assert excinfo.value.status_code == 412
    assert not isinstance(excinfo.value, WorkflowNotFoundError)


def test_raw_relationship_patch_sends_a_json_patch_list() -> None:
    from sasvi._generated.datahub.models.json_patch_add_operation import JsonPatchAddOperation

    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"id": "link-1"})

    operation = JsonPatchAddOperation(op="add", path="/fieldValues/note", value="x")
    with _client(handler) as client:
        client.api.datahub.patch_relationship_link(field_id="link-1", if_match=3, body=[operation])
    assert seen, "the PATCH was never sent"
    assert seen[0].method == "PATCH"
    assert seen[0].headers["Content-Type"] == "application/json-patch+json"
    assert json.loads(seen[0].content) == [{"op": "add", "path": "/fieldValues/note", "value": "x"}]

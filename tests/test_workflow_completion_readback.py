# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What ``WorkflowTask.complete`` returns when the read-back after the PUT fails.

The completion PUT succeeded. The GET that refreshes the task then answers
404 (the task is gone, the expected outcome), 500 or 403. The fallback used
to catch every ``WorkflowOperationError`` and return the pre-completion
snapshot without a log line. Also the drift it hid: task and instance
refreshes raised the plain base class for a missing resource while the
definition refresh raised ``WorkflowNotFoundError``.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import WorkflowNotFoundError, WorkflowOperationError

_TASK = {
    "id": "task-1",
    "name": "Review",
    "processInstanceId": "process-1",
    "assignee": "analyst",
    "actions": [{"id": "approve", "name": "Approve"}],
}
_PROCESS = {"id": "process-1", "workflowName": "wf", "state": "RUNNING", "isSuspended": False}


def _handler(readback_status: int) -> Callable[[httpx2.Request], httpx2.Response]:
    gets = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal gets
        if request.method == "GET" and request.url.path.endswith("/processes/process-1"):
            return httpx2.Response(200, json=_PROCESS)
        if request.method == "GET" and "/tasks/" in request.url.path:
            gets += 1
            if gets == 1:
                return httpx2.Response(200, json=_TASK)
            return httpx2.Response(
                readback_status,
                json={"message": "backend down", "httpStatusCode": readback_status},
            )
        if request.method == "PUT" and request.url.path.endswith("/completed"):
            return httpx2.Response(204)
        return httpx2.Response(404, json={"message": "missing", "httpStatusCode": 404})

    return handler


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("t"))


def _complete(client: SVIClient, mode: str) -> object:
    if mode == "sync":
        task = client.workflows.tasks.get(task_id="task-1")
        assert task is not None
        return task.complete(action="Approve")

    async def run() -> object:
        task = await client.workflows.tasks.get_async(task_id="task-1")
        assert task is not None
        return await task.complete_async(action="Approve")

    return asyncio.run(run())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_task_gone_after_completion_returns_the_snapshot_and_warns(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    with _client(_handler(404)) as client, caplog.at_level(logging.WARNING, logger="sasvi"):
        result = _complete(client, mode)
    assert result.id == "task-1"  # type: ignore[attr-defined]
    assert any(
        "task-1" in message and "before the completion" in message for message in caplog.messages
    ), caplog.messages


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("status", [500, 403])
def test_any_other_readback_failure_propagates_with_its_status(mode: str, status: int) -> None:
    with _client(_handler(status)) as client, pytest.raises(WorkflowOperationError) as caught:
        _complete(client, mode)
    assert caught.value.status_code == status
    assert not isinstance(caught.value, WorkflowNotFoundError)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_task_and_instance_refresh_raise_the_not_found_subclass(mode: str) -> None:
    """C7-10: every handle's refresh raises ``WorkflowNotFoundError`` for a missing resource."""
    gone = False

    def handler(request: httpx2.Request) -> httpx2.Response:
        if gone:
            return httpx2.Response(404, json={"message": "gone", "httpStatusCode": 404})
        if request.url.path.endswith("/processes/process-1"):
            return httpx2.Response(200, json=_PROCESS)
        return httpx2.Response(200, json=_TASK)

    with _client(handler) as client:
        task = client.workflows.tasks.get(task_id="task-1")
        instance = client.workflows.get(instance_id="process-1")
        assert task is not None and instance is not None
        gone = True

        async def refresh_both() -> list[type[Exception]]:
            seen: list[type[Exception]] = []
            for handle in (task, instance):
                try:
                    await handle.refresh_async()
                except WorkflowOperationError as exc:
                    seen.append(type(exc))
            return seen

        if mode == "sync":
            for handle in (task, instance):
                with pytest.raises(WorkflowNotFoundError, match="was not found"):
                    handle.refresh()
        else:
            # One loop for both refreshes: the async client is bound to a loop.
            assert asyncio.run(refresh_both()) == [WorkflowNotFoundError] * 2

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A task completion is sent once, whatever happens to the response.

``PUT /tasks/{id}/completed`` changes workflow state. It is not an idempotent
replace, and it carries no ``If-Match``, so the conditional-write guard
does not see it. When the server applied it and the response was lost, the
default PUT retry sent it again, the task was gone, and the caller got a
definitive ``WorkflowNotFoundError`` for a completion that had succeeded.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import NetworkError

TASK = {
    "id": "T1",
    "name": "Review",
    "processInstanceId": "P1",
    "actions": [{"id": "approve", "name": "approve"}],
}


class Server:
    """Applies the completion, then loses the response."""

    def __init__(self, fault: str) -> None:
        self.fault = fault
        self.completed = False
        self.puts = 0

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if request.method == "GET" and path.endswith("/tasks/T1"):
            return httpx2.Response(200, json=TASK)
        if request.method == "PUT" and path.endswith("/T1/completed"):
            self.puts += 1
            if self.completed:
                return httpx2.Response(404, json={"message": "task T1 not found"})
            self.completed = True
            if self.fault == "read-timeout":
                raise httpx2.ReadTimeout("read timed out", request=request)
            return httpx2.Response(503, json={"message": "gateway lost the upstream answer"})
        return httpx2.Response(404, json={"message": f"no route for {path}"})


def _client(server: Server) -> SVIClient:
    transport = httpx2.MockTransport(server)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
    )


def _complete(client: SVIClient, kind: str) -> Any:
    action = {"id": "approve", "name": "approve"}
    if kind == "sync":
        return client.workflows.tasks.get(task_id="T1").complete(action=action)

    async def run() -> Any:
        task = await client.workflows.tasks.get_async(task_id="T1")
        return await task.complete_async(action=action)

    return asyncio.run(run())


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_a_lost_response_is_reported_as_uncertain_not_as_a_missing_task(kind: str) -> None:
    server = Server("read-timeout")

    with pytest.raises(NetworkError) as caught:
        _complete(_client(server), kind)

    assert caught.value.outcome_unknown is True
    assert server.puts == 1
    assert server.completed is True


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_a_gateway_error_does_not_send_the_completion_again(kind: str) -> None:
    server = Server("503")

    with pytest.raises(Exception) as caught:  # noqa: PT011 - the type is asserted below
        _complete(_client(server), kind)

    assert getattr(caught.value, "status_code", None) == 503
    assert server.puts == 1

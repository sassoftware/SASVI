# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``WorkflowInstance.current_tasks`` lists every task and binds the username.

It read one default page of 20 and returned it as the instance's tasks with
nothing saying more existed, and it built its task service without the
configured username, so ``claim()`` without an assignee failed on a task it
returned while the same task from ``tasks.get()`` claimed for that user.
"""

from __future__ import annotations

import asyncio

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.workflows.service import WorkflowsService

_PROCESS = {"id": "process-1", "workflowName": "wf", "state": "RUNNING", "isSuspended": False}
_TASKS = [
    {"id": f"task-{n}", "name": "Review", "processInstanceId": "process-1"} for n in range(25)
]


class _Tenant:
    def __init__(self) -> None:
        self.task_pages: list[tuple[int, int]] = []
        self.claims: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if request.method == "GET" and path.endswith("/processes/process-1"):
            return httpx2.Response(200, json=_PROCESS)
        if request.method == "GET" and path.endswith("/tasks"):
            start = int(request.url.params.get("start", 0))
            limit = int(request.url.params.get("limit", 20))
            self.task_pages.append((start, limit))
            return httpx2.Response(
                200,
                json={"items": _TASKS[start : start + limit], "count": len(_TASKS), "start": start},
            )
        if request.method == "GET" and "/tasks/" in path:
            return httpx2.Response(200, json=_TASKS[0])
        if request.method == "PUT" and "/tasks/" in path:
            self.claims.append(path)
            return httpx2.Response(204)
        return httpx2.Response(404, json={"message": "missing", "httpStatusCode": 404})


def _service(tenant: _Tenant) -> tuple[SVIClient, WorkflowsService]:
    transport = httpx2.MockTransport(tenant)
    config = SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = SVIClient(config=config, auth=StaticTokenProvider("t"))
    return client, WorkflowsService(workflows_api=client.api.workflows, current_username="me")


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_current_tasks_lists_past_the_first_page(mode: str) -> None:
    tenant = _Tenant()
    client, workflows = _service(tenant)
    with client:
        if mode == "sync":
            instance = workflows.get(instance_id="process-1")
            assert instance is not None
            tasks = instance.current_tasks()
        else:

            async def run() -> list[object]:
                instance = await workflows.get_async(instance_id="process-1")
                assert instance is not None
                return list(await instance.current_tasks_async())

            tasks = asyncio.run(run())  # type: ignore[assignment]
    assert len(tasks) == len(_TASKS)
    assert tenant.task_pages[0][0] == 0
    assert len(tenant.task_pages) >= 1
    assert sum(limit for _, limit in tenant.task_pages) >= len(_TASKS)


def test_a_task_from_current_tasks_claims_for_the_configured_user() -> None:
    tenant = _Tenant()
    client, workflows = _service(tenant)
    with client:
        instance = workflows.get(instance_id="process-1")
        assert instance is not None
        task = instance.current_tasks()[0]
        task.claim()
    assert tenant.claims, "claim() without an assignee was refused"

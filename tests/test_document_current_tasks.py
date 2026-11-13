# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``Document.current_tasks`` lists every task of the document.

It read one default page of 20 and returned it as the document's tasks, with
nothing saying more existed. ``WorkflowInstance.current_tasks`` already paged to
the end; the document method now does the same.
"""

from __future__ import annotations

import asyncio

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider

_TASKS = [
    {"id": f"task-{n:03d}", "name": "Review", "processInstanceId": "process-1"} for n in range(130)
]


class _Tenant:
    def __init__(self) -> None:
        self.task_pages: list[tuple[int, int]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if request.method == "GET" and path.endswith("/workflows/processes/tasks"):
            start = int(request.url.params.get("start", 0))
            limit = int(request.url.params.get("limit", 20))
            self.task_pages.append((start, limit))
            return httpx2.Response(
                200,
                json={"items": _TASKS[start : start + limit], "count": len(_TASKS), "start": start},
            )
        if request.method == "GET" and path.startswith("/svi-datahub/documents/"):
            tail = path.rsplit("/", 1)[-1]
            return httpx2.Response(
                200, json={"id": tail, "objectTypeName": "person", "fieldValues": {}}
            )
        return httpx2.Response(404, json={"message": "missing", "httpStatusCode": 404})


def _client(tenant: _Tenant) -> SVIClient:
    transport = httpx2.MockTransport(tenant)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
    )


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_document_current_tasks_lists_past_the_first_page(mode: str) -> None:
    tenant = _Tenant()
    client = _client(tenant)
    with client:
        document = client.documents.get(entity_type_name="person", document_id="P1")
        assert document is not None
        if mode == "sync":
            tasks = document.current_tasks()
        else:
            tasks = asyncio.run(document.current_tasks_async())
    assert [task.id for task in tasks] == [task["id"] for task in _TASKS]
    assert len(tenant.task_pages) > 1
    assert tenant.task_pages[0][0] == 0

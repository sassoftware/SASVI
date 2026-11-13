# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Documented error statuses read any body the proxy sends.

A status the spec documents with several error models is parsed by a generated
union function over ``response.json()``, which the P-46 guard never rewrote, so
an empty or HTML 400 raised instead of returning the error model. And the
workflows error helper put a non-JSON body into the message untruncated.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx2
import pytest

import sasvi
from sasvi._generated.alerts.api.queues import update_queue
from sasvi._generated.alerts.models.error_2 import Error2
from sasvi._generated.alerts.models.queue_rep import QueueRep
from sasvi._generated.workflows.api.tasks import update_claim_workflow_task
from sasvi._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from sasvi.auth import StaticTokenProvider


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        (b"", "application/json"),
        (b"<html><body>Bad Gateway</body></html>", "text/html"),
        (b'{"message": "nope", "httpStatusCode": 400, "version": 2}', "application/json"),
    ],
    ids=["empty", "html", "json"],
)
def test_a_documented_400_with_several_models_tolerates_any_body(
    body: bytes, content_type: str
) -> None:
    """The union parser raised on an empty or HTML 400 instead of returning Error2."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(400, content=body, headers={"content-type": content_type})

    with _client(handler) as client:
        response = update_queue.sync_detailed(
            client=client.api.alerts._client, queue_id="q1", body=QueueRep(queue_name="Ops")
        )

    assert response.status_code == 400
    assert isinstance(response.parsed, Error2)
    assert response.parsed.http_status_code == 400
    if body.startswith(b"{"):
        assert response.parsed.message == "nope"


def test_a_non_json_workflow_error_body_is_truncated_in_the_message() -> None:
    """A large HTML 500 landed in full in the error message and every log line."""
    html = "<html>" + "x" * 5000 + "</html>"

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, text=html, headers={"content-type": "text/html"})

    with _client(handler) as client:
        response = update_claim_workflow_task.sync_detailed(
            client=client.api.workflows._client, task_id="t1", body=WorkflowTaskRep()
        )

    assert response.status_code == 500
    assert response.parsed is not None
    assert len(response.parsed.message) <= 512

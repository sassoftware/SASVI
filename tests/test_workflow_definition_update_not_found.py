# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A 404 on the definition-update PUT keeps its status and server message.

The PUT ran with ``missing_is_none=True``, so the 404 became ``None`` and the
service raised a hand-built ``WorkflowNotFoundError`` with ``status_code``
``None``, no details and the server's body gone, unlike every other write.
"""

from __future__ import annotations

import asyncio

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import WorkflowNotFoundError
from sasvi.workflows.service import WorkflowDefinitionUpdate

_DEFINITION = {
    "id": "wf-1",
    "name": "investigation_workflow",
    "entityName": "investigation",
    "lastUpdatedAt": "2026-03-01T10:00:00Z",
}


def _client(body: dict[str, object] | None) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json=_DEFINITION)
        if request.method == "PUT":
            return httpx2.Response(404) if body is None else httpx2.Response(404, json=body)
        return httpx2.Response(405)

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("t"))


_BODY = {"message": "definition wf-1 was deleted", "httpStatusCode": 404}


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("body", [_BODY, None], ids=["json", "empty"])
def test_a_put_404_raises_the_typed_not_found_with_its_fields(
    mode: str, body: dict[str, object] | None
) -> None:
    with _client(body) as client, pytest.raises(WorkflowNotFoundError) as caught:
        if mode == "sync":
            client.workflows.definitions.update(
                definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="x")
            )
        else:
            asyncio.run(
                client.workflows.definitions.update_async(
                    definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="x")
                )
            )
    assert caught.value.status_code == 404
    if body is not None:
        assert "was deleted" in str(caught.value)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Two admin methods could not name the path argument their endpoint needs.

`admin.alert_actions.perform(body=)` called `create_perform_actions` without its
required `action_type`, and `admin.transaction_types.reconstruct(body=)` called
`reconstruct_transaction` without its required `transaction_type_id`. Both
raised `TypeError` on every call against the real facade. The older tests passed
because their fakes accept `**kwargs`.

These tests run the real facade over `httpx2.MockTransport` and assert the path
and the body that reach the wire.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi._generated.alerts.models import ActionRequestCollectionRep
from sasvi.auth import StaticTokenProvider

MODES = ["sync", "async"]
_ALERT_ID = "924988ff-bdc3-466b-af16-1bb4a91937de"
_ACTION_BODY = {"items": [{"alertIds": [_ALERT_ID], "actionType": "CHECKOUT", "user": "analyst"}]}


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _recording(
    payload: dict[str, Any],
) -> tuple[list[httpx2.Request], Callable[[httpx2.Request], httpx2.Response]]:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=payload)

    return seen, handler


@pytest.mark.parametrize(
    "body",
    [_ACTION_BODY, ActionRequestCollectionRep.from_dict(_ACTION_BODY)],
    ids=["mapping", "generated-model"],
)
def test_perform_posts_the_body_to_the_action_type_path(body: Any) -> None:
    seen, handler = _recording({"start": 0, "count": 1, "items": [{"alertChanged": True}]})
    client = _client(handler)

    result = client.admin.alert_actions.perform(action_type="CHECKOUT", body=body)

    assert [(r.method, r.url.path) for r in seen] == [("POST", "/svi-alert/alertActions/CHECKOUT")]
    assert seen[0].url.query == b""
    assert json.loads(seen[0].content) == _ACTION_BODY
    assert result == {"start": 0, "count": 1, "items": [{"alertChanged": True}]}


def test_perform_requires_the_action_type() -> None:
    client = _client(lambda request: httpx2.Response(500))
    with pytest.raises(TypeError, match="action_type"):
        client.admin.alert_actions.perform(body=_ACTION_BODY)  # type: ignore[call-arg]


@pytest.mark.parametrize("mode", MODES)
def test_reconstruct_posts_to_the_transaction_type_path(mode: str) -> None:
    seen, handler = _recording({"id": 7, "name": "ach_payment"})
    service = _client(handler).admin.transaction_types

    if mode == "sync":
        record = service.reconstruct(transaction_type_id="7")
    else:
        record = asyncio.run(service.reconstruct_async(transaction_type_id="7"))

    assert [(r.method, r.url.path) for r in seen] == [
        ("POST", "/svi-datahub/admin/transactions/7/reconstruct")
    ]
    assert seen[0].url.query == b""
    # The spec says the request body should be empty.
    assert seen[0].content == b""
    assert record is not None
    assert record.name == "ach_payment"


@pytest.mark.parametrize("mode", MODES)
def test_reconstruct_quotes_the_transaction_type_id(mode: str) -> None:
    seen, handler = _recording({"id": 7, "name": "ach_payment"})
    service = _client(handler).admin.transaction_types

    if mode == "sync":
        service.reconstruct(transaction_type_id="7/../8")
    else:
        asyncio.run(service.reconstruct_async(transaction_type_id="7/../8"))

    assert seen[0].url.raw_path == b"/svi-datahub/admin/transactions/7%2F..%2F8/reconstruct"

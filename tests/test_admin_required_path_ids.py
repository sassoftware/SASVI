# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An empty path id is refused before any request leaves.

``queues.get(queue_id="")`` sent ``GET /svi-alert/queues/``, the collection
route, and bound the whole collection as one ``QueueRecord``;
``queues.delete(queue_id="")`` sent a DELETE to the collection. The admin
dispatchers now refuse a ``None`` or empty value for every keyword the
generated operation requires, which is how a path id reaches the wire.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError

MODES = ["sync", "async"]

# service, id keyword
SERVICES = [
    ("queues", "queue_id"),
    ("strategies", "strategy_id"),
    ("domains", "domain_id"),
    ("data_stores", "data_store_id"),
]
METHODS = ["get", "delete"]


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _run(client: sasvi.SVIClient, service: str, mode: str, method: str, **kwargs: Any) -> Any:
    target = getattr(client.admin, service)
    if mode == "sync":
        return getattr(target, method)(**kwargs)
    return asyncio.run(getattr(target, f"{method}_async")(**kwargs))


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("empty", ["", None], ids=["empty-string", "none"])
@pytest.mark.parametrize(("service", "id_kw"), SERVICES, ids=[s[0] for s in SERVICES])
def test_an_empty_path_id_is_refused_before_any_request(
    service: str, id_kw: str, empty: str | None, method: str, mode: str
) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"items": [{"id": "x1"}], "count": 1})

    with (
        _client(handler) as client,
        pytest.raises(AdminOperationError, match=f"{id_kw} must not be empty") as caught,
    ):
        _run(client, service, mode, method, **{id_kw: empty})

    assert seen == [], "nothing may be sent for an empty id"
    assert "nothing was sent" in str(caught.value)


@pytest.mark.parametrize("mode", MODES)
def test_an_empty_id_on_update_is_refused_before_the_etag_read(mode: str) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"id": "x1"}, headers={"ETag": '"v1"'})

    with (
        _client(handler) as client,
        pytest.raises(AdminOperationError, match="queue_id must not be empty"),
    ):
        _run(client, "queues", mode, "update", queue_id="", body={"id": "x1"})

    assert seen == []


@pytest.mark.parametrize("mode", MODES)
def test_an_optional_filter_left_out_still_goes_through(mode: str) -> None:
    """Only required keywords are checked; an omitted optional filter is still dropped."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"items": [], "count": 0})

    with _client(handler) as client:
        assert _run(client, "queues", mode, "list", user_id=None) == []

    (request,) = seen
    assert "userId" not in dict(request.url.params)


# These two build their own paths and bypass `_wire_kwargs`.
SELF_ROUTED = [
    ("search_types", "name", ["get"]),
    ("shapes", "shape_id", ["get", "delete"]),
]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("empty", ["", None], ids=["empty-string", "none"])
@pytest.mark.parametrize(
    ("service", "id_kw", "methods"), SELF_ROUTED, ids=[s[0] for s in SELF_ROUTED]
)
def test_a_self_routed_service_refuses_an_empty_path_id_too(
    service: str, id_kw: str, methods: list[str], empty: str | None, mode: str
) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=[])

    with _client(handler) as client:
        for method in methods:
            with pytest.raises(AdminOperationError, match=f"{id_kw} must not be empty"):
                _run(client, service, mode, method, **{id_kw: empty})
    assert seen == []

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every admin listing can be read to the end, and a short ``list()`` says so.

Seven admin ``list()`` methods sent no ``limit``, dropped the server's
``count`` and had no ``list_all``. The spec default page is 10 rows, so a tenant
with 37 queues got 10 back with nothing to say 27 were missing.
``admin.search_types.list()`` did the same at a hardcoded 20.

``list()`` still reads one page. These tests pin the two things that close the
hole: a WARNING when the server's count exceeds the rows returned and the caller
chose no window, and a ``list_all()`` that returns every row whatever page size
it walks with.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError
from tests import shared_loop

# live-waiver: list_all_async, list_async -- the async twins share `_page_from_payload`
# and `bind_page` with the sync methods that tests/live/test_config_live.py walks on
# a tenant; the offline cases below run both sides against the same server.

ROWS = 37


@dataclass(frozen=True)
class _Listing:
    """One admin listing, its wire id key and the page the server defaults to."""

    service: str
    id_key: str
    default_limit: int = 10


LISTINGS: tuple[_Listing, ...] = (
    _Listing("queues", "queueId"),
    _Listing("domains", "domainId"),
    _Listing("alert_dispositions", "alertDispositionId"),
    _Listing("triage_definitions", "triageDefinitionId"),
    _Listing("routing_rules", "routingRuleId"),
    _Listing("enrichment_fields", "enrichmentFieldId"),
    _Listing("scenario_tags", "scenarioTagId"),
    _Listing("search_types", "name", default_limit=20),
    # These three already had `list_page`, so the WARNING pass
    # skipped them and `list()` handed back the server's 10-row default silently.
    _Listing("strategies", "strategyId"),
    _Listing("logic_expressions", "logicExpressionId"),
    _Listing("suppressed_scenarios", "suppressedScenarioId"),
)

MODES = ["sync", "async"]


def _server(
    listing: _Listing,
    requests: list[dict[str, str]],
    *,
    with_count: bool = True,
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        query = dict(request.url.params)
        requests.append(query)
        start = int(query.get("start", 0))
        limit = int(query.get("limit", listing.default_limit))
        items = [
            {listing.id_key: f"{listing.service}-{n}", "label": f"row {n}"} for n in range(ROWS)
        ][start : start + limit]
        payload: dict[str, Any] = {"items": items, "start": start, "limit": limit}
        if with_count:
            payload["count"] = ROWS
        return httpx2.Response(200, json=payload)

    return handler


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _run(client: sasvi.SVIClient, listing: _Listing, mode: str, method: str, **kwargs: Any) -> Any:
    service = getattr(client.admin, listing.service)
    if mode == "sync":
        return getattr(service, method)(**kwargs)
    return shared_loop.run(getattr(service, f"{method}_async")(**kwargs))


def _truncation_warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.WARNING and "returned" in record.getMessage()
    ]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("listing", LISTINGS, ids=lambda item: item.service)
def test_a_short_first_page_is_reported(
    listing: _Listing, mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """``list()`` reads one page and says how many rows it left behind."""
    requests: list[dict[str, str]] = []
    with _client(_server(listing, requests)) as client, caplog.at_level(logging.WARNING):
        rows = _run(client, listing, mode, "list")

    assert len(rows) == listing.default_limit
    assert len(requests) == 1
    warnings = _truncation_warnings(caplog)
    assert len(warnings) == 1, warnings
    assert f"returned {listing.default_limit} of {ROWS}" in warnings[0]
    assert "list_all" in warnings[0]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("listing", LISTINGS, ids=lambda item: item.service)
def test_list_all_reads_every_row_at_any_page_size(listing: _Listing, mode: str) -> None:
    """Page size changes the request count, never the rows."""
    results: dict[int, list[Any]] = {}
    for batch_size in (1, 100):
        requests: list[dict[str, str]] = []
        with _client(_server(listing, requests)) as client:
            rows = _run(client, listing, mode, "list_all", batch_size=batch_size)
        results[batch_size] = [row.id for row in rows]
        assert {query["limit"] for query in requests} == {str(batch_size)}

    expected = [f"{listing.service}-{n}" for n in range(ROWS)]
    assert results[1] == expected
    assert results[100] == expected


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("window", [{"limit": 5}, {"start": 3}], ids=["limit", "start"])
@pytest.mark.parametrize("listing", LISTINGS, ids=lambda item: item.service)
def test_a_caller_who_chose_the_window_is_not_warned(
    listing: _Listing, window: dict[str, int], mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A caller who passed ``start`` or ``limit`` asked for a part of the list."""
    with _client(_server(listing, [])) as client, caplog.at_level(logging.WARNING):
        rows = _run(client, listing, mode, "list", **window)

    assert rows
    assert _truncation_warnings(caplog) == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("listing", LISTINGS, ids=lambda item: item.service)
def test_no_count_means_no_warning(
    listing: _Listing, mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """Without a server count there is nothing to compare the page against."""
    handler = _server(listing, [], with_count=False)
    with _client(handler) as client, caplog.at_level(logging.WARNING):
        rows = _run(client, listing, mode, "list")

    assert len(rows) == listing.default_limit
    assert _truncation_warnings(caplog) == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("listing", LISTINGS, ids=lambda item: item.service)
def test_list_all_refuses_a_page_size_that_cannot_advance(listing: _Listing, mode: str) -> None:
    """A zero page size would loop, so it is a typed error before any request."""
    requests: list[dict[str, str]] = []
    with _client(_server(listing, requests)) as client, pytest.raises(AdminOperationError):
        _run(client, listing, mode, "list_all", batch_size=0)
    assert requests == []


@pytest.mark.parametrize("mode", MODES)
def test_a_bare_list_of_search_types_has_no_total(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """Some tenants answer ``/admin/config/types`` with a bare list of names."""
    (listing,) = [item for item in LISTINGS if item.service == "search_types"]

    def handler(request: httpx2.Request) -> httpx2.Response:
        start = int(request.url.params.get("start", 0))
        return httpx2.Response(200, json=["account", "party"] if start == 0 else [])

    with _client(handler) as client, caplog.at_level(logging.WARNING):
        listed = _run(client, listing, mode, "list")
        everything = _run(client, listing, mode, "list_all", batch_size=2)

    assert [row.name for row in listed] == ["account", "party"]
    assert [row.name for row in everything] == ["account", "party"]
    assert _truncation_warnings(caplog) == []


@pytest.mark.parametrize("mode", MODES)
def test_strategies_list_keeps_the_envelope_on_both_sides(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """``strategies.list_async`` bound to a bare list while ``list`` kept the page."""
    listing = _Listing("strategies", "strategyId")
    requests: list[dict[str, str]] = []
    with _client(_server(listing, requests)) as client:
        service = client.admin.strategies
        if mode == "sync":
            page = service.list_page()
            rows = service.list_all(limit=1)
        else:
            page = shared_loop.run(service.list_page_async())
            rows = shared_loop.run(service.list_all_async(limit=1))

    assert page.total == ROWS
    assert len(rows) == ROWS


@pytest.mark.parametrize("mode", MODES)
def test_strategies_list_all_takes_the_plane_wide_keywords(mode: str) -> None:
    """``list_all(batch_size=, max_items=)`` works here as on every sibling."""
    listing = _Listing("strategies", "strategyId")
    requests: list[dict[str, str]] = []
    with _client(_server(listing, requests)) as client:
        rows = _run(client, listing, mode, "list_all", batch_size=5, max_items=12)

    assert len(rows) == 12
    assert {query["limit"] for query in requests} == {"5"}
    # `limit` is the older spelling of the page size and still works.
    with _client(_server(listing, requests := [])) as client:
        rows = _run(client, listing, mode, "list_all", limit=7)
    assert len(rows) == ROWS
    assert {query["limit"] for query in requests} == {"7"}

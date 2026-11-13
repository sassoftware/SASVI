# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the sync/async twin drifts that fixed.

Each test drives a real ``SVIClient`` over ``httpx2.MockTransport`` and asserts
the wire log, once through the sync twin and once through the async twin.

* ``Alert.refresh`` fetched the document twice. ``Alert.refresh_async`` fetched
  it once and had no not-found guard, so an empty document read set the snapshot
  to ``None``.
* ``Search.paths_from_async`` and ``Search.connect_to_async`` built their
  ``PathResults`` without a sync fetcher, so a sync ``iter_all()`` on the result
  stopped after page one.
* ``Alert.disposition`` listed the applicable dispositions twice per call.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import DocumentOperationError, SearchOperationError
from sasvi.search.results import PathResults
from tests import shared_loop

MODES = ["sync", "async"]


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://x.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
    )


class _AlertTenant:
    """A one-alert tenant that records every request."""

    def __init__(self) -> None:
        self.log: list[tuple[str, str]] = []
        self.bodies: list[dict[str, Any]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        self.log.append((request.method, path))
        if request.method == "POST":
            self.bodies.append(json.loads(request.content))
            return httpx2.Response(200, json={"items": [{"success": True, "alertId": "A1"}]})
        if path.endswith("/alertDispositions/D1/request"):
            return httpx2.Response(200, json={"alertIds": ["A1"], "dispositionId": "D1"})
        if path.endswith("/alerts/A1/alertDispositions"):
            items = [{"alertDispositionId": "D1", "id": "D1", "name": "Close"}]
            return httpx2.Response(200, json={"items": items, "count": 1})
        return httpx2.Response(
            200,
            json={"alertId": "A1", "id": "A1", "objectTypeName": "alerts", "fieldValues": {}},
        )


@pytest.mark.parametrize("mode", MODES)
def test_alert_refresh_reads_the_document_once(mode: str) -> None:
    tenant = _AlertTenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    tenant.log.clear()

    if mode == "sync":
        alert.refresh()
    else:
        shared_loop.run(alert.refresh_async())

    assert tenant.log == [
        ("GET", "/svi-datahub/documents/alerts/A1"),
        ("GET", "/svi-alert/alerts/A1"),
    ]


class _EmptyDatahub:
    """A Data Hub fake whose document read answers with no payload."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def get_document(self, **_kwargs: Any) -> None:
        self.calls.append("get_document")

    async def get_document_async(self, **_kwargs: Any) -> None:
        self.calls.append("get_document_async")


@pytest.mark.parametrize("mode", MODES)
def test_alert_refresh_raises_when_the_document_read_is_empty(mode: str) -> None:
    tenant = _AlertTenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    before = alert._runtime.snapshot
    fake = _EmptyDatahub()
    alert._runtime.datahub_api = fake  # type: ignore[assignment]
    tenant.log.clear()

    with pytest.raises(DocumentOperationError, match="was not found"):
        if mode == "sync":
            alert.refresh()
        else:
            shared_loop.run(alert.refresh_async())

    assert fake.calls == ["get_document" if mode == "sync" else "get_document_async"]
    assert alert._runtime.snapshot is before
    assert tenant.log == []


@pytest.mark.parametrize("mode", MODES)
def test_alert_disposition_lists_the_dispositions_once(mode: str) -> None:
    tenant = _AlertTenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    tenant.log.clear()

    if mode == "sync":
        alert.disposition(disposition_id="D1")
    else:
        shared_loop.run(alert.disposition_async(disposition_id="D1"))

    assert tenant.log == [
        ("GET", "/svi-alert/alerts/A1/alertDispositions"),
        ("GET", "/svi-alert/alertDispositions/D1/request"),
        ("POST", "/svi-alert/alertDecisions/D1"),
        # The document snapshot is re-read after the decision.
        ("GET", "/svi-datahub/documents/alerts/A1"),
    ]
    assert tenant.bodies[0]["alertDispositionName"] == "Close"


class _PathTenant:
    """Serves five paths, two per page, and sends no count."""

    total = 5

    def __init__(self) -> None:
        self.log: list[tuple[str, str, str]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        start = int(request.url.params.get("start", 0))
        limit = int(request.url.params.get("limit", 2))
        self.log.append((request.method, request.url.path, str(start)))
        items = [
            {"endpoints": [{"endpointType": "vertex", "type": "person", "id": f"v{index}"}]}
            for index in range(start, min(start + limit, self.total))
        ]
        return httpx2.Response(200, json={"items": items, "start": start, "limit": limit})


def _first_page(client: SVIClient, method: str, obtained: str) -> PathResults:
    search = client.search.text("x")
    if method == "paths_from":
        if obtained == "sync":
            return search.paths_from(("person", "1"), limit=2)
        return shared_loop.run(search.paths_from_async(("person", "1"), limit=2))
    other = client.search.text("y")
    if obtained == "sync":
        return search.connect_to(other, limit=2)
    return shared_loop.run(search.connect_to_async(other, limit=2))


async def _collect_async(page: PathResults) -> list[Any]:
    return [item async for item in page.iter_all_async()]


@pytest.mark.parametrize("walked", MODES)
@pytest.mark.parametrize("obtained", MODES)
@pytest.mark.parametrize(
    ("method", "path"),
    [("paths_from", "/svi-sand/paths"), ("connect_to", "/svi-sand/relatedObjects")],
)
def test_path_results_walk_every_page_in_either_mode(
    method: str, path: str, obtained: str, walked: str
) -> None:
    tenant = _PathTenant()
    page = _first_page(_client(tenant), method, obtained)

    if walked == "sync":
        items = list(page.iter_all())
    else:
        items = shared_loop.run(_collect_async(page))

    assert len(items) == 5
    assert tenant.log == [("POST", path, "0"), ("POST", path, "2"), ("POST", path, "4")]


def _full_page(**fetchers: Any) -> PathResults:
    tenant = _PathTenant()
    template = _first_page(_client(tenant), "paths_from", "sync")
    return PathResults(
        items=list(template.items),
        count=None,
        start=0,
        limit=2,
        raw=template.raw,
        **fetchers,
    )


def test_a_page_with_only_an_async_fetcher_refuses_a_sync_next_page() -> None:
    async def fetch(*, start: int) -> None:
        return None

    page = _full_page(anext_fetcher=fetch)

    with pytest.raises(SearchOperationError, match="next_page_async"):
        page.next_page()
    with pytest.raises(SearchOperationError, match="next_page_async"):
        list(page.iter_all())


def test_a_page_with_only_a_sync_fetcher_refuses_an_async_next_page() -> None:
    page = _full_page(next_fetcher=lambda *, start: None)

    with pytest.raises(SearchOperationError, match="sync fetcher"):
        shared_loop.run(page.next_page_async())


def test_a_page_with_no_fetcher_still_ends_quietly() -> None:
    page = _full_page()

    assert page.next_page() is None
    assert shared_loop.run(page.next_page_async()) is None

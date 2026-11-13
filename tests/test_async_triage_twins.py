# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for the native async twins of the triage loop.

The async guide documents the loop search ``summary_async``, hydrate,
``disposition_options``, ``disposition_async``. Hydration, the disposition
listing, the alerting-event read and both ``current_tasks`` methods had no
``_async`` twin, so that loop made blocking requests on the event loop thread.

Each twin test drives a real ``SVIClient`` over ``httpx2.MockTransport`` and
asserts one wire log for both modes, so the async twin sends what the sync
method sends. The last tests run the documented loop over a sync transport that
refuses any request made on a thread with a running event loop.
"""

# live-waiver: hydrate_async, hydrate_all_async, disposition_options_async,
# current_alerting_event_async, current_tasks_async -- each sends the requests of its
# sync method, which tests/live covers, and the wire log is compared here

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.alerts import Alert
from sasvi.auth import StaticTokenProvider
from sasvi.documents import Document
from sasvi.errors import SearchOperationError, SVIError
from sasvi.search.results import SearchResultRef, SearchResults

MODES = ["sync", "async"]

Handler = Callable[[httpx2.Request], httpx2.Response]
LogEntry = tuple[str, str, tuple[tuple[str, str], ...]]


def _client(sync_handler: Any, async_handler: Any = None) -> SVIClient:
    return SVIClient(
        config=SVIConfig(
            base_url="https://x.example.test",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(sync_handler)},
            async_httpx_args={"transport": httpx2.MockTransport(async_handler or sync_handler)},
        ),
        auth=StaticTokenProvider("t"),
    )


def _summary(hits: list[tuple[str, str]]) -> dict[str, Any]:
    results = [
        {"id": doc_id, "type": type_name, "label": doc_id, "fields": []}
        for type_name, doc_id in hits
    ]
    return {"visualizations": [{"type": "summary", "hitCount": len(hits), "results": results}]}


class _Tenant:
    """A small tenant that records every request it serves.

    ``hits`` is what a search returns. A document id in ``missing`` answers 404
    and one in ``broken`` answers 500.
    """

    def __init__(
        self,
        hits: list[tuple[str, str]] | None = None,
        *,
        missing: set[str] | None = None,
        broken: set[str] | None = None,
    ) -> None:
        self.hits = hits if hits is not None else [("person", "P1"), ("alerts", "A1")]
        self.missing = missing or set()
        self.broken = broken or set()
        self.log: list[LogEntry] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        self.log.append((request.method, path, tuple(sorted(request.url.params.items()))))
        return self.respond(request)

    def respond(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        tail = path.rsplit("/", 1)[-1]
        if tail in self.broken:
            return httpx2.Response(500, json={"message": f"boom {tail}"})
        if tail in self.missing:
            return httpx2.Response(404, json={"message": "not found"})
        if path == "/svi-sand/searches":
            return httpx2.Response(200, json=_summary(self.hits))
        if path.endswith("/workflows/processes/tasks"):
            items = [{"id": "T1", "name": "Review", "processInstanceId": "W1"}]
            return httpx2.Response(200, json={"items": items, "count": 1})
        if path.startswith("/svi-datahub/workflows/processes/"):
            return httpx2.Response(200, json={"id": tail, "name": "Flow"})
        if path.startswith("/svi-alert/alertingEvents/"):
            return httpx2.Response(200, json={"alertingEventId": tail, "id": tail})
        if path.endswith("/alertDispositions/D1/request"):
            return httpx2.Response(200, json={"alertIds": ["A1"], "dispositionId": "D1"})
        if path.endswith("/alertDispositions"):
            items = [{"alertDispositionId": "D1", "id": "D1", "name": "Close"}]
            return httpx2.Response(200, json={"items": items, "count": 1})
        if path.startswith("/svi-alert/alertDecisions/"):
            return httpx2.Response(200, json={"items": [{"success": True, "alertId": "A1"}]})
        if path.startswith("/svi-alert/alerts/"):
            return httpx2.Response(
                200, json={"alertId": tail, "id": tail, "currentAlertingEventId": "E1"}
            )
        type_name = path.split("/")[-2]
        return httpx2.Response(
            200, json={"id": tail, "objectTypeName": type_name, "fieldValues": {}}
        )


def _page(client: SVIClient) -> SearchResults:
    return client.search.text("x").summary()


def _paths(log: list[LogEntry]) -> list[tuple[str, str]]:
    return [(method, path) for method, path, _params in log]


# -- hydrate -----------------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("kind", ["hit", "ref"])
def test_hydrate_reads_the_same_document_in_either_mode(kind: str, mode: str) -> None:
    tenant = _Tenant()
    hit = _page(_client(tenant))[0]
    target = hit if kind == "hit" else hit.to_ref()
    tenant.log.clear()

    found = target.hydrate() if mode == "sync" else asyncio.run(target.hydrate_async())

    assert isinstance(found, Document)
    assert found.document_id == "P1"
    assert tenant.log == [
        (
            "GET",
            "/svi-datahub/documents/person/P1",
            (("depth", "0"), ("includeDisplayLabel", "true")),
        )
    ]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("kind", ["hit", "ref"])
def test_hydrate_resolves_an_alert_hit_through_the_alerts_service(kind: str, mode: str) -> None:
    tenant = _Tenant()
    hit = _page(_client(tenant))[1]
    target = hit if kind == "hit" else hit.to_ref()
    tenant.log.clear()

    found = target.hydrate() if mode == "sync" else asyncio.run(target.hydrate_async())

    assert isinstance(found, Alert)
    assert _paths(tenant.log) == [
        ("GET", "/svi-alert/alerts/A1"),
        ("GET", "/svi-datahub/documents/alerts/A1"),
    ]


@pytest.mark.parametrize("mode", MODES)
def test_hydrate_returns_none_for_a_deleted_document(mode: str) -> None:
    tenant = _Tenant(missing={"P1"})
    hit = _page(_client(tenant))[0]

    found = hit.hydrate() if mode == "sync" else asyncio.run(hit.hydrate_async())

    assert found is None


@pytest.mark.parametrize("mode", MODES)
def test_an_unbound_reference_refuses_to_hydrate(mode: str) -> None:
    ref = SearchResultRef(entity_type_name="person", document_id="P1")

    with pytest.raises(SearchOperationError, match="not bound"):
        if mode == "sync":
            ref.hydrate()
        else:
            asyncio.run(ref.hydrate_async())


# -- hydrate_all -------------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_hydrate_all_keeps_hit_order_and_none_for_a_deleted_hit(mode: str) -> None:
    hits = [("person", "P1"), ("alerts", "A1"), ("person", "P2"), ("person", "P3")]
    tenant = _Tenant(hits, missing={"P2"})
    page = _page(_client(tenant))
    tenant.log.clear()

    found = page.hydrate_all() if mode == "sync" else asyncio.run(page.hydrate_all_async())

    assert [type(item).__name__ for item in found] == ["Document", "Alert", "NoneType", "Document"]
    assert [item.document_id for item in found if item is not None] == ["P1", "A1", "P3"]
    # The async fan-out interleaves the requests, so compare the logs as a
    # multiset. Each hit still costs exactly what it costs in the sync method.
    assert sorted(tenant.log) == sorted([
        (
            "GET",
            "/svi-datahub/documents/person/P1",
            (("depth", "0"), ("includeDisplayLabel", "true")),
        ),
        ("GET", "/svi-alert/alerts/A1", ()),
        (
            "GET",
            "/svi-datahub/documents/alerts/A1",
            (("depth", "0"), ("includeDisplayLabel", "true")),
        ),
        (
            "GET",
            "/svi-datahub/documents/person/P2",
            (("depth", "0"), ("includeDisplayLabel", "true")),
        ),
        (
            "GET",
            "/svi-datahub/documents/person/P3",
            (("depth", "0"), ("includeDisplayLabel", "true")),
        ),
    ])


class _SlowTenant(_Tenant):
    """An async handler that counts the requests in flight at once."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.in_flight = 0
        self.peak = 0

    async def serve(self, request: httpx2.Request) -> httpx2.Response:
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        try:
            for _ in range(5):
                await asyncio.sleep(0)
            return self(request)
        finally:
            self.in_flight -= 1


def test_hydrate_all_async_runs_at_most_eight_reads_at_once() -> None:
    hits = [("person", f"P{index}") for index in range(30)]
    tenant = _SlowTenant(hits)
    page = _page(_client(tenant, tenant.serve))

    found = asyncio.run(page.hydrate_all_async())

    assert [item.document_id for item in found if item is not None] == [h[1] for h in hits]
    assert tenant.peak == 8


def test_hydrate_all_async_raises_the_first_failure_after_every_read_settled() -> None:
    hits = [("person", f"P{index}") for index in range(12)]
    tenant = _SlowTenant(hits, broken={"P3", "P7"})
    page = _page(_client(tenant, tenant.serve))
    tenant.log.clear()
    leftover: list[int] = []

    async def run() -> None:
        try:
            await page.hydrate_all_async()
        finally:
            current = asyncio.current_task()
            leftover.append(len([t for t in asyncio.all_tasks() if t is not current]))

    with pytest.raises(SVIError, match="P3|boom") as caught:
        asyncio.run(run())

    assert "P7" not in str(caught.value)
    assert leftover == [0]
    assert tenant.in_flight == 0
    assert sorted(path for _method, path in _paths(tenant.log)) == sorted(
        f"/svi-datahub/documents/person/P{index}" for index in range(12)
    )


def test_hydrate_all_async_on_an_empty_page_sends_nothing() -> None:
    tenant = _Tenant([])
    page = _page(_client(tenant))
    tenant.log.clear()

    assert asyncio.run(page.hydrate_all_async()) == []
    assert tenant.log == []


# -- alert reads -------------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_disposition_options_lists_the_alert_dispositions(mode: str) -> None:
    tenant = _Tenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    assert alert is not None
    tenant.log.clear()

    if mode == "sync":
        options = alert.disposition_options()
    else:
        options = asyncio.run(alert.disposition_options_async())

    assert [option.id for option in options] == ["D1"]
    assert tenant.log == [
        (
            "GET",
            "/svi-alert/alerts/A1/alertDispositions",
            # The listing is walked 100 rows at a time, not read as one
            # default page of 10.
            (("limit", "100"), ("sortBy", "creationTimeStamp:descending"), ("start", "0")),
        )
    ]


@pytest.mark.parametrize("mode", MODES)
def test_current_alerting_event_reads_the_event_with_labels(mode: str) -> None:
    tenant = _Tenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    assert alert is not None
    tenant.log.clear()

    if mode == "sync":
        event = alert.current_alerting_event()
    else:
        event = asyncio.run(alert.current_alerting_event_async())

    assert event is not None
    assert event.id == "E1"
    assert tenant.log == [
        (
            "GET",
            "/svi-alert/alertingEvents/E1",
            (("includeScenarioFiredEventLabels", "true"),),
        )
    ]


@pytest.mark.parametrize("mode", MODES)
def test_current_alerting_event_is_none_when_the_event_is_gone(mode: str) -> None:
    tenant = _Tenant(missing={"E1"})
    alert = _client(tenant).alerts.get(alert_id="A1")
    assert alert is not None

    if mode == "sync":
        event = alert.current_alerting_event()
    else:
        event = asyncio.run(alert.current_alerting_event_async())

    assert event is None


# -- current tasks -----------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_document_current_tasks_filters_on_the_document(mode: str) -> None:
    tenant = _Tenant()
    document = _client(tenant).documents.get(entity_type_name="person", document_id="P1")
    assert document is not None
    tenant.log.clear()

    if mode == "sync":
        tasks = document.current_tasks(include_only_workable_tasks=True)
    else:
        tasks = asyncio.run(document.current_tasks_async(include_only_workable_tasks=True))

    assert [task.id for task in tasks] == ["T1"]
    assert tenant.log == [
        (
            "GET",
            "/svi-datahub/workflows/processes/tasks",
            (
                ("filter", "and(eq(entityName,'person'),eq(entityInstanceId,'P1'))"),
                ("includeOnlyWorkableTasks", "true"),
                # The listing pages with list_all's batch size.
                ("limit", "100"),
                ("sortBy", "id:ascending"),
                ("start", "0"),
            ),
        )
    ]


@pytest.mark.parametrize("mode", MODES)
def test_instance_current_tasks_filters_on_the_instance(mode: str) -> None:
    tenant = _Tenant()
    instance = _client(tenant).workflows.get(instance_id="W1")
    assert instance is not None
    tenant.log.clear()

    if mode == "sync":
        tasks = instance.current_tasks()
    else:
        tasks = asyncio.run(instance.current_tasks_async())

    assert [task.id for task in tasks] == ["T1"]
    assert _paths(tenant.log) == [("GET", "/svi-datahub/workflows/processes/tasks")]
    assert dict(tenant.log[0][2])["filter"] == "eq(processInstanceId,'W1')"
    assert dict(tenant.log[0][2])["includeOnlyWorkableTasks"] == "false"


# -- the documented loop ------------------------------------------------------


class _LoopGuard:
    """A sync handler that refuses a request made on an event loop thread.

    A sync request from a worker thread is fine: that is how a thread-bridged
    twin such as ``Alert.disposition_async`` keeps the loop free. A sync request
    on a thread with a running loop is the blocking call this guard catches.
    """

    def __init__(self, tenant: _Tenant) -> None:
        self.tenant = tenant
        self.blocking: list[tuple[str, str]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return self.tenant(request)
        self.blocking.append((request.method, request.url.path))
        raise AssertionError(f"blocking {request.method} {request.url.path} on the event loop")


def test_the_documented_async_triage_loop_never_blocks_the_event_loop() -> None:
    tenant = _Tenant()
    guard = _LoopGuard(tenant)
    client = _client(guard, tenant)

    async def triage() -> list[str]:
        steps: list[str] = []
        page = await client.search.text("x").summary_async()
        for found in await page.hydrate_all_async():
            if isinstance(found, Alert):
                options = await found.disposition_options_async()
                event = await found.current_alerting_event_async()
                steps.append(f"event {event.id if event else None}")
                await found.disposition_async(disposition_id=options[0].id)
                steps.append("dispositioned")
            elif found is not None:
                tasks = await found.current_tasks_async()
                steps.append(f"tasks {[task.id for task in tasks]}")
        single = await page[1].hydrate_async()
        steps.append(type(single).__name__)
        return steps

    steps = asyncio.run(triage())

    assert steps == ["tasks ['T1']", "event E1", "dispositioned", "Alert"]
    assert guard.blocking == []
    assert ("POST", "/svi-alert/alertDecisions/D1") in _paths(tenant.log)


def test_the_loop_guard_catches_a_sync_hydrate_inside_a_coroutine() -> None:
    tenant = _Tenant()
    guard = _LoopGuard(tenant)
    client = _client(guard, tenant)

    async def triage() -> None:
        page = await client.search.text("x").summary_async()
        page[0].hydrate()

    with pytest.raises(AssertionError, match="blocking GET"):
        asyncio.run(triage())

    assert guard.blocking == [("GET", "/svi-datahub/documents/person/P1")]

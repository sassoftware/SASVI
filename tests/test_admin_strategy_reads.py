# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Strategy reads the alert-plane tools need: one strategy, counts, scenarios, queue metrics.

`strategies.get` did not exist, and neither strategy listing kept the
server's count. `strategies.scenarios` returned a pythonized dict whose
rows the spec typed as alerts. Queue metrics were reachable only through
the raw operation, with an undocumented `today` format and untyped rows.

Every case runs the sync method and its `_async` twin against one
`httpx2.MockTransport` server.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.admin import QueueMetricsRecord, ScenarioRecord, StrategyRecord
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminNotFoundError, AdminOperationError

MODES = ["sync", "async"]

_METRICS_ROW = {
    "id": "q-1",
    "name": "Triage",
    "active_alerts": 7,
    "num_serviceable": 5,
    "high_count": 1,
    "med_count": 2,
    "low_count": 3,
    "none_count": 1,
    "unscored_count": 0,
    "median_score": 412.5,
    "median_age": 30,
    "oldest": 96.25,
}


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


def _error(status: int) -> httpx2.Response:
    return httpx2.Response(
        status, json={"httpStatusCode": status, "message": f"status {status}", "errorCode": 1}
    )


def _recording(
    response: Callable[[httpx2.Request], httpx2.Response],
) -> tuple[list[httpx2.Request], Callable[[httpx2.Request], httpx2.Response]]:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return response(request)

    return seen, handler


# --- strategies.get ----------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_get_binds_one_strategy_and_keeps_its_etag(mode: str) -> None:
    seen, handler = _recording(
        lambda request: httpx2.Response(
            200,
            json={"strategyId": "s-1", "strategyName": "Fraud", "domainId": "d-1"},
            headers={"ETag": '"7"'},
        )
    )
    with _client(handler) as client:
        record = _run(client, "strategies", mode, "get", strategy_id="s-1")

    assert isinstance(record, StrategyRecord)
    assert (record.strategy_id, record.strategy_name, record.domain_id) == ("s-1", "Fraud", "d-1")
    assert record.etag == '"7"'
    (request,) = seen
    assert request.method == "GET"
    assert request.url.path.endswith("/strategies/s-1")


@pytest.mark.parametrize("mode", MODES)
def test_get_reads_a_missing_strategy_as_none(mode: str) -> None:
    with _client(lambda request: _error(404)) as client:
        assert _run(client, "strategies", mode, "get", strategy_id="gone") is None


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("status", [400, 500])
def test_get_raises_the_typed_error_for_any_other_failure(status: int, mode: str) -> None:
    """The raw operation returned the error payload; it read like an empty strategy."""
    with (
        _client(lambda request: _error(status)) as client,
        pytest.raises(AdminOperationError) as raised,
    ):
        _run(client, "strategies", mode, "get", strategy_id="s-1")

    assert raised.value.status_code == status


# --- pages that keep the server count ----------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_list_page_keeps_the_server_count(mode: str) -> None:
    seen, handler = _recording(
        lambda request: httpx2.Response(
            200, json={"items": [{"strategyId": "s-1"}, {"strategyId": "s-2"}], "count": 37}
        )
    )
    with _client(handler) as client:
        page = _run(client, "strategies", mode, "list_page", start=10, limit=2)

    assert [record.strategy_id for record in page.items] == ["s-1", "s-2"]
    assert page.total == 37
    (request,) = seen
    assert (request.url.params["start"], request.url.params["limit"]) == ("10", "2")


@pytest.mark.parametrize("mode", MODES)
def test_a_domains_strategy_page_keeps_the_server_count(mode: str) -> None:
    seen, handler = _recording(
        lambda request: httpx2.Response(200, json={"items": [{"strategyId": "s-1"}], "count": 12})
    )
    with _client(handler) as client:
        page = _run(
            client,
            "domains",
            mode,
            "strategies_page",
            domain_id="d-1",
            limit=1,
            filter_="eq(strategyStatus,'ACTIVE')",
        )

    assert [record.strategy_id for record in page.items] == ["s-1"]
    assert all(isinstance(record, StrategyRecord) for record in page.items)
    assert page.total == 12
    (request,) = seen
    assert request.url.path.endswith("/domains/d-1/strategies")
    assert request.url.params["limit"] == "1"
    assert request.url.params["filter"] == "eq(strategyStatus,'ACTIVE')"


def test_domains_strategies_still_returns_the_rows_of_one_page() -> None:
    handler = lambda request: httpx2.Response(  # noqa: E731
        200, json={"items": [{"strategyId": "s-1"}], "count": 12}
    )
    with _client(handler) as client:
        rows = client.admin.domains.strategies(domain_id="d-1")

    assert [record.strategy_id for record in rows] == ["s-1"]


# --- strategies.scenarios ----------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_scenarios_are_typed_records_in_a_counted_page(mode: str) -> None:
    seen, handler = _recording(
        lambda request: httpx2.Response(
            200,
            json={
                "name": "scenarios",
                "start": 0,
                "count": 14,
                "items": [
                    {
                        "scenarioId": "sc-1",
                        "scenarioName": "Too Many Claims",
                        "strategyId": "s-1",
                        "version": 3,
                        "tenantOnlyKey": "kept",
                    }
                ],
            },
        )
    )
    with _client(handler) as client:
        page = _run(client, "strategies", mode, "scenarios", strategy_id="s-1", start=0, limit=1)

    assert page.total == 14
    (scenario,) = page.items
    assert isinstance(scenario, ScenarioRecord)
    assert scenario.scenario_id == scenario.id == "sc-1"
    assert scenario.scenario_name == "Too Many Claims"
    assert scenario.strategy_id == "s-1"
    assert scenario.version == 3
    assert scenario.scenario_description is None
    assert scenario.raw_dict()["tenantOnlyKey"] == "kept"
    assert (
        repr(scenario) == "Scenario(scenario_id='sc-1', name='Too Many Claims', strategy_id='s-1')"
    )
    (request,) = seen
    assert request.url.path.endswith("/strategies/s-1/scenarios")
    assert (request.url.params["start"], request.url.params["limit"]) == ("0", "1")


@pytest.mark.parametrize("mode", MODES)
def test_an_unknown_strategy_has_an_empty_scenario_page(mode: str) -> None:
    """The service answers 200 with an empty collection, not 404."""
    handler = lambda request: httpx2.Response(200, json={"items": [], "count": 0})  # noqa: E731
    with _client(handler) as client:
        page = _run(client, "strategies", mode, "scenarios", strategy_id="no-such")

    assert page.items == []
    assert page.total == 0


@pytest.mark.parametrize("mode", MODES)
def test_a_rejected_scenario_read_raises_the_typed_error(mode: str) -> None:
    with (
        _client(lambda request: _error(400)) as client,
        pytest.raises(AdminOperationError) as raised,
    ):
        _run(client, "strategies", mode, "scenarios", strategy_id="s-1", limit=0)

    assert raised.value.status_code == 400


def test_a_scenario_record_reads_a_plain_mapping_too() -> None:
    scenario = ScenarioRecord({"scenarioId": "sc-9", "scenarioDescription": "Sanctions"})

    assert scenario.scenario_id == "sc-9"
    assert scenario.scenario_description == "Sanctions"
    assert scenario.version is None
    assert repr(scenario) == "Scenario(scenario_id='sc-9')"


# --- strategies.queue_metrics ------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_queue_metrics_default_to_midnight_utc_of_today(mode: str) -> None:
    seen, handler = _recording(lambda request: httpx2.Response(200, json=[_METRICS_ROW]))
    before = datetime.now(timezone.utc).date()
    with _client(handler) as client:
        rows = _run(client, "strategies", mode, "queue_metrics", strategy_id="s-1")
    after = datetime.now(timezone.utc).date()

    (request,) = seen
    assert request.url.path.endswith("/strategies/s-1/queues/metrics")
    assert request.url.params["today"] in {
        f"{day.isoformat()}T00:00:00Z" for day in (before, after)
    }
    (row,) = rows
    assert isinstance(row, QueueMetricsRecord)
    assert (row.queue_id, row.id, row.queue_name) == ("q-1", "q-1", "Triage")
    assert (row.active_alerts, row.num_serviceable) == (7, 5)
    assert (row.high_count, row.med_count, row.low_count) == (1, 2, 3)
    assert (row.none_count, row.unscored_count) == (1, 0)
    assert row.median_score == 412.5
    assert row.median_age_hours == 30.0
    assert row.oldest_age_hours == 96.25
    assert repr(row) == "QueueMetrics(queue_id='q-1', name='Triage', active_alerts=7)"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("today", "sent"),
    [
        (date(2026, 9, 30), "2026-09-30T00:00:00Z"),
        (
            datetime(2026, 9, 30, 0, 0, tzinfo=timezone(timedelta(hours=-4))),
            "2026-09-30T04:00:00Z",
        ),
        ("2026-09-30", "2026-09-30"),
    ],
    ids=["date", "aware-datetime", "string"],
)
def test_queue_metrics_send_the_day_the_caller_names(today: Any, sent: str, mode: str) -> None:
    seen, handler = _recording(lambda request: httpx2.Response(200, json=[]))
    with _client(handler) as client:
        rows = _run(client, "strategies", mode, "queue_metrics", strategy_id="s-1", today=today)

    assert rows == []
    assert seen[0].url.params["today"] == sent


@pytest.mark.parametrize("mode", MODES)
def test_queue_metrics_refuse_a_naive_datetime_before_any_request(mode: str) -> None:
    """Without an offset the service would read the instant in its own zone."""
    seen, handler = _recording(lambda request: httpx2.Response(200, json=[]))
    with _client(handler) as client, pytest.raises(AdminOperationError, match="UTC offset"):
        _run(
            client,
            "strategies",
            mode,
            "queue_metrics",
            strategy_id="s-1",
            today=datetime(2026, 9, 30),  # noqa: DTZ001 - the naive value is the case
        )

    assert seen == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("status", "expected"), [(400, AdminOperationError), (404, AdminNotFoundError)]
)
def test_a_rejected_queue_metrics_read_raises_the_typed_error(
    status: int, expected: type[AdminOperationError], mode: str
) -> None:
    with _client(lambda request: _error(status)) as client, pytest.raises(expected) as raised:
        _run(client, "strategies", mode, "queue_metrics", strategy_id="s-1", today="garbage")

    assert raised.value.status_code == status


def test_a_queue_with_no_alerts_reports_no_median() -> None:
    row = QueueMetricsRecord({"id": "q-2", "active_alerts": 0, "median_score": None})

    assert row.active_alerts == 0
    assert row.median_score is None
    assert row.median_age_hours is None
    assert row.oldest_age_hours is None
    assert row.high_count is None

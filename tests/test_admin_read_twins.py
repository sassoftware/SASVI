# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every alert-plane and data-store read has an async twin that sends the same request.

Five alert-plane services had ``update_async`` but no ``get_async``, so an async
caller (the MCP servers) had to thread-bridge or use the raw facade for the read
the guide's read-modify-write recipe starts with. The same gap covered the
per-domain, per-strategy and per-disposition reads, the alert metadata lookups
and the data-store helpers. Each case below drives one method sync and async
over ``httpx2.MockTransport`` and compares the wire log.
"""

# live-waiver: get_async, get_by_name_async, default_async, supported_database_types_async,
# credentials_async, table_names_async, table_details_async, for_alert_async,
# for_strategy_async, perform_async, request_async, queues_async, strategies_async,
# tags_async, alerts_async, extended_alerts_async, scenario_fired_events_async,
# fields_async, stored_object_async, summaries_async, list_dispositions_async,
# get_disposition_async, logical_delete_flag -- each twin sends the request of its sync
# method, which tests/live/test_config_live.py reads on a tenant, and the wire log is
# compared here; logical_delete_flag reads a key of the listing payload that read covers

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider
from tests import shared_loop

# service, method, kwargs, (expected method, expected path)
CASES: list[tuple[str, str, dict[str, Any], tuple[str, str]]] = [
    (
        "alert_dispositions",
        "get",
        {"disposition_id": "d1"},
        ("GET", "/svi-alert/alertDispositions/d1"),
    ),
    (
        "triage_definitions",
        "get",
        {"triage_definition_id": "t1"},
        ("GET", "/svi-alert/triageDefinitions/t1"),
    ),
    ("routing_rules", "get", {"routing_rule_id": "r1"}, ("GET", "/svi-alert/routingRules/r1")),
    (
        "enrichment_fields",
        "get",
        {"enrichment_field_id": "e1"},
        ("GET", "/svi-alert/enrichmentFields/e1"),
    ),
    ("scenario_tags", "get", {"scenario_tag_id": "g1"}, ("GET", "/svi-alert/scenarioTags/g1")),
    (
        "alert_dispositions",
        "for_alert",
        {"alert_id": "a1"},
        ("GET", "/svi-alert/alerts/a1/alertDispositions"),
    ),
    (
        "alert_dispositions",
        "for_strategy",
        {"strategy_id": "s1"},
        ("GET", "/svi-alert/strategies/s1/alertDispositions"),
    ),
    (
        "alert_dispositions",
        "perform",
        {"disposition_id": "d1", "body": {"items": []}},
        ("POST", "/svi-alert/alertDecisions/d1"),
    ),
    (
        "alert_dispositions",
        "request",
        {"disposition_id": "d1", "alert_id": "a1"},
        ("GET", "/svi-alert/alertDispositions/d1/request"),
    ),
    ("domains", "queues", {"domain_id": "m1"}, ("GET", "/svi-alert/domains/m1/queues")),
    ("domains", "strategies", {"domain_id": "m1"}, ("GET", "/svi-alert/domains/m1/strategies")),
    ("domains", "tags", {"domain_id": "m1"}, ("GET", "/svi-alert/domains/m1/scenarioTags")),
    ("strategies", "alerts", {"strategy_id": "s1"}, ("GET", "/svi-alert/strategies/s1/alerts")),
    (
        "strategies",
        "extended_alerts",
        {"strategy_id": "s1", "body": {"items": []}},
        ("POST", "/svi-alert/strategies/s1/alerts"),
    ),
    (
        "strategies",
        "scenario_fired_events",
        {"strategy_id": "s1"},
        ("GET", "/svi-alert/strategies/s1/scenarioFiredEvents"),
    ),
    ("alert_metadata", "fields", {}, ("GET", "/svi-alert/alertMetadata/fields")),
    ("alert_metadata", "stored_object", {}, ("GET", "/svi-alert/alertMetadata/storedObject")),
    ("alerting_event_metadata", "fields", {}, ("GET", "/svi-alert/alertingEventMetadata/fields")),
    ("scenarios", "list_dispositions", {}, ("GET", "/svi-alert/scenarioDispositions")),
    (
        "scenarios",
        "get_disposition",
        {"scenario_id": "c1"},
        ("GET", "/svi-alert/scenario/c1/scenarioDispositions"),
    ),
    (
        "data_stores",
        "get_by_name",
        {"name": "ds"},
        ("GET", "/svi-datahub/admin/dataStores"),
    ),
    ("data_stores", "default", {}, ("GET", "/svi-datahub/admin/dataStores/default")),
    (
        "data_stores",
        "supported_database_types",
        {},
        ("GET", "/svi-datahub/admin/dataStores/supportedDatabaseTypes"),
    ),
    (
        "data_stores",
        "credentials",
        {"data_store_id": "7"},
        ("GET", "/svi-datahub/admin/dataStores/7/credentials"),
    ),
    (
        "data_stores",
        "table_names",
        {"data_store_id": "7"},
        ("GET", "/svi-datahub/admin/dataStores/7/tables"),
    ),
    (
        "data_stores",
        "table_details",
        {"data_store_id": "7", "table_name": "t"},
        ("GET", "/svi-datahub/admin/dataStores/7/tables/t"),
    ),
]
_IDS = [f"{service}.{method}" for service, method, _, _ in CASES]


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _wire_log(
    service: str, method: str, kwargs: dict[str, Any], mode: str
) -> list[tuple[str, str]]:
    seen: list[tuple[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append((request.method, request.url.path))
        if request.url.path.endswith("/supportedDatabaseTypes"):
            return httpx2.Response(200, json=[])
        return httpx2.Response(200, json={"items": [], "count": 0, "id": "x"})

    with _client(handler) as client:
        target = getattr(client.admin, service)
        if mode == "sync":
            getattr(target, method)(**kwargs)
        else:
            shared_loop.run(getattr(target, f"{method}_async")(**kwargs))
    return seen


@pytest.mark.parametrize(("service", "method", "kwargs", "expected"), CASES, ids=_IDS)
def test_the_async_twin_sends_what_the_sync_read_sends(
    service: str, method: str, kwargs: dict[str, Any], expected: tuple[str, str]
) -> None:
    sync_log = _wire_log(service, method, kwargs, "sync")
    async_log = _wire_log(service, method, kwargs, "async")

    assert sync_log == [expected]
    assert async_log == sync_log


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_alert_actions_perform_sends_the_action_type_in_the_path(mode: str) -> None:
    assert _wire_log(
        "alert_actions",
        "perform",
        {"action_type": "CHECKOUT", "body": {"items": []}},
        mode,
    ) == [("POST", "/svi-alert/alertActions/CHECKOUT")]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_scenario_summaries_post_the_body(mode: str) -> None:
    assert _wire_log("scenarios", "summaries", {"body": {"items": []}}, mode) == [
        ("POST", "/svi-alert/scenarioDispositions/summaries")
    ]


def test_a_soft_deleted_disposition_says_so_in_the_listing() -> None:
    """``delete`` is a logical delete; the row stays listed with the flag set."""
    rows = [
        {"alertDispositionId": "live", "name": "Close"},
        {"alertDispositionId": "gone", "name": "Old", "logicalDeleteFlag": True},
    ]

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"items": rows, "count": 2})

    with _client(handler) as client:
        listed = client.admin.alert_dispositions.list()

    assert [row.logical_delete_flag for row in listed] == [False, True]
    assert [row.to_dict()["logical_delete_flag"] for row in listed] == [False, True]

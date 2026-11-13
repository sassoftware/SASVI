# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""What the committed generated clients put on the wire, and what they read back.

The generator emits one ``isinstance`` branch per request media type. When a
spec declares several media types for one schema, the branches share a body
type and the last one wins silently. ``POST /queues`` posted a single queue
under ``application/vnd.sas.collection+json`` that way, and two report queries
sent a malformed vendor type. These tests pin the wire for those operations,
and snapshot every operation where branches still compete so a regeneration
that moves a winner is a reviewable diff.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi._generated.alerts.models.alert_disposition_rep import AlertDispositionRep
from sasvi._generated.alerts.models.queue_rep import QueueRep
from sasvi._generated.alerts.models.report_user_date_query_rep import ReportUserDateQueryRep
from sasvi._generated.alerts.models.report_user_details_date_query_rep import (
    ReportUserDetailsDateQueryRep,
)
from sasvi.admin import AlertDispositionInput, QueueInput
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError
from tools.generate_sdk import SERVICE_SPECS, request_content_type_winners

_SNAPSHOT = Path(__file__).resolve().parent / "snapshots" / "request_content_types.json"


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _recorder(seen: list[httpx2.Request], status: int = 201) -> Callable[..., httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(status, json={"queueId": "q1", "queueName": "Ops"})

    return handler


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("form", ["spec", "body"])
def test_a_queue_is_created_as_one_json_object_not_a_collection(form: str, mode: str) -> None:
    """The last of three identical branches labelled the body a collection."""
    seen: list[httpx2.Request] = []
    kwargs: dict[str, Any] = (
        {"spec": QueueInput(queue_name="Ops", domain_id="d1", strategy_id="s1")}
        if form == "spec"
        else {"body": {"queueName": "Ops", "domainId": "d1"}}
    )
    with _client(_recorder(seen)) as client:
        if mode == "sync":
            client.admin.queues.create(**kwargs)
        else:
            from tests import shared_loop

            shared_loop.run(client.admin.queues.create_async(**kwargs))

    (request,) = seen
    assert request.headers["Content-Type"] == "application/json"
    # A typed spec gains the fields the service requires; a raw body is sent as is.
    expected: dict[str, Any] = {"queueName": "Ops", "domainId": "d1"}
    if form == "spec":
        expected |= {
            "strategyId": "s1",
            "userCreatedQueue": True,
            "queueStatus": "ACTIVE",
            "queueSticky": False,
        }
    assert json.loads(request.content) == expected


def _strategy(strategy_id: str, *, user_created: bool) -> dict[str, Any]:
    return {"strategyId": strategy_id, "domainId": "d1", "userCreatedStrategy": user_created}


def _queue_service(
    seen: list[httpx2.Request], strategies: list[dict[str, Any]]
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        if request.method == "GET":
            return httpx2.Response(
                200, json={"items": strategies, "count": len(strategies), "start": 0}
            )
        return httpx2.Response(201, json={"queueId": "q1", **json.loads(request.content)})

    return handler


def _create(client: sasvi.SVIClient, spec: QueueInput, mode: str) -> Any:
    if mode == "sync":
        return client.admin.queues.create(spec=spec)
    from tests import shared_loop

    return shared_loop.run(client.admin.queues.create_async(spec=spec))


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_queue_without_a_strategy_joins_its_domains_default(mode: str) -> None:
    """The service answered 400 "strategyId is required" to a typed create."""
    seen: list[httpx2.Request] = []
    strategies = [_strategy("custom", user_created=True), _strategy("dflt", user_created=False)]
    spec = QueueInput(queue_name="Ops", domain_id="d1", queue_sticky=True, queue_status="INACTIVE")
    with _client(_queue_service(seen, strategies)) as client:
        record = _create(client, spec, mode)

    lookup, post = seen
    assert lookup.url.path.endswith("/domains/d1/strategies")
    body = json.loads(post.content)
    assert body["strategyId"] == "dflt"
    # Values the caller chose are kept; only unset ones are filled.
    assert (body["queueSticky"], body["queueStatus"], body["userCreatedQueue"]) == (
        True,
        "INACTIVE",
        True,
    )
    assert record is not None and record.queue_id == "q1"


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_domain_with_one_user_strategy_uses_it(mode: str) -> None:
    seen: list[httpx2.Request] = []
    with _client(_queue_service(seen, [_strategy("only", user_created=True)])) as client:
        _create(client, QueueInput(queue_name="Ops", domain_id="d1"), mode)
    assert json.loads(seen[-1].content)["strategyId"] == "only"


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize(
    "strategies",
    [[], [_strategy("a", user_created=True), _strategy("b", user_created=True)]],
    ids=["none", "ambiguous"],
)
def test_no_single_default_strategy_fails_before_the_post(
    mode: str, strategies: list[dict[str, Any]]
) -> None:
    seen: list[httpx2.Request] = []
    with _client(_queue_service(seen, strategies)) as client:
        with pytest.raises(AdminOperationError, match="no single default strategy") as raised:
            _create(client, QueueInput(queue_name="Ops", domain_id="d1"), mode)
    assert [request.method for request in seen] == ["GET"]
    assert "strategy_id=" in str(raised.value.remediation)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_queue_with_neither_strategy_nor_domain_is_refused_unsent(mode: str) -> None:
    seen: list[httpx2.Request] = []
    with _client(_queue_service(seen, [])) as client:
        with pytest.raises(AdminOperationError, match="needs a strategy_id"):
            _create(client, QueueInput(queue_name="Ops"), mode)
    assert seen == []


def _disposition_service(seen: list[httpx2.Request]) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        # The service answers a create with 201 and the created disposition.
        body = json.loads(request.content)
        return httpx2.Response(201, json={**body, "logicalDeleteFlag": False})

    return handler


def _create_disposition(client: sasvi.SVIClient, mode: str, **kwargs: Any) -> Any:
    service = client.admin.alert_dispositions
    if mode == "sync":
        return service.create(**kwargs)
    from tests import shared_loop

    return shared_loop.run(service.create_async(**kwargs))


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_disposition_create_answered_201_returns_the_record(mode: str) -> None:
    """The spec documents 200, the service answers 201."""
    seen: list[httpx2.Request] = []
    spec = AlertDispositionInput(
        alert_disposition_name="Close",
        alert_disposition_id="d1",
        alert_disposition_resolution_code="NON_PRODUCTIVE",
    )
    with _client(_disposition_service(seen)) as client:
        record = _create_disposition(client, mode, spec=spec)
    assert record is not None
    assert (record.id, record.resolution_code) == ("d1", "NON_PRODUCTIVE")
    assert len(seen) == 1


def test_the_raw_disposition_create_parses_a_201() -> None:
    seen: list[httpx2.Request] = []
    with _client(_disposition_service(seen)) as client:
        rep = client.api.alerts.create_disposition(
            body=AlertDispositionRep(
                alert_disposition_name="Close", alert_disposition_resolution_code="PRODUCTIVE"
            )
        )
    assert isinstance(rep, AlertDispositionRep)
    assert rep.alert_disposition_resolution_code == "PRODUCTIVE"


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_typed_disposition_without_a_resolution_code_is_refused_unsent(mode: str) -> None:
    """The service requires the code; the SDK names it instead of inventing one."""
    seen: list[httpx2.Request] = []
    with _client(_disposition_service(seen)) as client:
        with pytest.raises(
            AdminOperationError, match="alert_disposition_resolution_code"
        ) as raised:
            _create_disposition(
                client, mode, spec=AlertDispositionInput(alert_disposition_name="X")
            )
    assert seen == []
    assert "NON_PRODUCTIVE" in str(raised.value.remediation)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_raw_disposition_body_is_sent_as_is(mode: str) -> None:
    seen: list[httpx2.Request] = []
    with _client(_disposition_service(seen)) as client:
        _create_disposition(client, mode, body={"alertDispositionName": "X"})
    assert json.loads(seen[0].content) == {"alertDispositionName": "X"}


def test_the_raw_queue_create_sends_application_json() -> None:
    seen: list[httpx2.Request] = []
    with _client(_recorder(seen)) as client:
        client.api.alerts.create_queue(body=QueueRep(queue_name="Ops"))
    assert seen[0].headers["Content-Type"] == "application/json"


@pytest.mark.parametrize(
    ("operation", "body"),
    [
        ("create_disposition_history_users_report_query", ReportUserDetailsDateQueryRep()),
        (
            "create_user_disposition_hierarchy_query",
            ReportUserDateQueryRep(begin="2026-01-01", end="2026-01-31"),
        ),
    ],
    ids=["history", "hierarchy"],
)
def test_report_queries_send_a_valid_media_type(operation: str, body: Any) -> None:
    """The spec's ``.../user.date.query/json`` is not a media type."""
    seen: list[httpx2.Request] = []
    with _client(_recorder(seen, status=200)) as client:
        getattr(client.api.alerts, operation)(body=body)
    assert seen[0].headers["Content-Type"] == "application/json"


def test_every_contested_request_content_type_is_the_one_on_record() -> None:
    """A spec refresh that moves a winner fails here, not on a tenant.

    Regenerate the snapshot after a reviewed change with::

        .venv/bin/python -c "import json, pathlib; from tools.generate_sdk import \\
            SERVICE_SPECS, request_content_type_winners; pathlib.Path(\\
            'tests/snapshots/request_content_types.json').write_text(json.dumps({k: w for k, s \\
            in sorted(SERVICE_SPECS.items()) if (w := request_content_type_winners(\\
            s.package_dir))}, indent=2, sort_keys=True) + '\\n')"
    """
    expected = json.loads(_SNAPSHOT.read_text())
    actual = {
        key: winners
        for key, spec in sorted(SERVICE_SPECS.items())
        if (winners := request_content_type_winners(spec.package_dir))
    }
    assert actual == expected
    # The three operations P-51..P-53 collapse must not compete again.
    for collapsed in (
        "api/queues/create_queue.py",
        "api/reports/create_disposition_history_users_report_query.py",
        "api/reports/create_user_disposition_hierarchy_query.py",
    ):
        assert collapsed not in actual.get("alerts", {}), collapsed

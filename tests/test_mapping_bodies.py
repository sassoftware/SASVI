# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Raw mapping bodies reach the wire.

The generated request builders serialize a body only when it is an instance of
the documented model. A plain mapping, which the admin and alert docstrings
offer as the raw escape hatch, therefore left as an empty POST or PUT, or
raised a bare ``AttributeError``. The admin tests used fakes that accept any
mapping, so they never ran the builder. These go through ``SVIClient`` and a
mock transport, so the bytes on the wire are what is checked.
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import json
from collections.abc import Callable
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._generated.alerts.models.action_request import ActionRequest
from sasvi._generated.alerts.models.disposition_request import DispositionRequest
from sasvi.alerts import AlertsService
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError, AlertOperationError, MalformedResponseError

from .test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

_BODY = {"probeKey": "value", "label": "From a mapping"}

#: Every admin service whose create/update takes body=.
_SERVICES = (
    "queues",
    "domains",
    "search_types",
    "data_stores",
    "scenario_tags",
    "strategies",
    "alert_dispositions",
    "logic_expressions",
    "triage_definitions",
    "routing_rules",
    "enrichment_fields",
)


def _client(sent: list[httpx2.Request]) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json={"id": "x1"}, headers={"ETag": '"1"'})
        sent.append(request)
        return httpx2.Response(200, json={"id": "x1"})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("token"))


def _keywords(method: Callable[..., Any], body: Any) -> dict[str, Any]:
    keywords: dict[str, Any] = {"body": body}
    for name, parameter in inspect.signature(method).parameters.items():
        required = parameter.default is inspect.Parameter.empty
        if required and name != "body":
            keywords[name] = "x1"
        if name == "force":
            keywords[name] = True
    return keywords


def _call(service: str, method: str, body: Any, sent: list[httpx2.Request]) -> None:
    with _client(sent) as client:
        target = getattr(getattr(client.admin, service), method)
        # The stub echo is not a full record; only the request matters here.
        with contextlib.suppress(MalformedResponseError):
            target(**_keywords(target, body))


@pytest.mark.parametrize("method", ["create", "update"])
@pytest.mark.parametrize("service", _SERVICES)
def test_a_mapping_body_is_sent(service: str, method: str) -> None:
    sent: list[httpx2.Request] = []
    _call(service, method, _BODY, sent)
    assert sent, f"{service}.{method} sent nothing"
    assert json.loads(sent[-1].content) == _BODY


@pytest.mark.parametrize("service", ["queues", "domains", "strategies"])
def test_an_async_create_with_a_mapping_body_is_sent(service: str) -> None:
    sent: list[httpx2.Request] = []

    async def run() -> None:
        async with _client(sent) as client:
            create = getattr(client.admin, service).create_async
            with contextlib.suppress(MalformedResponseError):
                await create(body=_BODY)

    asyncio.run(run())
    assert json.loads(sent[-1].content) == _BODY


@pytest.mark.parametrize(
    ("service", "method", "body", "extra"),
    [
        ("conditions", "evaluate", {"requests": []}, {}),
        ("data_stores", "test_connection", _BODY, {}),
        ("data_stores", "repair", _BODY, {"data_store_name": "x1"}),
    ],
)
def test_body_only_operations_send_a_mapping(
    service: str, method: str, body: dict[str, Any], extra: dict[str, Any]
) -> None:
    sent: list[httpx2.Request] = []
    with _client(sent) as client, contextlib.suppress(MalformedResponseError):
        getattr(getattr(client.admin, service), method)(body=body, **extra)
    assert json.loads(sent[-1].content) == body


def test_a_mapping_the_model_rejects_is_refused_before_sending() -> None:
    sent: list[httpx2.Request] = []
    with _client(sent) as client, pytest.raises(AdminOperationError, match="Nothing was sent"):
        client.admin.conditions.evaluate(body={"notRequests": 1})
    assert sent == []


def test_a_mapping_with_items_selects_the_collection_model() -> None:
    sent: list[httpx2.Request] = []
    batch = {"items": [{"domainName": "a"}, {"domainName": "b"}]}
    _call("domains", "create", batch, sent)
    assert json.loads(sent[-1].content) == batch


def test_a_body_that_is_neither_model_nor_mapping_is_refused_before_sending() -> None:
    sent: list[httpx2.Request] = []
    with pytest.raises(AdminOperationError, match="Nothing was sent"):
        _call("queues", "create", "not a payload", sent)
    assert sent == []


def _alert() -> tuple[Any, FakeAlertsAPI]:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=cast(Any, alerts_api), datahub_api=cast(Any, FakeAlertDocumentsAPI())
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    return alert, alerts_api


def test_alert_action_mapping_becomes_an_action_request() -> None:
    alert, alerts_api = _alert()
    alert.perform_action(action_type="CHECKOUT", body={"alertId": "alert-1"})
    call = next(kwargs for name, kwargs in alerts_api.calls if name == "create_perform_action")
    assert isinstance(call["body"], ActionRequest)
    assert call["body"].alert_id == "alert-1"


def test_alert_action_refuses_a_body_it_cannot_send() -> None:
    alert, alerts_api = _alert()
    with pytest.raises(AlertOperationError, match="Nothing was sent"):
        alert.perform_action(action_type="CHECKOUT", body="garbage")
    assert all(name != "create_perform_action" for name, _ in alerts_api.calls)


def test_alert_disposition_mapping_gets_the_overrides_and_checks() -> None:
    alert, alerts_api = _alert()
    alert.disposition(
        disposition_id="disp-1",
        body={"dispositionId": "disp-1"},
        note="Reviewed",
        modified_override=True,
    )
    call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    body = call["body"]
    assert isinstance(body, DispositionRequest)
    assert body.disposition_note == "Reviewed"
    assert body.modified_override is True

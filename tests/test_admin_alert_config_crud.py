# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for suppressed scenarios, logic expressions, and entity-type summaries/deletes."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi._generated.alerts.models.error_2 import Error2 as AlertsError2
from sasvi._generated.alerts.models.logic_expression_rep import LogicExpressionRep
from sasvi._generated.alerts.models.suppressed_scenario_rep import SuppressedScenarioRep
from sasvi._generated.datahub.models.entity_type_summary import EntityTypeSummary
from sasvi._generated.datahub.models.field_deletion_error import FieldDeletionError
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.admin import (
    ConfigDomain,
    EntityTypesService,
    EntityTypeSummaryRecord,
    LogicExpressionInput,
    LogicExpressionRecord,
    LogicExpressionsService,
    SuppressedScenarioInput,
    SuppressedScenarioRecord,
    SuppressedScenariosService,
)
from sasvi.admin._base import _iso, _require_payload, _resolve_body
from sasvi.errors import (
    AdminNotFoundError,
    AdminOperationError,
    IncompleteListingError,
    MalformedResponseError,
    ValidationError,
)

RESTORE_AT = datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)

SUPPRESSED = [
    {
        "suppressedScenarioId": "sup-1",
        "domainId": "dom-1",
        "scenarioId": "sc-1",
        "scenarioFiredEntityId": "p-1",
        "scenarioFiredEntityType": "person",
        "timeToRestore": "2026-12-31T23:59:00Z",
        "version": 1,
    },
    {
        "suppressedScenarioId": "sup-2",
        "domainId": "dom-1",
        "scenarioId": "sc-2",
        "scenarioFiredEntityId": "p-2",
        "scenarioFiredEntityType": "person",
        "alertId": "alert-1",
        "alertVersion": 3,
        "suppressionComment": "known false positive",
        "recordCorrelator": "corr-2",
        "createdBy": "admin",
    },
]
EXPRESSIONS = [
    {
        "logicExpressionId": "le-1",
        "routingRuleId": "rr-1",
        "propertyName": "score",
        "conditionCode": "EQ",
        "valueText": "10",
        "modifiedTimeStamp": "2026-01-01T00:00:00.000Z",
    },
    {
        "logicExpressionId": "le-2",
        "routingRuleId": "rr-1",
        "propertyName": "queueId",
        "conditionCode": "EQ",
        "valueText": "q-1",
    },
]


class _FakeGeneratedClient:
    """Stands in for the generated Alerts client: only the httpx2 accessors are used."""

    def __init__(self, handler: Any) -> None:
        self._transport = httpx2.MockTransport(handler)

    def get_httpx_client(self) -> httpx2.Client:
        return httpx2.Client(base_url="https://example.test/svi-alert", transport=self._transport)

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(
            base_url="https://example.test/svi-alert", transport=self._transport
        )


class FakeAlertConfigAPI:
    """Records calls for the suppressed-scenario and logic-expression ops."""

    def __init__(self, *, repeat_pages: bool = False, create_status: int = 200) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.repeat_pages = repeat_pages
        # POST /suppressedScenarios goes through the generated client's httpx2
        # client (collection media type, live-verified 2026-09-13).
        self.requests: list[httpx2.Request] = []
        self.create_status = create_status
        self._client = _FakeGeneratedClient(self._handle_create)

    def _handle_create(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        assert request.method == "POST"
        assert request.url.path == "/svi-alert/suppressedScenarios"
        if self.create_status == 415:
            return httpx2.Response(415, json={"message": "unsupported media type"})
        if self.create_status == 555:
            return httpx2.Response(200, text="<html>not json</html>")
        payload = json.loads(request.content)
        item = dict(payload["items"][0])
        item["suppressedScenarioId"] = "sup-new"
        return httpx2.Response(self.create_status, json={"version": 2, "count": 1, "items": [item]})

    def _page(self, name: str, kwargs: dict[str, Any], rows: list[dict[str, Any]]) -> Any:
        self.calls.append((name, kwargs))
        start = 0 if self.repeat_pages else kwargs.get("start", 0)
        limit = kwargs.get("limit", 10)
        payload = SuppressedScenarioRep()
        payload.additional_properties["items"] = rows[start : start + limit]
        return payload

    # suppressed scenarios -------------------------------------------------

    def get_all_suppressed_scenarios(self, **kwargs: Any) -> Any:
        return self._page("get_all_suppressed_scenarios", kwargs, SUPPRESSED)

    async def get_all_suppressed_scenarios_async(self, **kwargs: Any) -> Any:
        return self._page("get_all_suppressed_scenarios_async", kwargs, SUPPRESSED)

    def _one_suppressed(self, name: str, kwargs: dict[str, Any]) -> Any:
        self.calls.append((name, kwargs))
        if kwargs["suppressed_scenario_id"] == "missing":
            return AlertsError2(http_status_code=404, message="missing")
        return SuppressedScenarioRep.from_dict(SUPPRESSED[0])

    def get_suppressed_scenarios(self, **kwargs: Any) -> Any:
        return self._one_suppressed("get_suppressed_scenarios", kwargs)

    async def get_suppressed_scenarios_async(self, **kwargs: Any) -> Any:
        return self._one_suppressed("get_suppressed_scenarios_async", kwargs)

    def _delete(self, name: str, kwargs: dict[str, Any], key: str) -> Any:
        self.calls.append((name, kwargs))
        if kwargs[key] == "missing":
            return AlertsError2(http_status_code=404, message="missing")
        return None

    def delete_suppressed_scenarios(self, **kwargs: Any) -> Any:
        return self._delete("delete_suppressed_scenarios", kwargs, "suppressed_scenario_id")

    async def delete_suppressed_scenarios_async(self, **kwargs: Any) -> Any:
        return self._delete("delete_suppressed_scenarios_async", kwargs, "suppressed_scenario_id")

    # logic expressions ------------------------------------------------------

    def get_collection(self, **kwargs: Any) -> Any:
        return self._page("get_collection", kwargs, EXPRESSIONS)

    async def get_collection_async(self, **kwargs: Any) -> Any:
        return self._page("get_collection_async", kwargs, EXPRESSIONS)

    def _one_expression(self, name: str, kwargs: dict[str, Any]) -> Any:
        self.calls.append((name, kwargs))
        if kwargs["logic_expression_id"] == "missing":
            return AlertsError2(http_status_code=404, message="missing")
        return LogicExpressionRep.from_dict(EXPRESSIONS[0])

    # `get` reads through the detailed operation to keep the ETag.
    def get_logic_expression_detailed(self, **kwargs: Any) -> Any:
        parsed = self._one_expression("get_logic_expression", kwargs)
        return SimpleNamespace(parsed=parsed, headers={"ETag": '"e1"'}, status_code=200)

    async def get_logic_expression_detailed_async(self, **kwargs: Any) -> Any:
        parsed = self._one_expression("get_logic_expression_async", kwargs)
        return SimpleNamespace(parsed=parsed, headers={"ETag": '"e1"'}, status_code=200)

    def _write_expression(self, name: str, kwargs: dict[str, Any]) -> Any:
        self.calls.append((name, kwargs))
        if kwargs.get("logic_expression_id") == "missing":
            return AlertsError2(http_status_code=404, message="missing")
        body = kwargs["body"]
        payload = body.to_dict() if hasattr(body, "to_dict") else dict(body)
        return LogicExpressionRep.from_dict({"logicExpressionId": "le-new", **payload})

    def create_logic_expression(self, **kwargs: Any) -> Any:
        return self._write_expression("create_logic_expression", kwargs)

    async def create_logic_expression_async(self, **kwargs: Any) -> Any:
        return self._write_expression("create_logic_expression_async", kwargs)

    def update(self, **kwargs: Any) -> Any:
        return self._write_expression("update", kwargs)

    async def update_async(self, **kwargs: Any) -> Any:
        return self._write_expression("update_async", kwargs)

    def delete_logic_expression(self, **kwargs: Any) -> Any:
        return self._delete("delete_logic_expression", kwargs, "logic_expression_id")

    async def delete_logic_expression_async(self, **kwargs: Any) -> Any:
        return self._delete("delete_logic_expression_async", kwargs, "logic_expression_id")


# --- shared helpers -------------------------------------------------------------


def test_resolve_body_requires_exactly_one_input() -> None:
    spec = LogicExpressionInput(routing_rule_id="rr", property_name="p", condition_code="EQ")
    assert isinstance(_resolve_body(spec=spec, body=None, noun="x"), LogicExpressionRep)
    assert _resolve_body(spec=None, body={"a": 1}, noun="x") == {"a": 1}
    with pytest.raises(AdminOperationError, match="not both") as both:
        _resolve_body(spec=spec, body={}, noun="widget")
    assert both.value.remediation is not None
    with pytest.raises(AdminOperationError, match="widget payload is required"):
        _resolve_body(spec=None, body=None, noun="widget")
    with pytest.raises(AdminOperationError, match="to_payload"):
        _resolve_body(spec={"queueName": "x"}, body=None, noun="widget")
    with pytest.raises(AdminOperationError, match="returned no payload"):
        _require_payload(None, action="Creating the widget")
    assert _require_payload("ok", action="x") == "ok"


def test_iso_formats_aware_datetimes_and_rejects_naive_ones() -> None:
    assert _iso(RESTORE_AT) == "2026-12-31T23:59:00Z"
    assert _iso(datetime(2023, 8, 8, 10, 33, 54, 614999, tzinfo=timezone.utc)) == (
        "2023-08-08T10:33:54.614Z"
    )
    assert _iso("2026-01-01T00:00:00Z") == "2026-01-01T00:00:00Z"
    with pytest.raises(AdminOperationError, match="UTC offset"):
        _iso(datetime(2026, 1, 1))


# --- suppressed scenarios --------------------------------------------------------


def _suppressed(**kwargs: Any) -> tuple[SuppressedScenariosService, FakeAlertConfigAPI]:
    api = FakeAlertConfigAPI(**kwargs)
    return SuppressedScenariosService(api=api), api


def test_suppressed_scenarios_list_passes_paging_and_binds_records() -> None:
    service, api = _suppressed()

    records = service.list(start=0, limit=5, sort_by="creationTimeStamp:ascending", filter_="x")

    assert api.calls == [
        (
            "get_all_suppressed_scenarios",
            {"start": 0, "limit": 5, "sort_by": "creationTimeStamp:ascending", "filter_": "x"},
        )
    ]
    assert [record.id for record in records] == ["sup-1", "sup-2"]
    first, second = records
    assert isinstance(first, SuppressedScenarioRecord)
    assert first.to_dict() == {
        "suppressed_scenario_id": "sup-1",
        "version": 1,
        "domain_id": "dom-1",
        "scenario_id": "sc-1",
        "scenario_fired_entity_id": "p-1",
        "scenario_fired_entity_type": "person",
        "alert_id": None,
        "alert_version": None,
        "suppression_comment": None,
        "record_correlator": None,
        "time_to_restore": "2026-12-31T23:59:00Z",
        "creation_time_stamp": None,
        "modified_time_stamp": None,
        "created_by": None,
        "modified_by": None,
    }
    assert second.alert_version == 3
    assert second.suppression_comment == "known false positive"
    assert second.record_correlator == "corr-2"
    assert second.created_by == "admin"
    assert "sup-1" in repr(first) and "time_to_restore" in repr(first)

    assert service.list() and api.calls[-1][1] == {}


def test_suppressed_scenarios_list_all_pages_and_guards_progress(
    caplog: pytest.LogCaptureFixture,
) -> None:
    service, api = _suppressed()
    records = service.list_all(batch_size=1)
    assert [record.id for record in records] == ["sup-1", "sup-2"]
    assert [call[1]["start"] for call in api.calls] == [0, 1, 2]

    assert [r.id for r in service.list_all(batch_size=1, max_items=1)] == ["sup-1"]

    with pytest.raises(AdminOperationError, match="batch_size"):
        service.list_all(batch_size=0)

    # A server that ignores ``start`` terminates instead of
    # accumulating forever, and says so rather than returning a short list that
    # looks complete.
    stuck, _api = _suppressed(repeat_pages=True)
    with pytest.raises(IncompleteListingError) as raised:
        stuck.list_all(batch_size=1)
    assert raised.value.reason == "repeated_page"
    assert "suppressed scenarios" in raised.value.label


def test_suppressed_scenarios_get_create_delete() -> None:
    service, api = _suppressed()

    found = service.get(suppressed_scenario_id="sup-1")
    assert found is not None and found.scenario_id == "sc-1"
    assert service.get(suppressed_scenario_id="missing") is None

    spec = SuppressedScenarioInput(
        domain_id="dom-1",
        scenario_id="sc-9",
        scenario_fired_entity_id="p-9",
        scenario_fired_entity_type="person",
        time_to_restore=RESTORE_AT,
        suppression_comment="pause",
    )
    created = service.create(spec=spec)
    assert created.id == "sup-new"
    assert created.time_to_restore == "2026-12-31T23:59:00Z"
    request = api.requests[-1]
    assert request.headers["Content-Type"] == "application/vnd.sas.collection+json;version=2"
    sent = json.loads(request.content)
    assert sent["version"] == 2
    assert sent["items"][0] == {
        "version": 1,
        "domainId": "dom-1",
        "scenarioFiredEntityId": "p-9",
        "scenarioFiredEntityType": "person",
        "scenarioId": "sc-9",
        "suppressionComment": "pause",
        "timeToRestore": "2026-12-31T23:59:00Z",
    }

    raw = service.create(body={"domainId": "dom-1", "scenarioId": "sc-8"})
    assert raw.scenario_id == "sc-8"
    assert json.loads(api.requests[-1].content)["items"] == [
        {"domainId": "dom-1", "scenarioId": "sc-8"}
    ]
    assert not any(name.startswith("create_") for name, _ in api.calls)
    with pytest.raises(AdminOperationError, match="not both"):
        service.create(spec=spec, body={})
    with pytest.raises(AdminOperationError, match="payload is required"):
        service.create()

    assert service.delete(suppressed_scenario_id="sup-1") is None
    assert api.calls[-1] == ("delete_suppressed_scenarios", {"suppressed_scenario_id": "sup-1"})
    with pytest.raises(AdminNotFoundError):
        service.delete(suppressed_scenario_id="missing")


def test_suppressed_scenarios_async_twins() -> None:
    service, api = _suppressed()
    spec = SuppressedScenarioInput(
        domain_id="dom-1",
        scenario_id="sc-9",
        scenario_fired_entity_id="p-9",
        scenario_fired_entity_type="person",
        time_to_restore="2027-01-01T00:00:00Z",
    )

    async def run() -> None:
        assert [r.id for r in await service.list_async(limit=1)] == ["sup-1"]
        assert [r.id for r in await service.list_all_async(batch_size=1)] == ["sup-1", "sup-2"]
        with pytest.raises(AdminOperationError, match="batch_size"):
            await service.list_all_async(batch_size=0)
        found = await service.get_async(suppressed_scenario_id="sup-1")
        assert found is not None
        assert await service.get_async(suppressed_scenario_id="missing") is None
        created = await service.create_async(spec=spec)
        assert created.time_to_restore == "2027-01-01T00:00:00Z"
        assert await service.delete_async(suppressed_scenario_id="sup-1") is None
        with pytest.raises(AdminNotFoundError):
            await service.delete_async(suppressed_scenario_id="missing")

    asyncio.run(run())
    assert {name for name, _ in api.calls} == {
        "get_all_suppressed_scenarios_async",
        "get_suppressed_scenarios_async",
        "delete_suppressed_scenarios_async",
    }
    assert [request.url.path for request in api.requests] == ["/svi-alert/suppressedScenarios"]


def test_suppressed_scenarios_create_maps_server_errors() -> None:
    spec = SuppressedScenarioInput(
        domain_id="dom-1",
        scenario_id="sc-9",
        scenario_fired_entity_id="p",
        scenario_fired_entity_type="t",
    )
    # This raised a bare AdminOperationError whose only structured field
    # was the status, so a 409 was indistinguishable from a 400. Assert the
    # structured contract rather than the message prose.
    service = SuppressedScenariosService(api=cast(Any, FakeAlertConfigAPI(create_status=415)))
    with pytest.raises(AdminOperationError) as raised:
        service.create(spec=spec)
    assert raised.value.status_code == 415

    # The "555" fake answers HTTP 200 to the create with an unreadable body.
    # The server accepted the write, so this is uncertain rather
    # than failed -- it used to be an AdminOperationError, which reads as "the
    # create did not happen".
    service = SuppressedScenariosService(api=cast(Any, FakeAlertConfigAPI(create_status=555)))
    with pytest.raises(MalformedResponseError) as malformed:
        service.create(spec=spec)
    assert malformed.value.status_code == 200
    assert "may have been applied" in str(malformed.value)
    # A 201 with a bare item (no collection) is accepted too.
    service = SuppressedScenariosService(api=cast(Any, FakeAlertConfigAPI(create_status=201)))
    assert service.create(spec=spec).id == "sup-new"


def test_suppressed_scenario_input_serializers() -> None:
    spec = SuppressedScenarioInput(
        domain_id="dom-1",
        scenario_id="sc-1",
        scenario_fired_entity_id="p-1",
        scenario_fired_entity_type="person",
        alert_version=2,
        time_to_restore=RESTORE_AT,
    )
    assert spec.to_dict()["time_to_restore"] == "2026-12-31T23:59:00Z"
    assert spec.to_dict()["alert_id"] is None
    assert spec.raw_dict() == {
        "version": 1,
        "domainId": "dom-1",
        "scenarioFiredEntityId": "p-1",
        "scenarioFiredEntityType": "person",
        "scenarioId": "sc-1",
        "alertVersion": 2,
        "timeToRestore": "2026-12-31T23:59:00Z",
    }
    with pytest.raises(AdminOperationError, match="UTC offset"):
        SuppressedScenarioInput(
            domain_id="d",
            scenario_id="s",
            scenario_fired_entity_id="e",
            scenario_fired_entity_type="t",
            time_to_restore=datetime(2026, 1, 1),
        ).to_payload()
    round_trip = SuppressedScenarioInput.from_record(SuppressedScenarioRecord(SUPPRESSED[1]))
    assert round_trip.alert_version == 3
    assert round_trip.record_correlator == "corr-2"
    with pytest.raises(AdminOperationError, match="not a mapping"):
        SuppressedScenarioInput.from_record("nope")
    with pytest.raises(AdminOperationError, match="Cannot build SuppressedScenarioInput") as exc:
        SuppressedScenarioInput.from_record({"domainId": "d"})
    assert exc.value.remediation is not None and "lacks a field" in exc.value.remediation


# --- logic expressions -----------------------------------------------------------


def _expressions() -> tuple[LogicExpressionsService, FakeAlertConfigAPI]:
    api = FakeAlertConfigAPI()
    return LogicExpressionsService(api=api), api


def test_logic_expressions_list_get_and_list_all() -> None:
    service, api = _expressions()

    records = service.list(limit=5, filter_="eq(routingRuleId,'rr-1')", accept_item="a/b")
    assert api.calls[-1] == (
        "get_collection",
        {"limit": 5, "filter_": "eq(routingRuleId,'rr-1')", "accept_item": "a/b"},
    )
    assert [record.id for record in records] == ["le-1", "le-2"]
    assert isinstance(records[0], LogicExpressionRecord)
    assert records[0].to_dict() == {
        "logic_expression_id": "le-1",
        "routing_rule_id": "rr-1",
        "property_name": "score",
        "condition_code": "EQ",
        "value_text": "10",
    }
    assert "property='score'" in repr(records[0])

    assert [r.id for r in service.list_all(batch_size=1)] == ["le-1", "le-2"]
    with pytest.raises(AdminOperationError, match="batch_size"):
        service.list_all(batch_size=0)

    found = service.get(logic_expression_id="le-1")
    assert found is not None and found.value_text == "10"
    assert service.get(logic_expression_id="missing") is None


def test_logic_expressions_create_update_delete() -> None:
    service, api = _expressions()
    spec = LogicExpressionInput(
        routing_rule_id="rr-1", property_name="score", condition_code="EQ", value_text="5"
    )

    created = service.create(spec=spec, accept_item="a/b")
    assert created.id == "le-new"
    assert created.value_text == "5"
    assert api.calls[-1][0] == "create_logic_expression"
    assert api.calls[-1][1]["accept_item"] == "a/b"
    assert api.calls[-1][1]["body"].to_dict() == {
        "routingRuleId": "rr-1",
        "propertyName": "score",
        "conditionCode": "EQ",
        "valueText": "5",
    }

    updated = service.update(logic_expression_id="le-1", spec=spec)
    # Read-modify-write: PUT requires the audit fields (live: "modifiedTimeStamp is
    # required"), so the current record is fetched and the typed fields laid over it.
    assert [name for name, _ in api.calls[-2:]] == ["get_logic_expression", "update"]
    sent = api.calls[-1]
    assert sent[1]["logic_expression_id"] == "le-1"
    assert sent[1]["body"].logic_expression_id == "le-1"  # path id filled into the spec
    assert sent[1]["body"].value_text == "5"
    assert sent[1]["body"].to_dict()["modifiedTimeStamp"] == "2026-01-01T00:00:00.000Z"
    assert updated.property_name == "score"

    explicit = LogicExpressionInput(
        routing_rule_id="rr-1", property_name="p", condition_code="EQ", logic_expression_id="le-1"
    )
    service.update(logic_expression_id="le-1", spec=explicit)
    with pytest.raises(AdminOperationError, match="does not match the path id"):
        service.update(logic_expression_id="le-2", spec=explicit)

    service.update(logic_expression_id="le-1", body={"propertyName": "raw"})
    assert api.calls[-1][1]["body"] == {"propertyName": "raw"}
    with pytest.raises(AdminNotFoundError):
        service.update(logic_expression_id="missing", spec=spec)
    with pytest.raises(AdminOperationError, match="not both"):
        service.update(logic_expression_id="le-1", spec=spec, body={})
    with pytest.raises(AdminOperationError, match="payload is required"):
        service.create()

    assert service.delete(logic_expression_id="le-1") is None
    with pytest.raises(AdminNotFoundError):
        service.delete(logic_expression_id="missing")


def test_logic_expressions_async_twins() -> None:
    service, api = _expressions()
    spec = LogicExpressionInput(routing_rule_id="rr-1", property_name="p", condition_code="EQ")

    async def run() -> None:
        assert len(await service.list_async(limit=1)) == 1
        assert len(await service.list_all_async(batch_size=1)) == 2
        with pytest.raises(AdminOperationError, match="batch_size"):
            await service.list_all_async(batch_size=0)
        assert await service.get_async(logic_expression_id="le-1") is not None
        assert await service.get_async(logic_expression_id="missing") is None
        assert (await service.create_async(spec=spec)).id == "le-new"
        updated = await service.update_async(logic_expression_id="le-1", spec=spec)
        assert updated.id == "le-1"
        assert await service.delete_async(logic_expression_id="le-1") is None
        with pytest.raises(AdminNotFoundError):
            await service.delete_async(logic_expression_id="missing")

    asyncio.run(run())
    ops = [name for name, _ in api.calls]
    # update_async reads the current expression first (audit fields must be echoed).
    assert ops[-4:-2] == ["get_logic_expression_async", "update_async"]
    sent = api.calls[-3][1]["body"]
    assert sent.logic_expression_id == "le-1"
    assert sent.property_name == "p"


def test_config_domain_wires_alert_routing_services() -> None:
    api = FakeAlertConfigAPI()
    domain = ConfigDomain(datahub_api=None, sand_api=None, alerts_api=api, workflows_api=None)
    assert {"suppressed_scenarios", "logic_expressions"} <= set(domain.managers())
    assert isinstance(domain.suppressed_scenarios, SuppressedScenariosService)
    assert isinstance(domain.logic_expressions, LogicExpressionsService)
    assert domain.logic_expressions.list()[0].id == "le-1"


# --- entity-type summaries and delete ---------------------------------------------


SUMMARIES = [
    {
        "id": 101,
        "name": "person",
        "label": "Person",
        "dataStoreName": "main",
        "tableName": "PERSON",
        "systemReserved": False,
        "type": "MANAGED",
        "markerColor": "#ff0000",
        "indexedForSearch": True,
        "fields": [{"name": "first_name"}, {"name": "last_name"}],
    },
    {
        "id": 102,
        "name": "person_note",
        "label": "Note",
        "parentName": "person",
        "type": "SOURCE",
        "indexedForSearch": False,
    },
]


# The DH3353 body Data Hub v12 documents for a refused delete.
BLOCKED_DELETE: dict[str, Any] = {
    "version": 1,
    "httpStatusCode": 400,
    "errorCode": "DH3353",
    "message": "The field cannot be deleted because it is being used in:",
    "details": ['Condition "validate_email" on "address" references this field.'],
    "references": [
        {
            "type": "ENTITY_CONDITION",
            "owner": {"type": "CHILD_ENTITY", "name": "address", "storage": "EXTERNAL"},
            "parameters": {"ownerName": "address", "conditionName": "validate_email"},
            "message": 'Condition "validate_email" on "address" references this field.',
        }
    ],
}


class FakeEntityTypesDatahubAPI:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def _listing(self, name: str, kwargs: dict[str, Any]) -> list[EntityTypeSummary]:
        self.calls.append((name, kwargs))
        return [EntityTypeSummary.from_dict(item) for item in SUMMARIES]

    def get_all_stored_objects_for_listing(self, **kwargs: Any) -> list[EntityTypeSummary]:
        return self._listing("get_all_stored_objects_for_listing", kwargs)

    async def get_all_stored_objects_for_listing_async(
        self, **kwargs: Any
    ) -> list[EntityTypeSummary]:
        return self._listing("get_all_stored_objects_for_listing_async", kwargs)

    def _delete(self, name: str, kwargs: dict[str, Any]) -> Any:
        self.calls.append((name, kwargs))
        if "missing" in str(kwargs.get("name")) or kwargs.get("entity_type_id") == "404":
            return SasError(http_status_code=404, message="missing")
        if kwargs.get("name") == "blocked":
            return FieldDeletionError.from_dict(BLOCKED_DELETE)
        return None

    def delete_stored_object(self, **kwargs: Any) -> Any:
        return self._delete("delete_stored_object", kwargs)

    async def delete_stored_object_async(self, **kwargs: Any) -> Any:
        return self._delete("delete_stored_object_async", kwargs)

    def delete_stored_object_by_name(self, **kwargs: Any) -> Any:
        return self._delete("delete_stored_object_by_name", kwargs)

    async def delete_stored_object_by_name_async(self, **kwargs: Any) -> Any:
        return self._delete("delete_stored_object_by_name_async", kwargs)


def test_entity_types_list_summaries_binds_records() -> None:
    api = FakeEntityTypesDatahubAPI()
    service = EntityTypesService(datahub_api=api)  # type: ignore[arg-type]

    summaries = service.list_summaries(exclude_unauthorized=True)

    assert api.calls == [("get_all_stored_objects_for_listing", {"exclude_unauthorized": True})]
    person, note = summaries
    assert isinstance(person, EntityTypeSummaryRecord)
    assert person.to_dict() == {
        "id": 101,
        "name": "person",
        "label": "Person",
        "data_store_name": "main",
        "table_name": "PERSON",
        "parent_name": None,
        "system_reserved": False,
        "indexed_for_search": True,
        "mode": "MANAGED",
        "marker_color": "#ff0000",
        "field_names": ["first_name", "last_name"],
        "is_child": False,
    }
    assert note.is_child is True
    assert note.parent_name == "person"
    assert note.mode == "SOURCE"
    assert note.field_names == []
    assert "parent='person'" in repr(note)
    assert EntityTypeSummaryRecord({"id": 1, "type": "ODD"}).mode is None
    assert "fields" not in person._curated_raw_dict()  # type: ignore[operator]

    async_summaries = asyncio.run(service.list_summaries_async())
    assert [item.name for item in async_summaries] == ["person", "person_note"]
    assert api.calls[-1][0] == "get_all_stored_objects_for_listing_async"


def test_entity_types_delete_by_id_or_name() -> None:
    api = FakeEntityTypesDatahubAPI()
    service = EntityTypesService(datahub_api=api)  # type: ignore[arg-type]

    assert service.delete(entity_type_id="101") is None
    assert api.calls[-1] == ("delete_stored_object", {"entity_type_id": "101"})
    assert service.delete(name="person") is None
    assert api.calls[-1] == ("delete_stored_object_by_name", {"name": "person"})

    with pytest.raises(ValidationError, match="exactly one"):
        service.delete()
    with pytest.raises(ValidationError, match="exactly one"):
        service.delete(entity_type_id="101", name="person")
    with pytest.raises(AdminNotFoundError):
        service.delete(name="missing")
    with pytest.raises(AdminNotFoundError):
        service.delete(entity_type_id="404")

    async def run() -> None:
        assert await service.delete_async(name="person") is None
        assert await service.delete_async(entity_type_id="101") is None
        with pytest.raises(ValidationError):
            await service.delete_async()
        with pytest.raises(AdminNotFoundError):
            await service.delete_async(name="missing")

    asyncio.run(run())
    assert api.calls[-3][0] == "delete_stored_object_by_name_async"
    assert api.calls[-2][0] == "delete_stored_object_async"


def test_entity_types_delete_raises_on_a_field_deletion_error() -> None:
    """F-582: a DH3353 refusal from Data Hub v12 raises instead of passing as success."""
    api = FakeEntityTypesDatahubAPI()
    service = EntityTypesService(datahub_api=api)  # type: ignore[arg-type]

    with pytest.raises(AdminOperationError) as excinfo:
        service.delete(name="blocked")
    assert not isinstance(excinfo.value, AdminNotFoundError)
    assert excinfo.value.status_code == 400
    assert excinfo.value.error_code == "DH3353"
    assert excinfo.value.details == (
        'Condition "validate_email" on "address" references this field.',
    )
    assert isinstance(excinfo.value.raw, FieldDeletionError)

    async def run() -> None:
        with pytest.raises(AdminOperationError, match="cannot be deleted") as async_info:
            await service.delete_async(name="blocked")
        assert async_info.value.error_code == "DH3353"

    asyncio.run(run())
    assert api.calls[-1] == ("delete_stored_object_by_name_async", {"name": "blocked"})

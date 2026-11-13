# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the typed ``<Noun>Input`` dataclasses of the admin services."""

from __future__ import annotations

import asyncio
import dataclasses
from collections.abc import Mapping
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi._generated.alerts.models.alert_disposition_rep import AlertDispositionRep
from sasvi._generated.alerts.models.error_2 import Error2 as AlertsError2
from sasvi.admin import (
    AlertDispositionInput,
    ConfigDomain,
    DomainInput,
    EnrichmentFieldInput,
    LogicExpressionInput,
    QueueInput,
    RoutingRuleInput,
    StrategyInput,
    TriageDefinitionInput,
)
from sasvi.errors import AdminConflictError, AdminNotFoundError, AdminOperationError


class RecorderAPI:
    """Generated-API stand-in that records every call and echoes the body."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        if name.endswith("_async"):

            async def async_operation(**kwargs: Any) -> Any:
                return self._respond(name, kwargs)

            return async_operation

        def operation(**kwargs: Any) -> Any:
            return self._respond(name, kwargs)

        return operation

    def _respond(self, name: str, kwargs: dict[str, Any]) -> Any:
        self.calls.append((name, kwargs))
        if name.startswith("get_alert_disposition_detailed"):
            # A typed disposition update reads the record for its stamp.
            return SimpleNamespace(
                parsed=AlertDispositionRep.from_dict({
                    "alertDispositionId": kwargs["disposition_id"],
                    **DISPOSITION_AUDIT,
                }),
                headers={"ETag": '"e1"'},
                status_code=200,
            )
        return kwargs.get("body")


DISPOSITION_AUDIT = {
    "creationTimeStamp": "2026-10-01T00:00:00.000Z",
    "modifiedTimeStamp": "2026-10-20T08:00:00.000Z",
    "createdBy": "admin",
    "modifiedBy": "editor",
}


@dataclasses.dataclass(frozen=True)
class Case:
    manager: str
    input_class: type[Any]
    name_field: str
    name_key: str
    id_field: str
    id_kwarg: str
    create_op: str
    update_op: str
    # Fields a create sends whatever the caller gives. Setting them keeps
    # the create body equal to the spec (and queues from looking up a strategy).
    create_fields: Mapping[str, Any] = dataclasses.field(default_factory=dict)


CASES = [
    Case(
        "queues",
        QueueInput,
        "queue_name",
        "queueName",
        "queue_id",
        "queue_id",
        "create_queue",
        "update_queue",
        {
            "strategy_id": "s-1",
            "user_created_queue": True,
            "queue_status": "ACTIVE",
            "queue_sticky": False,
        },
    ),
    Case(
        "domains",
        DomainInput,
        "domain_name",
        "domainName",
        "domain_id",
        "domain_id",
        "create_domains",
        "update_domain",
    ),
    Case(
        "strategies",
        StrategyInput,
        "strategy_name",
        "strategyName",
        "strategy_id",
        "strategy_id",
        "create_strategy",
        "update_strategy",
    ),
    Case(
        "alert_dispositions",
        AlertDispositionInput,
        "alert_disposition_name",
        "alertDispositionName",
        "alert_disposition_id",
        "disposition_id",
        "create_disposition",
        "update_alert_dispositions",
        # A typed create without a resolution code is refused unsent.
        {"alert_disposition_resolution_code": "NON_PRODUCTIVE"},
    ),
    Case(
        "triage_definitions",
        TriageDefinitionInput,
        "triage_definition_name",
        "triageDefinitionName",
        "triage_definition_id",
        "triage_definition_id",
        "create_triage_definitions",
        "update_triage_definitions",
    ),
    Case(
        "routing_rules",
        RoutingRuleInput,
        "routing_rule_name",
        "routingRuleName",
        "routing_rule_id",
        "routing_rule_id",
        "create_routing_rules",
        "update_routing_rules",
    ),
    Case(
        "enrichment_fields",
        EnrichmentFieldInput,
        "enrichment_field_name",
        "enrichmentFieldName",
        "enrichment_field_id",
        "enrichment_field_id",
        "create_enrichment_field",
        "update_enrichment_fields",
    ),
]


def _domain() -> tuple[ConfigDomain, RecorderAPI]:
    alerts_api = RecorderAPI()
    domain = ConfigDomain(
        datahub_api=RecorderAPI(),
        sand_api=RecorderAPI(),
        alerts_api=alerts_api,
        workflows_api=RecorderAPI(),
    )
    return domain, alerts_api


@pytest.mark.parametrize("case", CASES, ids=[case.manager for case in CASES])
def test_to_payload_sets_only_given_fields(case: Case) -> None:
    spec = case.input_class(**{case.name_field: "Ops"})
    rep = spec.to_payload()
    assert rep.additional_properties == {}
    assert rep.to_dict() == {case.name_key: "Ops"}
    assert spec.raw_dict() == {case.name_key: "Ops"}
    snapshot = spec.to_dict()
    assert snapshot[case.name_field] == "Ops"
    assert snapshot[case.id_field] is None
    assert set(snapshot) == {field.name for field in dataclasses.fields(spec)}


@pytest.mark.parametrize("case", CASES, ids=[case.manager for case in CASES])
def test_create_accepts_spec_or_body_but_not_both(case: Case) -> None:
    domain, api = _domain()
    service = getattr(domain, case.manager)
    spec = case.input_class(**{case.name_field: "Ops"}, **case.create_fields)

    created = service.create(spec=spec)
    assert created is not None
    assert api.calls[-1][0] == case.create_op
    assert api.calls[-1][1]["body"].to_dict() == spec.raw_dict()

    service.create(body={case.name_key: "Raw"})
    assert api.calls[-1][1]["body"] == {case.name_key: "Raw"}

    with pytest.raises(AdminOperationError, match="not both"):
        service.create(spec=spec, body={})
    with pytest.raises(AdminOperationError, match="payload is required"):
        service.create()
    assert len(api.calls) == 2


@pytest.mark.parametrize("case", CASES, ids=[case.manager for case in CASES])
def test_update_injects_the_path_id(case: Case) -> None:
    domain, api = _domain()
    service = getattr(domain, case.manager)
    spec = case.input_class(**{case.name_field: "Ops"})

    updated = service.update(**{case.id_kwarg: "id-1"}, spec=spec)
    assert updated is not None
    assert api.calls[-1][0] == case.update_op
    assert api.calls[-1][1][case.id_kwarg] == "id-1"
    assert getattr(api.calls[-1][1]["body"], case.id_field) == "id-1"
    assert getattr(spec, case.id_field) is None  # the caller's spec is untouched

    matching = dataclasses.replace(spec, **{case.id_field: "id-1"})
    service.update(**{case.id_kwarg: "id-1"}, spec=matching)
    with pytest.raises(AdminOperationError, match="does not match the path id"):
        service.update(**{case.id_kwarg: "other"}, spec=matching)

    service.update(**{case.id_kwarg: "id-1"}, body={case.name_key: "Raw"})
    assert api.calls[-1][1]["body"] == {case.name_key: "Raw"}
    with pytest.raises(AdminOperationError, match="not both"):
        service.update(**{case.id_kwarg: "id-1"}, spec=spec, body={})
    with pytest.raises(AdminOperationError, match="payload is required"):
        service.update(**{case.id_kwarg: "id-1"})


@pytest.mark.parametrize("case", CASES, ids=[case.manager for case in CASES])
def test_async_twins_use_the_async_operations(case: Case) -> None:
    domain, api = _domain()
    service = getattr(domain, case.manager)
    spec = case.input_class(**{case.name_field: "Ops"}, **case.create_fields)

    async def run() -> None:
        assert await service.create_async(spec=spec) is not None
        assert await service.update_async(**{case.id_kwarg: "id-1"}, spec=spec) is not None
        with pytest.raises(AdminOperationError, match="not both"):
            await service.create_async(spec=spec, body={})
        with pytest.raises(AdminOperationError, match="payload is required"):
            await service.update_async(**{case.id_kwarg: "id-1"})

    asyncio.run(run())
    # `update_async` reads the ETag with a detailed GET before the PUT.
    names = [name for name, _ in api.calls]
    assert names[0] == f"{case.create_op}_async"
    assert names[-1] == f"{case.update_op}_async"
    assert all(name.endswith("_detailed_async") for name in names[1:-1])
    assert getattr(api.calls[-1][1]["body"], case.id_field) == "id-1"


@pytest.mark.parametrize("case", CASES, ids=[case.manager for case in CASES])
def test_from_record_round_trips_through_create(case: Case) -> None:
    domain, _api = _domain()
    service = getattr(domain, case.manager)
    spec = case.input_class(**{case.name_field: "Ops", case.id_field: "id-7"}, **case.create_fields)

    record = service.create(spec=spec)
    rebuilt = case.input_class.from_record(record)
    assert rebuilt == spec
    assert case.input_class.from_record(spec.to_payload()) == spec
    assert case.input_class.from_record(spec.raw_dict()) == spec
    assert case.input_class.from_record(spec.to_dict()) == spec

    changed = dataclasses.replace(rebuilt, **{case.name_field: "Renamed"})
    assert changed.raw_dict() == {case.name_key: "Renamed", **spec.raw_dict()} | {
        case.name_key: "Renamed"
    }


def test_queue_input_carries_every_writable_field() -> None:
    spec = QueueInput(
        queue_name="Ops",
        domain_id="dom-1",
        queue_priority=5,
        queue_status="ACTIVE",
        queue_sticky=True,
        accept_manual_alerts=False,
        dispositions=[{"alertDispositionId": "d-1"}],
        routing_rule="rule",
    )
    assert spec.raw_dict() == {
        "queueName": "Ops",
        "domainId": "dom-1",
        "queuePriority": 5,
        "queueStatus": "ACTIVE",
        "queueSticky": True,
        "acceptManualAlerts": False,
        "dispositions": [{"alertDispositionId": "d-1"}],
        "routingRule": "rule",
    }
    assert spec.to_payload().additional_properties == {}
    audit = {**spec.raw_dict(), "createdBy": "admin", "links": [], "queueId": "q-1"}
    rebuilt = QueueInput.from_record(audit)
    assert rebuilt.queue_id == "q-1"
    assert rebuilt.dispositions == [{"alertDispositionId": "d-1"}]
    assert dataclasses.replace(rebuilt, queue_priority=9).raw_dict()["queuePriority"] == 9


def test_domain_input_maps_the_irregular_sfe_key() -> None:
    spec = DomainInput(
        domain_name="Fraud",
        prompt_for_sfe_reason_code=True,
        sfe_disposition_reason_productivity_mapping_json={"CODE": "PRODUCTIVE"},
        default_alert_score=10,
    )
    payload = spec.to_payload()
    assert payload.additional_properties == {}
    assert payload.prompt_for_sfe_reason_code is True
    assert spec.raw_dict() == {
        "domainName": "Fraud",
        "defaultAlertScore": 10,
        "promptForSFEReasonCode": True,
        "sfeDispositionReasonProductivityMappingJson": {"CODE": "PRODUCTIVE"},
    }
    assert DomainInput.from_record(payload) == spec


def test_strategy_and_disposition_inputs_pass_nested_payloads_through() -> None:
    strategy = StrategyInput(
        strategy_name="S",
        triage_definition={"triageDefinitionName": "T"},
        queues=[{"queueName": "Q"}],
        score_range_low=0,
        score_range_high=100,
    )
    assert strategy.raw_dict()["triageDefinition"] == {"triageDefinitionName": "T"}
    assert strategy.raw_dict()["queues"] == [{"queueName": "Q"}]
    assert strategy.to_payload().additional_properties == {}
    assert StrategyInput.from_record(strategy.to_payload()).queues == [{"queueName": "Q"}]

    disposition = AlertDispositionInput(
        alert_disposition_name="Close",
        alert_disposition_resolution_code="NON_PRODUCTIVE",
        prompt_for_note_flag=True,
        queues=[{"queueId": "q-1"}],
    )
    assert disposition.raw_dict() == {
        "alertDispositionName": "Close",
        "alertDispositionResolutionCode": "NON_PRODUCTIVE",
        "promptForNoteFlag": True,
        "queues": [{"queueId": "q-1"}],
    }

    triage = TriageDefinitionInput(
        triage_definition_name="T", column_definitions_json=[{"field": "score"}]
    )
    assert triage.raw_dict()["columnDefinitionsJson"] == [{"field": "score"}]
    enrichment = EnrichmentFieldInput(
        enrichment_field_name="country", enrichment_field_id_data_type_code="STRING"
    )
    assert enrichment.raw_dict()["enrichmentFieldIdDataTypeCode"] == "STRING"


def test_routing_rule_input_nests_logic_expressions() -> None:
    typed = LogicExpressionInput(
        routing_rule_id="rr-1", property_name="score", condition_code="EQ", value_text="10"
    )
    spec = RoutingRuleInput(
        routing_rule_name="High score",
        queue_id="q-1",
        disjunction_flag=False,
        logic_expressions=[typed, {"propertyName": "queueId", "conditionCode": "EQ"}],
    )
    assert spec.raw_dict() == {
        "routingRuleName": "High score",
        "queueId": "q-1",
        "disjunctionFlag": False,
        "logicExpressions": [
            {
                "routingRuleId": "rr-1",
                "propertyName": "score",
                "conditionCode": "EQ",
                "valueText": "10",
            },
            {"propertyName": "queueId", "conditionCode": "EQ"},
        ],
    }
    assert spec.to_dict()["logic_expressions"][0] == typed.to_dict()

    rebuilt = RoutingRuleInput.from_record(spec.to_payload())
    assert rebuilt.logic_expressions is not None
    assert rebuilt.logic_expressions[0] == typed
    # A nested expression without a routing rule id stays a plain mapping.
    assert rebuilt.logic_expressions[1] == {"propertyName": "queueId", "conditionCode": "EQ"}
    assert rebuilt.raw_dict() == spec.raw_dict()


class StampAPI(RecorderAPI):
    """Alert API whose disposition PUT checks ``modifiedTimeStamp`` like the service."""

    def __init__(self, reads: list[str], *, server_stamp: str, put_error: int | None = None):
        super().__init__()
        # Each detailed GET returns the next stamp in ``reads``; the last one sticks.
        self.reads = list(reads)
        self.server_stamp = server_stamp
        self.put_error = put_error

    def _respond(self, name: str, kwargs: dict[str, Any]) -> Any:
        if name.startswith("get_alert_disposition_detailed"):
            self.calls.append((name, kwargs))
            if not self.reads:
                return SimpleNamespace(
                    parsed=AlertsError2(http_status_code=404, message="missing"),
                    headers={},
                    status_code=404,
                )
            stamp = self.reads.pop(0) if len(self.reads) > 1 else self.reads[0]
            return SimpleNamespace(
                parsed=AlertDispositionRep.from_dict({
                    "alertDispositionId": kwargs["disposition_id"],
                    **DISPOSITION_AUDIT,
                    "modifiedTimeStamp": stamp,
                }),
                headers={"ETag": f'"{stamp}"'},
                status_code=200,
            )
        if name.startswith("update_alert_dispositions"):
            self.calls.append((name, kwargs))
            if self.put_error is not None:
                return AlertsError2(http_status_code=self.put_error, message="refused")
            body = kwargs["body"]
            sent = body.to_dict() if hasattr(body, "to_dict") else dict(body)
            if sent.get("modifiedTimeStamp") != self.server_stamp:
                return AlertsError2(http_status_code=400, message="stale")
            return body
        return super()._respond(name, kwargs)


def _stamp_service(
    reads: list[str], *, server_stamp: str = "s1", put_error: int | None = None
) -> tuple[Any, StampAPI]:
    api = StampAPI(reads, server_stamp=server_stamp, put_error=put_error)
    domain = ConfigDomain(
        datahub_api=RecorderAPI(),
        sand_api=RecorderAPI(),
        alerts_api=api,
        workflows_api=RecorderAPI(),
    )
    return domain.alert_dispositions, api


SPEC = AlertDispositionInput(
    alert_disposition_name="Close",
    alert_disposition_resolution_code="NON_PRODUCTIVE",
)


def _update(service: Any, is_async: bool, **kwargs: Any) -> Any:
    if is_async:
        return asyncio.run(service.update_async(**kwargs))
    return service.update(**kwargs)


def _puts(api: StampAPI) -> list[dict[str, Any]]:
    return [kwargs for name, kwargs in api.calls if name.startswith("update_alert_dispositions")]


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_typed_disposition_update_carries_the_audit_fields_it_read(is_async: bool) -> None:
    # The PUT needs the record's modifiedTimeStamp, which the typed
    # input cannot carry; the SDK copies it from the read the update is based on.
    service, api = _stamp_service(["s1"])
    assert _update(service, is_async, disposition_id="d-1", spec=SPEC) is not None
    suffix = "_async" if is_async else ""
    assert [name for name, _ in api.calls] == [
        f"get_alert_disposition_detailed{suffix}",
        f"update_alert_dispositions{suffix}",
    ]
    (put,) = _puts(api)
    assert put["body"].to_dict() == {
        "alertDispositionId": "d-1",
        **SPEC.raw_dict(),
        **DISPOSITION_AUDIT,
        "modifiedTimeStamp": "s1",
    }
    # The ETag of the same read guards the PUT.
    assert put["if_match"] == '"s1"'
    assert SPEC.alert_disposition_id is None


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_typed_disposition_update_maps_a_stale_stamp_to_a_conflict(is_async: bool) -> None:
    # The record changed between the read and the PUT, so the service
    # refuses the carried stamp with a 400. The SDK reads the record again,
    # sees the stamp moved and raises a conflict. It never resends.
    service, api = _stamp_service(["s1", "s2"], server_stamp="s2")
    with pytest.raises(AdminConflictError, match="changed on the server") as caught:
        _update(service, is_async, disposition_id="d-1", spec=SPEC)
    assert caught.value.status_code == 400
    assert isinstance(caught.value.__cause__, AdminOperationError)
    (put,) = _puts(api)
    assert put["body"].to_dict()["modifiedTimeStamp"] == "s1"
    assert api.calls[-1][0].startswith("get_alert_disposition_detailed")


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_typed_disposition_update_keeps_a_400_when_the_stamp_did_not_move(
    is_async: bool,
) -> None:
    # A 400 for another reason stays an AdminOperationError.
    service, api = _stamp_service(["s1"], put_error=400)
    with pytest.raises(AdminOperationError) as caught:
        _update(service, is_async, disposition_id="d-1", spec=SPEC)
    assert not isinstance(caught.value, AdminConflictError)
    assert caught.value.status_code == 400
    assert len(_puts(api)) == 1


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("status", [409, 412])
def test_typed_disposition_update_maps_409_and_412_to_a_conflict(
    is_async: bool, status: int
) -> None:
    # The existing conflict statuses still map without a second read.
    service, api = _stamp_service(["s1"], put_error=status)
    with pytest.raises(AdminConflictError) as caught:
        _update(service, is_async, disposition_id="d-1", spec=SPEC)
    assert caught.value.status_code == status
    assert api.calls[-1][0].startswith("update_alert_dispositions")


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_typed_disposition_update_rejects_a_stale_if_match_before_the_put(
    is_async: bool,
) -> None:
    # The caller's ETag is checked against the read that supplied the
    # stamp, so the guard covers the caller's whole read-modify-write.
    service, api = _stamp_service(["s2"], server_stamp="s2")
    with pytest.raises(AdminConflictError):
        _update(service, is_async, disposition_id="d-1", spec=SPEC, if_match='"s1"')
    assert _puts(api) == []


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_forced_typed_disposition_update_still_carries_the_stamp(
    is_async: bool, caplog: pytest.LogCaptureFixture
) -> None:
    # Force drops If-Match and logs a WARNING, as documented; the body
    # still carries the stamp, because the service checks it regardless.
    service, api = _stamp_service(["s1"])
    with caplog.at_level("WARNING"):
        _update(service, is_async, disposition_id="d-1", spec=SPEC, force=True, if_match='"x"')
    (put,) = _puts(api)
    assert put["body"].to_dict()["modifiedTimeStamp"] == "s1"
    assert not isinstance(put.get("if_match"), str)
    assert any(record.levelname == "WARNING" for record in caplog.records)


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_typed_disposition_update_of_a_missing_record_raises_not_found(is_async: bool) -> None:
    # With nothing to carry the stamp from, nothing is sent.
    service, api = _stamp_service([])
    with pytest.raises(AdminNotFoundError):
        _update(service, is_async, disposition_id="d-1", spec=SPEC)
    assert _puts(api) == []


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
def test_raw_disposition_body_is_sent_without_carried_fields(is_async: bool) -> None:
    # Body= stays the escape hatch and is sent as given.
    service, api = _stamp_service(["s1"])
    _update(service, is_async, disposition_id="d-1", body={"modifiedTimeStamp": "s1"})
    (put,) = _puts(api)
    assert put["body"] == {"modifiedTimeStamp": "s1"}

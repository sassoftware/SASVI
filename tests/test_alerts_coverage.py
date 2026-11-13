# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Behavioral coverage for sasvi.alerts._implementation payload builders,
SFE-disposition resolution, async twins, and bound-handle accessors.

Mirrors the fake-API patterns in tests/test_capabilities.py and
tests/test_alerts_service_helpers.py: fake alerts + datahub objects that record
call kwargs and return real generated wire models. No network, no live markers.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime
from types import SimpleNamespace
from typing import Any, cast

import pytest

from sasvi._document_runtime import DocumentRuntimeError
from sasvi._generated.alerts.models.alerting_event_nested_rep import AlertingEventNestedRep
from sasvi._generated.alerts.models.disposition_request import DispositionRequest
from sasvi._generated.alerts.models.disposition_response_collection_rep import (
    DispositionResponseCollectionRep,
)
from sasvi._generated.alerts.models.disposition_response_rep import DispositionResponseRep
from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from sasvi._generated.alerts.models.scenario_fired_event_disposition_rep import (
    ScenarioFiredEventDispositionRep,
)
from sasvi.alerts._alert import AlertingEvent
from sasvi.alerts._dispositions import (
    AlertScenarioDispositionInput,
    _apply_sfe_dispositions_to_request,
    _as_sfe_disposition,
    _derive_sfe_dispositions_from_request,
    _disposition_document_field_infos,
    _ensure_disposition_response_success,
    _filter_promptable_scenario_fired_events,
    _first_disposition_response_item,
    _looks_like_user_group_value,
    _normalize_disposition_request,
    _required_sfe_disposition_ids,
    _serialize_disposition_document_fields,
)
from sasvi.alerts._inputs import (
    ContributingObjectInput,
    ObjectRef,
    ScenarioFiredEventInput,
    _resolve_sfe_value_fields,
    _wire_value_fields,
)
from sasvi.alerts._records import (
    ProductivityRatingOption,
    ScenarioProductivityOption,
    _as_extended_scenario_fired_event,
    _collection_items,
    _normalize_sfe_value,
)
from sasvi.alerts._scenario_events import ScenarioFiredEvent
from sasvi.alerts._services import AlertsService
from sasvi.documents import Document, DocumentCollection
from sasvi.errors import AlertNotFoundError, AlertOperationError, DispositionPromptRequiredError
from sasvi.reference_lists.service import ReferenceListsService
from tests.test_alerts_service_helpers import _PagingAlertsAPI
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI


class _AsyncAlertsAPI(FakeAlertsAPI):
    """FakeAlertsAPI plus the async twins the sync fake omits."""

    async def get_alerting_event_async(self, **kwargs: Any) -> AlertingEventNestedRep:
        self.calls.append(("get_alerting_event_async", kwargs))
        return self.get_alerting_event(**kwargs)

    async def get_extended_scenario_fired_events_async(self, **kwargs: Any) -> Any:
        self.calls.append(("get_extended_scenario_fired_events_async", kwargs))
        return self.get_extended_scenario_fired_events(**kwargs)

    async def create_perform_action_async(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("create_perform_action_async", kwargs))
        return self.create_perform_action(**kwargs)


class _NoSfeAlertingEventAlertsAPI(_AsyncAlertsAPI):
    """Returns an alerting event with no scenario-fired events so refresh falls
    back to the extended-scenario-fired-events endpoint."""

    def get_alerting_event(self, **kwargs: Any) -> AlertingEventNestedRep:
        self.calls.append(("get_alerting_event", kwargs))
        return AlertingEventNestedRep(
            domain_id="domain-1",
            alerting_event_id=kwargs["event_id"],
            alert_id="alert-1",
        )


def _documents() -> DocumentCollection:
    return DocumentCollection(datahub_api=cast(Any, FakeAlertDocumentsAPI()))


def _sfe(
    snapshot: ExtendedScenarioFiredEventRep,
    *,
    alert_id: str | None = "alert-1",
    alerting_event_id: str | None = None,
    alerts_api: Any | None = None,
) -> ScenarioFiredEvent:
    return ScenarioFiredEvent(
        alerts_api=cast(Any, alerts_api or _AsyncAlertsAPI()),
        documents=_documents(),
        alert_id=alert_id,
        alerting_event_id=alerting_event_id,
        snapshot=snapshot,
    )


# --------------------------------------------------------------------------- #
# Payload builders: _wire_value_fields + input raw_dict/to_dict snapshots
# --------------------------------------------------------------------------- #


def test_wire_value_fields_covers_every_value_type() -> None:
    assert _wire_value_fields(None, None) == {"valueType": "TEXT", "valueText": "True"}
    assert _wire_value_fields("hi", None) == {"valueType": "TEXT", "valueText": "hi"}
    assert _wire_value_fields(3, None) == {"valueType": "NUMERIC", "valueNumeric": 3.0}
    assert _wire_value_fields(True, None) == {"valueType": "BOOLEAN", "valueBoolean": True}
    assert _wire_value_fields("2026-04-01", "TIMESTAMP") == {
        "valueType": "TIMESTAMP",
        "valueTimeStamp": "2026-04-01",
    }


def test_scenario_fired_event_input_snapshots_wire_value_and_contributors() -> None:
    sfe_input = ScenarioFiredEventInput.for_entity(
        scenario_id="scn-1",
        entity=("Person", "person-1"),
        scenario_name="Big Payment",
        score=88,
        value=125000.5,
        value_type="NUMERIC",
        message="triggered",
        recommended_queue_id="queue-9",
        scenario_fired_event_id="sfe-77",
        contributing_objects=[
            ContributingObjectInput(
                object_ref=ObjectRef("Account", "acct-1"), workspace=True, triggering=True
            ),
            ("Case", "case-1"),
        ],
    )

    raw = sfe_input.raw_dict()
    assert raw["scenarioId"] == "scn-1"
    assert raw["scenarioName"] == "Big Payment"
    assert raw["score"] == 88
    assert raw["recommendedQueueId"] == "queue-9"
    assert raw["scenarioFiredEventId"] == "sfe-77"
    assert raw["scenarioFiredEntityType"] == "Person"
    assert raw["scenarioFiredEntityId"] == "person-1"
    assert raw["valueType"] == "NUMERIC"
    assert raw["valueNumeric"] == 125000.5
    assert [obj["contributingObjectType"] for obj in raw["contributingObjects"]] == [
        "Account",
        "Case",
    ]

    snap = sfe_input.to_dict()
    assert snap["scenario_fired_entity"] == {
        "entity_type_name": "Person",
        "document_id": "person-1",
    }
    assert snap["contributing_objects"][0]["triggering"] is True

    # No entity, no explicit value -> defaults to TEXT "True".
    bare = ScenarioFiredEventInput(scenario_id="scn-2").raw_dict()
    assert bare["scenarioDescription"] == "scn-2"
    assert bare["valueType"] == "TEXT"
    assert "scenarioFiredEntityId" not in bare
    assert ScenarioFiredEventInput(scenario_id="scn-2").to_dict()["scenario_fired_entity"] is None


def test_contributing_object_input_from_document_and_snapshots() -> None:
    documents = DocumentCollection(datahub_api=cast(Any, FakeAlertDocumentsAPI()))
    document = documents.get(entity_type_name="Person", document_id="person-1")
    assert document is not None
    contributor = ContributingObjectInput.from_document(document, workspace=False, triggering=True)
    assert contributor.object_ref == ObjectRef("Person", "person-1")
    assert contributor.to_dict() == {
        "object_ref": {"entity_type_name": "Person", "document_id": "person-1"},
        "workspace": False,
        "triggering": True,
    }
    raw = contributor.raw_dict()
    assert raw["contributingObjectType"] == "Person"
    assert raw["workspaceFlag"] is False
    assert raw["triggeringFlag"] is True


def test_resolve_sfe_value_fields_error_branches() -> None:
    with pytest.raises(AlertOperationError, match="value_type requires value"):
        _resolve_sfe_value_fields(None, "TEXT")
    with pytest.raises(AlertOperationError, match="must be a str, number, bool"):
        _resolve_sfe_value_fields(object(), None)
    with pytest.raises(AlertOperationError, match="NUMERIC"):
        _resolve_sfe_value_fields("nope", "NUMERIC")
    with pytest.raises(AlertOperationError, match="BOOLEAN"):
        _resolve_sfe_value_fields("nope", "BOOLEAN")
    with pytest.raises(AlertOperationError, match="TIMESTAMP"):
        _resolve_sfe_value_fields(5, "TIMESTAMP")
    with pytest.raises(AlertOperationError, match="one of TEXT, NUMERIC"):
        _resolve_sfe_value_fields("x", "WEIRD")
    assert (
        _resolve_sfe_value_fields(datetime(2026, 1, 2, 3, 4), "TIMESTAMP")["value_time_stamp"]
        == "2026-01-02T03:04:00"
    )
    assert _resolve_sfe_value_fields(date(2026, 1, 2), None)["value_type"] == "TIMESTAMP"


# --------------------------------------------------------------------------- #
# SFE disposition normalization / resolution
# --------------------------------------------------------------------------- #


def test_as_sfe_disposition_covers_every_input_shape() -> None:
    from_input = _as_sfe_disposition(
        AlertScenarioDispositionInput(
            scenario_fired_event="sfe-1",
            resolution_code="PRODUCTIVE",
            comment="ok",
            reason_code="TP",
        )
    )
    assert from_input.scenario_fired_event_id == "sfe-1"
    assert from_input.resolution_comment == "ok"
    assert from_input.reason_code == "TP"

    rep = ScenarioFiredEventDispositionRep(
        scenario_fired_event_id="sfe-2", resolution_code="NON_PRODUCTIVE"
    )
    assert _as_sfe_disposition(rep).scenario_fired_event_id == "sfe-2"
    assert (
        _as_sfe_disposition({
            "scenarioFiredEventId": "sfe-3",
            "resolutionCode": "INDETERMINATE",
        }).scenario_fired_event_id
        == "sfe-3"
    )

    two = _as_sfe_disposition(("sfe-4", "PRODUCTIVE"))
    assert two.scenario_fired_event_id == "sfe-4"
    three = _as_sfe_disposition(("sfe-5", "PRODUCTIVE", "note"))
    assert three.resolution_comment == "note"
    four = _as_sfe_disposition(("sfe-6", "PRODUCTIVE", "note", "reason"))
    assert four.reason_code == "reason"

    with pytest.raises(AlertOperationError, match="tuples must contain"):
        _as_sfe_disposition(("only-one",))  # type: ignore[arg-type]
    with pytest.raises(AlertOperationError, match="must contain mappings"):
        _as_sfe_disposition(cast(Any, 123))


def test_alert_scenario_disposition_input_id_resolution_and_snapshots() -> None:
    event = _sfe(ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1"))
    assert (
        AlertScenarioDispositionInput(
            scenario_fired_event=event, resolution_code="PRODUCTIVE"
        ).scenario_fired_event_id
        == "sfe-1"
    )
    assert (
        AlertScenarioDispositionInput(
            scenario_fired_event="sfe-str", resolution_code="PRODUCTIVE"
        ).scenario_fired_event_id
        == "sfe-str"
    )
    idless = _sfe(ExtendedScenarioFiredEventRep())
    with pytest.raises(AlertOperationError, match="must have an id"):
        _ = AlertScenarioDispositionInput(
            scenario_fired_event=idless, resolution_code="PRODUCTIVE"
        ).scenario_fired_event_id

    disp = AlertScenarioDispositionInput(
        scenario_fired_event=event, resolution_code="PRODUCTIVE", comment="c", reason_code="r"
    )
    assert disp.to_dict()["scenario_fired_event"]["id"] == "sfe-1"
    assert (
        AlertScenarioDispositionInput(
            scenario_fired_event="sfe-x", resolution_code="PRODUCTIVE"
        ).to_dict()["scenario_fired_event"]
        == "sfe-x"
    )
    assert disp.raw_dict()["scenarioFiredEventId"] == "sfe-1"


def test_required_and_derived_and_promptable_sfe_helpers() -> None:
    empty = DispositionRequest()
    assert _required_sfe_disposition_ids(empty) == []
    assert _derive_sfe_dispositions_from_request(empty) == []

    payload = DispositionRequest(
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                display_flag=True,
                current_disposition_resolution_code="PRODUCTIVE",
                current_disposition_comment="looks bad",
                reason_code="TP",
            ),
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-2",
                display_flag=False,
            ),
        ]
    )
    assert _required_sfe_disposition_ids(payload) == ["sfe-1", "sfe-2"]
    derived = _derive_sfe_dispositions_from_request(payload)
    assert [d.scenario_fired_event_id for d in derived] == ["sfe-1"]
    assert derived[0].resolution_comment == "looks bad"

    promptable = _filter_promptable_scenario_fired_events(payload)
    assert promptable == {"sfe-1"}
    # The non-displayed event was filtered out of the request.
    assert [e.scenario_fired_event_id for e in cast(list[Any], payload.scenario_fired_events)] == [
        "sfe-1"
    ]


def test_apply_sfe_dispositions_writes_back_onto_events() -> None:
    payload = DispositionRequest(
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1", display_flag=True)
        ],
        scenario_fired_event_dispositions=[
            ScenarioFiredEventDispositionRep(
                scenario_fired_event_id="sfe-1",
                resolution_code="PRODUCTIVE",
                resolution_comment="reviewed",
                reason_code="TP",
            )
        ],
    )
    _apply_sfe_dispositions_to_request(payload)
    event = cast(list[ExtendedScenarioFiredEventRep], payload.scenario_fired_events)[0]
    assert event.current_disposition_resolution_code == "PRODUCTIVE"
    assert event.current_disposition_comment == "reviewed"
    assert event.reason_code == "TP"


def test_disposition_response_success_and_first_item_helpers() -> None:
    assert _ensure_disposition_response_success("passthrough") == "passthrough"
    assert _first_disposition_response_item("not-a-collection") is None
    assert _first_disposition_response_item(DispositionResponseCollectionRep(items=[])) is None

    ok = DispositionResponseCollectionRep(items=[DispositionResponseRep(success=True)])
    assert _ensure_disposition_response_success(ok) is ok

    failing = DispositionResponseCollectionRep(
        items=[DispositionResponseRep(success=False, message="boom")]
    )
    with pytest.raises(AlertOperationError, match="boom"):
        _ensure_disposition_response_success(failing)

    failing_no_msg = DispositionResponseCollectionRep(items=[DispositionResponseRep(success=False)])
    with pytest.raises(AlertOperationError, match="could not be completed"):
        _ensure_disposition_response_success(failing_no_msg)

    first = _first_disposition_response_item(ok)
    assert first is not None and first.success is True


def test_as_extended_scenario_fired_event_and_normalize_request() -> None:
    passthrough = ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1")
    result = _as_extended_scenario_fired_event(passthrough, alert_id="alert-1")
    assert result.alert_id == "alert-1"
    assert (
        _as_extended_scenario_fired_event({"scenarioFiredEventId": "sfe-2"}).scenario_fired_event_id
        == "sfe-2"
    )
    assert (
        _as_extended_scenario_fired_event(
            ScenarioFiredEventDispositionRep(scenario_fired_event_id="sfe-3")
        ).scenario_fired_event_id
        == "sfe-3"
    )
    with pytest.raises(AlertOperationError, match="Unsupported scenario-fired-event"):
        _as_extended_scenario_fired_event(123)

    request = DispositionRequest(
        scenario_fired_events=[{"scenarioFiredEventId": "sfe-9"}]  # type: ignore[list-item]
    )
    normalized = _normalize_disposition_request(request)
    events = cast(list[ExtendedScenarioFiredEventRep], normalized.scenario_fired_events)
    assert isinstance(events[0], ExtendedScenarioFiredEventRep)


def test_looks_like_user_group_value_variants() -> None:
    class UserRef:
        def to_dict(self) -> dict[str, str]:
            return {"id": "u1", "type": "user"}

    assert _looks_like_user_group_value(UserRef()) is True
    assert _looks_like_user_group_value({"id": "u1", "type": "user"}) is True
    assert _looks_like_user_group_value(("g1", "group")) is True
    assert _looks_like_user_group_value([("u1", "user"), {"id": "g1", "type": "group"}]) is True
    assert _looks_like_user_group_value({"id": "u1", "type": "other"}) is False
    assert _looks_like_user_group_value("plain") is False
    assert _looks_like_user_group_value([]) is False
    assert _looks_like_user_group_value(123) is False


def test_disposition_document_field_infos_and_serialization() -> None:
    class HasCode:
        code = "OBJCODE"

    payload = DispositionRequest()
    payload.additional_properties["documentValidation"] = {
        "owner": {"fieldDataType": "USER_GROUP", "allowMultipleSelections": True},
        "domain": {"fieldDataType": "REFERENCE_DATA", "constrainingListName": "DOMAINS"},
        "": {"fieldDataType": "STRING"},
        "bad": "not-a-mapping",
    }
    infos = _disposition_document_field_infos(payload)
    assert infos["owner"].logical_data_type == "USER_GROUP"
    assert infos["owner"].allow_multiple_selections is True
    assert infos["domain"].constraining_list_name == "DOMAINS"
    assert infos["bad"].data_type is None
    assert "" not in infos

    # No documentValidation at all -> empty metadata.
    assert _disposition_document_field_infos(DispositionRequest()) == {}

    serialized = _serialize_disposition_document_fields(
        {
            "domain": {"code": "DMAP"},  # REFERENCE_DATA mapping -> code
            "extra": HasCode(),  # object exposing .code, no metadata -> code
            "member": ("u1", "user"),  # user-group tuple, no metadata -> serialized
        },
        payload=payload,
    )
    assert serialized["domain"] == "DMAP"
    assert serialized["extra"] == "OBJCODE"
    assert "u1" in cast(str, serialized["member"])


def test_collection_items_and_normalize_sfe_value() -> None:
    class WithItems:
        additional_properties = {"items": [1, 2, 3]}

    assert _collection_items(WithItems()) == [1, 2, 3]
    assert _collection_items([4, 5]) == [4, 5]
    assert _collection_items(object()) == []

    assert _normalize_sfe_value(ExtendedScenarioFiredEventRep(value_boolean=True)) is True
    assert _normalize_sfe_value(ExtendedScenarioFiredEventRep(value_numeric=12.5)) == 12.5
    assert _normalize_sfe_value(ExtendedScenarioFiredEventRep(value_text="hi")) == "hi"
    assert _normalize_sfe_value(ExtendedScenarioFiredEventRep()) is None


# --------------------------------------------------------------------------- #
# ScenarioProductivityOption + ProductivityRatingOption
# --------------------------------------------------------------------------- #


def test_scenario_productivity_option_accessors_and_repr() -> None:
    option = ScenarioProductivityOption({
        "dispositionId": "disp-1",
        "dispositionDefinitionId": "def-1",
        "scenarioId": "scn-1",
        "scenarioName": "Outbound",
        "dispositionResolution": "PRODUCTIVE",
        "displayOrder": 2,
    })
    assert option.id == "disp-1"
    assert option.disposition_definition_id == "def-1"
    assert option.scenario_id == "scn-1"
    assert option.resolution_code == "PRODUCTIVE"
    assert option.display_order == 2
    assert "disp-1" in repr(option)
    assert "Outbound" in repr(option)
    assert option.to_dict()["resolution_code"] == "PRODUCTIVE"

    bare = ScenarioProductivityOption({})
    assert bare.id is None
    assert repr(bare) == "ScenarioProductivityOption(resolution_code=None)"


def test_productivity_rating_option_reasons_filtering() -> None:
    rls = ReferenceListsService(datahub_api=cast(Any, FakeAlertDocumentsAPI()))

    # No reference-list name -> no reasons.
    assert ProductivityRatingOption(code="PRODUCTIVE", label="P").reasons() == []
    # Reference-list name but no service -> no reasons.
    assert (
        ProductivityRatingOption(
            code="PRODUCTIVE", label="P", reason_reference_list_name="SFE_REASON_CODES"
        ).reasons()
        == []
    )
    # Missing reference list -> no reasons.
    assert (
        ProductivityRatingOption(
            code="PRODUCTIVE",
            label="P",
            reason_reference_list_name="DOES_NOT_EXIST",
            _reference_lists=rls,
        ).reasons()
        == []
    )
    # No mapping -> full item list.
    full = ProductivityRatingOption(
        code="PRODUCTIVE",
        label="P",
        reason_reference_list_name="SFE_REASON_CODES",
        _reference_lists=rls,
    ).reasons()
    assert {item.code for item in full} == {"TRUE_POSITIVE", "FALSE_POSITIVE"}

    # Mapping present -> filtered to this option's resolution code.
    filtered_option = ProductivityRatingOption(
        code="PRODUCTIVE",
        label="P",
        reason_reference_list_name="SFE_REASON_CODES",
        reason_productivity_mapping={
            "TRUE_POSITIVE": "PRODUCTIVE",
            "FALSE_POSITIVE": "NON_PRODUCTIVE",
        },
        _reference_lists=rls,
    )
    assert filtered_option._allowed_reason_codes() == {"TRUE_POSITIVE"}
    assert [item.code for item in filtered_option.reasons()] == ["TRUE_POSITIVE"]
    assert filtered_option.resolution_code == "PRODUCTIVE"
    assert filtered_option.to_dict()["reason_reference_list_name"] == "SFE_REASON_CODES"


def test_create_validation_errors_and_bind_created_events_none() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    with pytest.raises(AlertOperationError, match="domain_id is required"):
        service.create(domain_id="", actionable_entity=("Person", "p1"))
    with pytest.raises(AlertOperationError, match="no longer accept top-level"):
        service.create(
            domain_id="domain-1",
            actionable_entity=("Person", "p1"),
            contributing_objects=[("Case", "c1")],
        )
    with pytest.raises(TypeError, match="Unexpected keyword"):
        service.create(domain_id="domain-1", actionable_entity=("Person", "p1"), bogus=1)
    with pytest.raises(AlertOperationError, match="scenario_id is required"):
        service.create(
            domain_id="domain-1",
            actionable_entity=("Person", "p1"),
            scenario_fired_events=[ScenarioFiredEventInput(scenario_id="")],
        )
    assert service._bind_created_events(None) == []


# --------------------------------------------------------------------------- #
# AlertingEvent + Alert + ScenarioFiredEvent bound handles (create-driven)
# --------------------------------------------------------------------------- #


def _created_event(*, alerts_api: FakeAlertsAPI | None = None) -> AlertingEvent:
    api = alerts_api or _AsyncAlertsAPI()
    api.include_alert_ids_in_create_response = True
    api.created_alert_ids = ["alert-1"]
    service = AlertsService(
        alerts_api=cast(Any, api), datahub_api=cast(Any, FakeAlertDocumentsAPI())
    )
    return service.create(
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
        scenario_fired_events=[
            ScenarioFiredEventInput(
                scenario_id="scenario-1",
                value=5,
                value_type="NUMERIC",
                contributing_objects=[("Account", "acct-1")],
            )
        ],
        generate_ids=True,
    )


def test_alerting_event_accessors_refresh_and_scenario_events() -> None:
    event = _created_event()
    assert event.alert_id == "alert-1"
    assert "alert-1" in repr(event)

    event.refresh()
    assert event.domain_id == "domain-1"
    assert event.actionable_entity_type == "Person"
    assert event.actionable_entity_id == "person-1"
    assert event.actionable_entity_label is None
    assert event.alert_origin_code == "SCENARIO"
    assert event.alert_type_code == "ALERT"
    assert event.alert_trigger_text is None
    assert event.recommended_queue_id is None
    assert event.score is None

    sfes = event.scenario_fired_events
    assert [s.id for s in sfes] == ["sfe-1"]
    assert event.to_dict()["scenario_fired_events"][0]["id"] == "sfe-1"

    # sync alert() resolution when alert_id already present.
    resolved = event.alert()
    assert resolved is not None and resolved.alert_id == "alert-1"


def test_alerting_event_async_alert_and_refresh() -> None:
    event = _created_event()

    async def scenario() -> None:
        await event.refresh_async()
        assert event.domain_id == "domain-1"
        alert = await event.alert_async()
        assert alert is not None and alert.alert_id == "alert-1"
        assert await event._build_bound_alert_async(None) is None

    asyncio.run(scenario())


def test_scenario_fired_event_accessors_repr_and_to_dict() -> None:
    event = _created_event()
    event.refresh()
    sfe = event.scenario_fired_events[0]
    assert sfe.id == "sfe-1"
    assert sfe.scenario_id == "scenario-1"
    assert sfe.scenario_name == "Outbound Payments"
    assert sfe.scenario_fired_entity_type == "Person"
    assert sfe.scenario_fired_entity_id == "person-1"
    assert sfe.scenario_fired_entity_label == "Alice"
    assert sfe.score == 97
    assert sfe.display_flag is True
    assert sfe.value_type == "NUMERIC"
    assert sfe.value == 125000.5
    assert sfe.current_disposition_resolution_code == "PRODUCTIVE"
    assert sfe.productivity_rating == "PRODUCTIVE"
    assert "sfe-1" in repr(sfe)
    snap = sfe.to_dict()
    assert snap["id"] == "sfe-1"
    assert snap["productivity_reason_code"] == "TRUE_POSITIVE"


def test_scenario_fired_event_refresh_and_contributing_objects() -> None:
    event = _created_event()
    event.refresh()
    sfe = event.scenario_fired_events[0]

    refreshed = sfe.refresh()
    assert refreshed.id == "sfe-1"

    contributing = sfe.get_contributing_objects()
    assert {doc.document_id for doc in contributing} == {"person-1", "account-1"}


def test_scenario_fired_event_refresh_async_paths() -> None:
    # Direct alerting-event branch: no alerting_event_id, resolved via get_alert_async.
    sfe = _sfe(ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1"))

    async def via_alerting_event() -> None:
        result = await sfe.refresh_async()
        assert result.scenario_fired_entity_label == "Alice"

    asyncio.run(via_alerting_event())

    # Fallback to extended endpoint when the alerting event exposes no SFEs.
    fallback = _sfe(
        ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1"),
        alerting_event_id="event-1",
        alerts_api=_NoSfeAlertingEventAlertsAPI(),
    )

    async def via_fallback() -> None:
        result = await fallback.refresh_async()
        assert result.id == "sfe-1"

    asyncio.run(via_fallback())


def test_scenario_fired_event_refresh_error_paths() -> None:
    # The alert error family, not its DocumentRuntimeError parent.
    idless = _sfe(ExtendedScenarioFiredEventRep())
    with pytest.raises(AlertOperationError, match="has no id"):
        idless.refresh()
    with pytest.raises(AlertOperationError, match="has no id"):
        asyncio.run(idless.refresh_async())
    with pytest.raises(AlertOperationError, match="has no id"):
        idless.rate_productivity(resolution_code="PRODUCTIVE")

    detached = _sfe(ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1"), alert_id=None)
    with pytest.raises(AlertOperationError, match="not yet attached"):
        detached.refresh()
    with pytest.raises(AlertOperationError, match="not yet attached"):
        asyncio.run(detached.refresh_async())

    unknown = _sfe(
        ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-unknown"),
        alerting_event_id="event-1",
        alerts_api=_NoSfeAlertingEventAlertsAPI(),
    )
    with pytest.raises(AlertNotFoundError, match="sfe-unknown was not found"):
        unknown.refresh()
    with pytest.raises(AlertNotFoundError, match="sfe-unknown was not found"):
        asyncio.run(unknown.refresh_async())


def test_scenario_fired_event_rate_productivity_round_trip() -> None:
    event = _created_event()
    event.refresh()
    sfe = event.scenario_fired_events[0]
    updated = sfe.rate_productivity(
        resolution_code="NON_PRODUCTIVE", reason_code="FALSE_POSITIVE", comment="benign"
    )
    assert updated.current_disposition_resolution_code == "NON_PRODUCTIVE"
    api = cast(FakeAlertsAPI, object.__getattribute__(sfe, "_alerts_api"))
    call_names = [name for name, _ in api.calls]
    # Parent alert was checked out and released around the disposition write.
    assert call_names.count("create_perform_action") >= 2
    assert "create_scenario_fired_event_dispositions" in call_names


def test_scenario_fired_event_productivity_options_and_reasons() -> None:
    event = _created_event()
    event.refresh()
    sfe = event.scenario_fired_events[0]
    options = sfe.productivity_options()
    assert [o.code for o in options] == ["PRODUCTIVE", "NON_PRODUCTIVE", "INDETERMINATE"]
    # Domain enables reason prompting and points at SFE_REASON_CODES.
    assert options[0].prompt_for_reason is True
    assert options[0].reason_reference_list_name == "SFE_REASON_CODES"
    assert {item.code for item in options[0].reasons()} == {"TRUE_POSITIVE", "FALSE_POSITIVE"}


def test_scenario_fired_events_manager_list_and_get() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None

    # Explicit filter forces the extended-scenario-fired-events API path.
    listed = alert.scenario_fired_events.list(filter_="eq(scenarioId,'scenario-1')")
    assert [s.id for s in listed] == ["sfe-1"]

    found = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")
    assert found is not None and found.id == "sfe-1"
    assert alert.scenario_fired_events.get(scenario_fired_event_id="missing") is None
    assert "alert-1" in repr(alert.scenario_fired_events)


# --------------------------------------------------------------------------- #
# Alert accessors, refresh, async actions, dispositions
# --------------------------------------------------------------------------- #


def test_an_alert_is_substitutable_for_a_document() -> None:
    # Alert(Document) overrode `raw` to return AlertRep | EnrichedDocument
    # behind a type: ignore[override]. A function annotated to take a Document
    # could read document.raw.object_type_name, type-check cleanly, and raise
    # AttributeError when handed an alert built from an AlertRep. That is the
    # substitution the inheritance claims to guarantee, so test it at runtime as
    # well as in tests/type_checks/document_handles.py.
    def read_any_document(document: Document) -> Any:
        return document.raw.object_type_name

    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    assert isinstance(alert, Document)
    # This is the call that used to raise.
    assert read_any_document(alert) == "alerts"

    # The alert payload is still reachable, under its own name and type.
    assert alert.alert_raw is not None
    alert_payload = alert.alert_raw_dict()
    assert alert_payload is not None
    assert alert_payload["alertId"] == "alert-1"
    # And the two dicts really are different shapes, which is why one accessor
    # could never honestly serve both.
    assert alert.raw_dict() != alert_payload

    # `raw` is still the document for an alert carrying no AlertRep.
    object.__setattr__(alert, "_alert_rep", None)
    assert read_any_document(alert) == "alerts"
    assert alert.alert_raw is None
    assert alert.alert_raw_dict() is None


def test_alert_accessors_and_sync_refresh() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-2")
    assert alert is not None
    assert alert.alert_id == "alert-2"
    assert alert.disposition_note == "Initial note"
    assert alert.disposition_reason_code == "INITIAL_REASON"
    assert alert.queue_id == "queue-1"
    assert alert.current_score == 20
    assert alert.alert_disposition_id == "disp-2"
    assert alert.linked_object_id == "investigation-1"
    assert alert.linked_object_type == "investigation"
    assert alert.current_alerting_event_id == "event-1"
    # `document_raw` was a second name for what `raw` now means.
    assert alert.raw is not None
    assert "alert-2" in repr(alert)
    snap = alert.to_dict()
    assert snap["queue_id"] == "queue-1"
    assert snap["linked_object_type"] == "investigation"

    refreshed = alert.refresh()
    assert refreshed.alert_id == "alert-2"


def test_alert_async_refresh_action_and_disposition() -> None:
    service = AlertsService(
        alerts_api=cast(Any, _AsyncAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    async def scenario() -> None:
        alert = await service.get_async(alert_id="alert-1")
        assert alert is not None
        await alert.refresh_async()
        response = await alert.perform_action_async(action_type="REACTIVATE")
        assert response == {"status": "ok"}
        result = await alert.disposition_async(disposition_id="disp-1")
        assert result.success is True

    asyncio.run(scenario())


def test_alert_disposition_result_and_response_record() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    result = alert.disposition(disposition_id="disp-1")
    assert result.success is True
    assert result.alert_id == "alert-1"
    assert result.message is not None
    assert result.alert_changed is True
    assert result.disposition_id == "disp-1"
    assert result.resolution_code == "NON_PRODUCTIVE"
    assert result.to_dict()["success"] is True
    assert "success=True" in repr(result)

    record = result.item
    assert record is not None
    assert record.success is True
    assert record.alert_id == "alert-1"
    assert record.alert is not None
    assert record.version is None
    assert record.message is not None
    assert "DispositionResponseRecord" in repr(record)


def test_alert_disposition_prompted_flow_and_missing_inputs() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None

    # Full prompted disp-2 flow: note + reason + document fields + SFE dispositions.
    result = alert.disposition(
        disposition_id="disp-2",
        note="Escalating",
        reason_code="REVIEWED",
        document_fields={
            "investigation_name": "Case A",
            "investigation_domain": "PROCURETOPAY",
            "investigation_owner": ("user-1", "user"),
        },
        scenario_fired_event_dispositions=[("sfe-1", "PRODUCTIVE", "reviewed", "TRUE_POSITIVE")],
    )
    assert result.success is True

    # Missing note.
    fresh = service.get(alert_id="alert-1")
    assert fresh is not None
    with pytest.raises(DispositionPromptRequiredError) as missing_note:
        fresh.disposition(disposition_id="disp-2")
    assert missing_note.value.missing[0] == "note"

    # Missing reason once a note is supplied.
    with pytest.raises(DispositionPromptRequiredError) as missing_reason:
        fresh.disposition(disposition_id="disp-2", note="n")
    assert missing_reason.value.missing[0] == "reason_code"

    # Missing scenario-fired-event dispositions once note + reason are supplied.
    with pytest.raises(DispositionPromptRequiredError) as missing_sfe:
        fresh.disposition(
            disposition_id="disp-2",
            note="n",
            reason_code="REVIEWED",
            document_fields={"investigation_name": "X"},
        )
    assert missing_sfe.value.missing == ("scenario_fired_event_dispositions",)


def test_disposition_resolve_id_errors() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    with pytest.raises(AlertOperationError, match="Either disposition_id or resolution_code"):
        alert._resolve_disposition_id(disposition_id=None, resolution_code=None)
    with pytest.raises(AlertOperationError, match="No applicable disposition"):
        alert._resolve_disposition_id(disposition_id=None, resolution_code="NOPE")
    # Unknown explicit id falls back to treating it as a resolution code.
    assert alert._resolve_disposition_id(disposition_id="disp-1", resolution_code=None) == "disp-1"


# --------------------------------------------------------------------------- #
# Async list / list_all paging
# --------------------------------------------------------------------------- #


def test_list_async_and_list_all_async_paging() -> None:
    async def scenario() -> None:
        service = AlertsService(
            alerts_api=cast(Any, _PagingAlertsAPI(["alert-1", "alert-2"])),
            datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        )
        listed = await service.list_async(limit=10)
        assert [a.document_id for a in listed] == ["alert-1", "alert-2"]

        paging = _PagingAlertsAPI(["alert-1", "alert-2", "alert-3"])
        service_all = AlertsService(
            alerts_api=cast(Any, paging),
            datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        )
        all_alerts = await service_all.list_all_async(batch_size=2)
        assert [a.document_id for a in all_alerts] == ["alert-1", "alert-2", "alert-3"]
        starts = [kwargs["start"] for name, kwargs in paging.calls if name == "get_alerts_async"]
        assert starts == [0, 2]

    asyncio.run(scenario())


def test_list_all_async_rejects_bad_batch_size() -> None:
    service = AlertsService(
        alerts_api=cast(Any, _PagingAlertsAPI([])),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    with pytest.raises(AlertOperationError, match="batch_size must be greater than 0"):
        asyncio.run(service.list_all_async(batch_size=0))


def test_list_async_drops_unset_and_missing_document_rows(
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging

    paging = _PagingAlertsAPI(["alert-1", None, "missing-doc"])
    service = AlertsService(
        alerts_api=cast(Any, paging),
        datahub_api=cast(Any, FakeAlertDocumentsAPI(missing_alert_ids={"missing-doc"})),
    )

    async def scenario() -> list[Any]:
        with caplog.at_level(logging.WARNING, logger="sasvi.alerts._services"):
            return await service.list_async(limit=10)

    alerts = asyncio.run(scenario())
    assert [a.document_id for a in alerts] == ["alert-1"]
    assert any("dropped" in record.getMessage() for record in caplog.records)


def test_alerting_event_alert_wait_tolerates_a_not_yet_visible_event() -> None:
    """A fresh event can 404 on the first poll while alert generation runs.

    Live-verified 2026-09-13 on a procurement tenant: ``alert(wait=True)`` used
    to raise on that first 404 instead of polling to the deadline.
    """
    from sasvi._generated.alerts.models.error_2 import Error2 as AlertsError2

    class _LateEventAPI(_AsyncAlertsAPI):
        def __init__(self) -> None:
            super().__init__()
            self.misses = 2

        def get_alerting_event(self, **kwargs: Any) -> Any:
            if self.misses:
                self.misses -= 1
                self.calls.append(("get_alerting_event", kwargs))
                return AlertsError2(http_status_code=404, message="not yet")
            return super().get_alerting_event(**kwargs)

        async def get_alerting_event_async(self, **kwargs: Any) -> Any:
            return self.get_alerting_event(**kwargs)

    def _pending_event(api: _LateEventAPI) -> AlertingEvent:
        # Like _created_event, but the create response carries no alert id yet.
        service = AlertsService(
            alerts_api=cast(Any, api), datahub_api=cast(Any, FakeAlertDocumentsAPI())
        )
        api.include_alert_ids_in_create_response = False
        api.created_alert_ids = ["alert-1"]
        event = service.create(
            domain_id="domain-1",
            actionable_entity=("Person", "person-1"),
            scenario_fired_events=[
                ScenarioFiredEventInput(scenario_id="scenario-1", value=5, value_type="NUMERIC")
            ],
            generate_ids=True,
        )
        assert event.alert_id is None
        return event

    api = _LateEventAPI()
    event = _pending_event(api)
    resolved = event.alert(wait=True, timeout=5.0, poll_interval=0.01)
    assert resolved is not None and resolved.alert_id == "alert-1"
    assert len([c for c in api.calls if c[0] == "get_alerting_event"]) >= 3

    # Never visible before the deadline: the not-found still surfaces.
    api = _LateEventAPI()
    api.misses = 10_000
    event = _pending_event(api)
    with pytest.raises(DocumentRuntimeError, match="was not found"):
        event.alert(wait=True, timeout=0.05, poll_interval=0.01)

    api = _LateEventAPI()
    event = _pending_event(api)

    async def scenario() -> None:
        resolved = await event.alert_async(wait=True, timeout=5.0, poll_interval=0.01)
        assert resolved is not None and resolved.alert_id == "alert-1"

    asyncio.run(scenario())

    # The deadline miss is the typed not-found, async too.
    api = _LateEventAPI()
    api.misses = 10_000
    event = _pending_event(api)
    with pytest.raises(AlertNotFoundError, match="was not found") as not_found:
        asyncio.run(event.alert_async(wait=True, timeout=0.05, poll_interval=0.01))
    assert not_found.value.status_code == 404

    # A non-404 failure is not "not yet visible"; it propagates on the
    # first poll instead of being retried to the deadline and hidden.
    class _FailingEventAPI(_LateEventAPI):
        status = 403

        def get_alerting_event(self, **kwargs: Any) -> Any:
            self.calls.append(("get_alerting_event", kwargs))
            return AlertsError2(http_status_code=self.status, message="forbidden")

    for status in (403, 500):
        _FailingEventAPI.status = status
        api = _FailingEventAPI()
        event = _pending_event(api)
        with pytest.raises(AlertOperationError, match="forbidden") as failure:
            event.alert(wait=True, timeout=5.0, poll_interval=0.01)
        assert not isinstance(failure.value, AlertNotFoundError)
        assert failure.value.status_code == status
        assert len([c for c in api.calls if c[0] == "get_alerting_event"]) == 1

        api = _FailingEventAPI()
        event = _pending_event(api)
        with pytest.raises(AlertOperationError, match="forbidden"):
            asyncio.run(event.alert_async(wait=True, timeout=5.0, poll_interval=0.01))
        assert len([c for c in api.calls if c[0] == "get_alerting_event"]) == 1


def test_productivity_reasons_leave_archived_codes_out() -> None:
    """An archived reason is retired; VI hides it and the services refuse it."""
    live = SimpleNamespace(code="TRUE_POSITIVE", archived=False)
    retired = SimpleNamespace(code="FALSE_POSITIVE", archived=True)
    reference_list = SimpleNamespace(items=SimpleNamespace(list=lambda: [live, retired]))
    lists = SimpleNamespace(get=lambda *, name: reference_list)

    option = ProductivityRatingOption(
        code="PRODUCTIVE",
        label="P",
        reason_reference_list_name="SFE_REASON_CODES",
        _reference_lists=cast(Any, lists),
    )

    assert option.reasons() == [live]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert-service audit trail, versions, scorecards, scores, and event listing.

Offline coverage for ``alert.audit`` (``AlertAuditManager``), ``Alert.scorecard``,
``AlertingEvent.scorecard`` / ``scores``, ``ScenarioFiredEvent.details`` /
``get_replicated_objects`` and ``client.alerts.events`` over the
``FakeAlertsAPI`` / ``FakeAlertDocumentsAPI`` stubs. Every sync test has an
``asyncio.run`` twin.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, cast

import pytest

from sasvi._generated.alerts.models.alerting_event_nested_rep import AlertingEventNestedRep
from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from sasvi._generated.alerts.types import UNSET
from sasvi.alerts import (
    Alert,
    AlertAuditManager,
    AlertHistoryAction,
    AlertHistoryActionType,
    AlertingEvent,
    AlertingEventsService,
    AlertingScore,
    AlertScorecard,
    AlertsService,
    AlertVersionSummary,
    EntityScenarioScore,
    ScenarioFiredEvent,
    ScenarioFiredEventDetail,
)
from sasvi.documents import Document
from sasvi.documents._managers import HistoryManager
from sasvi.errors import AlertOperationError
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

HISTORY_ACCEPT_ITEM = "application/vnd.sas.investigate.action+json"
ACTION_TYPE_ACCEPT_ITEM = "application/vnd.sas.investigate.action.type"


def _calls(api: FakeAlertsAPI, name: str) -> list[dict[str, Any]]:
    return [kwargs for op, kwargs in api.calls if op == name]


def _service() -> tuple[FakeAlertsAPI, AlertsService]:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=cast(Any, alerts_api),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    return alerts_api, service


def _alert() -> tuple[FakeAlertsAPI, AlertsService, Alert]:
    alerts_api, service = _service()
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    return alerts_api, service, alert


# --------------------------------------------------------------------------- #
# alert.audit
# --------------------------------------------------------------------------- #


def test_alert_audit_is_separate_from_document_history() -> None:
    _api, _service_, alert = _alert()

    assert isinstance(alert.audit, AlertAuditManager)
    assert isinstance(alert.history, HistoryManager)
    assert "alert.history" in repr(alert.audit)
    assert "alert-1" in repr(alert.audit)


def _assert_history_page(alerts_api: FakeAlertsAPI, actions: list[AlertHistoryAction]) -> None:
    assert [action.action_sk for action in actions] == ["11", "10"]
    first = actions[0]
    assert isinstance(first, AlertHistoryAction)
    assert first.action_type == "SFE_RATING_ACTION"
    assert first.action == "Rated a scenario-fired event"
    assert first.object_type == "Alert"
    assert first.object_id == "alert-1"
    assert first.object_version == 2
    assert first.created_by == "sas"
    assert first.created_at == "2026-04-03T12:00:00Z"
    detail = first.details[0]
    assert detail.kind == "tableItem"
    assert detail.title == "Scenario-fired event settings"
    assert detail.headings == ["Object Type", "Object", "New Productivity Rating"]
    assert detail.rows == [["Person", "Alice", "Productive"]]
    assert actions[1].details == []
    assert first.raw_dict()["alertActionSk"] == 11
    json.dumps(first.to_dict())
    assert first.to_dict()["details"][0]["headings"] == detail.headings

    call = _calls(alerts_api, "get_base_summarized_history_actions")[0]
    assert call["alert_id"] == "alert-1"
    assert call["limit"] == 5
    assert call["start"] == 0
    assert call["sort_by"] == "createdAt:descending"
    assert call["accept_item"] == HISTORY_ACCEPT_ITEM
    assert call["action_type"] is UNSET


def test_audit_actions_reads_collection_items_from_additional_properties() -> None:
    alerts_api, _service_, alert = _alert()

    actions = alert.audit.actions(limit=5)
    _assert_history_page(alerts_api, actions)

    filtered = alert.audit.actions(action_type="CHECKOUT")
    assert [action.action_sk for action in filtered] == ["10"]
    assert _calls(alerts_api, "get_base_summarized_history_actions")[1]["action_type"] == (
        "CHECKOUT"
    )


def test_audit_actions_reads_collection_items_from_additional_properties_async() -> None:
    alerts_api, _service_, alert = _alert()

    actions = asyncio.run(alert.audit.actions_async(limit=5))
    _assert_history_page(alerts_api, actions)
    assert _calls(alerts_api, "get_base_summarized_history_actions_async")[0]["limit"] == 5


def test_audit_actions_all_pages_and_rejects_bad_batch_size() -> None:
    alerts_api, _service_, alert = _alert()

    everything = alert.audit.actions_all(batch_size=1)
    assert [action.action_sk for action in everything] == ["11", "10"]
    starts = [c["start"] for c in _calls(alerts_api, "get_base_summarized_history_actions")]
    assert starts == [0, 1, 2]

    with pytest.raises(AlertOperationError, match="batch_size"):
        alert.audit.actions_all(batch_size=0)


def test_audit_actions_all_pages_and_rejects_bad_batch_size_async() -> None:
    alerts_api, _service_, alert = _alert()

    everything = asyncio.run(alert.audit.actions_all_async(batch_size=1))
    assert [action.action_sk for action in everything] == ["11", "10"]
    starts = [c["start"] for c in _calls(alerts_api, "get_base_summarized_history_actions_async")]
    assert starts == [0, 1, 2]

    with pytest.raises(AlertOperationError, match="batch_size"):
        asyncio.run(alert.audit.actions_all_async(batch_size=-1))


def _assert_detailed_action(action: AlertHistoryAction | None) -> None:
    assert isinstance(action, AlertHistoryAction)
    # The by-key endpoint answers in the schema's names (type.name, user,
    # timestamp, details); the record falls back to them after camelCase.
    assert action.action_sk == "11"
    assert action.action_type == "SFE_RATING_ACTION"
    assert action.action == "Rated a scenario-fired event"
    assert action.object_type == "Alert"
    assert action.object_version == 2
    assert action.created_by == "sas"
    assert action.created_at == "2026-04-03T12:00:00Z"
    assert action.details[0].kind == "tableItem"
    assert action.details[0].rows == [["Person", "Alice", "Productive"]]
    assert "links" not in action.to_dict()


def test_audit_action_returns_detail_and_none_when_missing() -> None:
    alerts_api, _service_, alert = _alert()

    _assert_detailed_action(alert.audit.action(action_sk=11))
    assert _calls(alerts_api, "get_detailed_history_action")[0]["alert_action_sk"] == 11

    # The surrogate key round-trips from the record's string form.
    _assert_detailed_action(alert.audit.action(action_sk="11"))
    assert _calls(alerts_api, "get_detailed_history_action")[1]["alert_action_sk"] == 11

    assert alert.audit.action(action_sk=999) is None

    with pytest.raises(AlertOperationError, match="action_sk"):
        alert.audit.action(action_sk="not-a-key")


def test_audit_action_returns_detail_and_none_when_missing_async() -> None:
    alerts_api, _service_, alert = _alert()

    _assert_detailed_action(asyncio.run(alert.audit.action_async(action_sk=11)))
    assert _calls(alerts_api, "get_detailed_history_action_async")[0]["alert_action_sk"] == 11
    assert asyncio.run(alert.audit.action_async(action_sk=999)) is None

    with pytest.raises(AlertOperationError, match="action_sk"):
        asyncio.run(alert.audit.action_async(action_sk=""))


def test_audit_action_types_and_versions() -> None:
    alerts_api, _service_, alert = _alert()

    action_types = alert.audit.action_types()
    assert all(isinstance(item, AlertHistoryActionType) for item in action_types)
    assert [item.name for item in action_types] == ["CHECKOUT", "SFE_RATING_ACTION"]
    assert action_types[0].label == "Checked out"
    assert action_types[0].to_dict() == {"name": "CHECKOUT", "label": "Checked out"}
    call = _calls(alerts_api, "get_base_history_action_types")[0]
    assert call["alert_id"] == "alert-1"
    assert call["accept_item"] == ACTION_TYPE_ACCEPT_ITEM

    versions = alert.audit.versions()
    assert all(isinstance(item, AlertVersionSummary) for item in versions)
    assert versions[0].version == 1
    assert versions[0].alert_id == "alert-1"
    assert versions[0].status_id == "status-open"
    assert versions[0].disposition_id == "disp-2"
    assert versions[0].resolution_code == "PRODUCTIVE"
    assert versions[0].score == 10
    assert versions[0].created_at == "2026-04-01T12:00:00Z"
    assert versions[0].updated_at == "2026-04-02T12:00:00Z"
    assert versions[1].version == 2
    assert versions[1].disposition_id is None
    assert versions[0].to_dict()["version"] == 1
    assert _calls(alerts_api, "get_alert_version_summaries")[0]["alert_id"] == "alert-1"


def test_audit_action_types_and_versions_async() -> None:
    alerts_api, _service_, alert = _alert()

    action_types = asyncio.run(alert.audit.action_types_async())
    assert [item.name for item in action_types] == ["CHECKOUT", "SFE_RATING_ACTION"]
    assert _calls(alerts_api, "get_base_history_action_types_async")[0]["accept_item"] == (
        ACTION_TYPE_ACCEPT_ITEM
    )

    versions = asyncio.run(alert.audit.versions_async())
    assert [item.version for item in versions] == [1, 2]
    assert _calls(alerts_api, "get_alert_version_summaries_async")[0]["alert_id"] == "alert-1"


# --------------------------------------------------------------------------- #
# Scorecards and scores
# --------------------------------------------------------------------------- #


def _assert_scorecard(card: AlertScorecard) -> None:
    assert isinstance(card, AlertScorecard)
    assert card.score == 97
    assert card.range_low == 0
    assert card.range_high == 100
    assert card.description == "High"
    block = card.entity_scenarios[0]
    assert isinstance(block, EntityScenarioScore)
    assert block.entity_id == "person-1"
    assert block.entity_label == "Alice"
    assert block.entity_type == "Person"
    event = block.scenarios[0]
    assert isinstance(event, ScenarioFiredEvent)
    assert event.id == "sfe-1"
    assert event.scenario_name == "Outbound Payments"
    assert event.value == 125000.5
    payload = card.to_dict()
    json.dumps(payload)
    assert payload["entity_scenarios"][0]["scenarios"][0]["id"] == "sfe-1"


def test_alert_scorecard_binds_scenarios_to_the_alert() -> None:
    alerts_api, _service_, alert = _alert()

    card = alert.scorecard()
    _assert_scorecard(card)
    event = card.entity_scenarios[0].scenarios[0]
    assert object.__getattribute__(event, "_alert_id") == "alert-1"
    assert object.__getattribute__(event, "_alerting_event_id") == "event-1"
    assert object.__getattribute__(event, "_domain_id") == "domain-1"
    call = _calls(alerts_api, "get_score_card_new_for_alert")[0]
    assert call["alert_id"] == "alert-1"
    assert call["include_scenario_fired_event_labels"] is False

    alert.scorecard(include_labels=True)
    assert (
        _calls(alerts_api, "get_score_card_new_for_alert")[1]["include_scenario_fired_event_labels"]
        is True
    )


def test_alert_scorecard_binds_scenarios_to_the_alert_async() -> None:
    alerts_api, _service_, alert = _alert()

    card = asyncio.run(alert.scorecard_async(include_labels=True))
    _assert_scorecard(card)
    call = _calls(alerts_api, "get_score_card_new_for_alert_async")[0]
    assert call["alert_id"] == "alert-1"
    assert call["include_scenario_fired_event_labels"] is True


def _event_without_id(alerts_api: FakeAlertsAPI, service: AlertsService) -> AlertingEvent:
    return AlertingEvent(
        alerts_api=cast(Any, alerts_api),
        datahub_api=service._datahub_api,
        documents=service._documents,
        snapshot=AlertingEventNestedRep(),
    )


def test_alerting_event_scorecard_and_scores() -> None:
    alerts_api, service, alert = _alert()
    event = alert.current_alerting_event()
    assert event is not None

    card = event.scorecard()
    _assert_scorecard(card)
    bound = card.entity_scenarios[0].scenarios[0]
    assert object.__getattribute__(bound, "_alerting_event_id") == "event-1"
    call = _calls(alerts_api, "get_score_card")[0]
    assert call["alerting_event_id"] == "event-1"
    assert call["include_scenario_fired_event_labels"] is False

    scores = event.scores()
    assert len(scores) == 1
    score = scores[0]
    assert isinstance(score, AlertingScore)
    assert score.id == "score-1"
    assert score.alerting_event_id == "event-1"
    assert score.score == 97
    assert score.scenario_fired_event_ids == ["sfe-1"]
    assert score.suppressed_scenario_fired_event_ids == ["sfe-9"]
    assert score.calculated is True
    assert score.created_at == "2026-04-01T12:00:00Z"
    assert score.created_by == "sas"
    assert score.updated_at is None
    json.dumps(score.to_dict())
    assert _calls(alerts_api, "get_scores")[0]["event_id"] == "event-1"

    orphan = _event_without_id(alerts_api, service)
    with pytest.raises(AlertOperationError, match="AlertingEvent has no id"):
        orphan.scorecard()
    with pytest.raises(AlertOperationError, match="AlertingEvent has no id"):
        orphan.scores()


def test_alerting_event_scorecard_and_scores_async() -> None:
    alerts_api, service, alert = _alert()
    event = alert.current_alerting_event()
    assert event is not None

    card = asyncio.run(event.scorecard_async(include_labels=True))
    _assert_scorecard(card)
    call = _calls(alerts_api, "get_score_card_async")[0]
    assert call["alerting_event_id"] == "event-1"
    assert call["include_scenario_fired_event_labels"] is True

    scores = asyncio.run(event.scores_async())
    assert [score.id for score in scores] == ["score-1"]
    assert _calls(alerts_api, "get_scores_async")[0]["event_id"] == "event-1"

    orphan = _event_without_id(alerts_api, service)
    with pytest.raises(AlertOperationError, match="AlertingEvent has no id"):
        asyncio.run(orphan.scorecard_async())
    with pytest.raises(AlertOperationError, match="AlertingEvent has no id"):
        asyncio.run(orphan.scores_async())


# --------------------------------------------------------------------------- #
# Scenario-fired event details and replicated objects
# --------------------------------------------------------------------------- #


def _first_event(alert: Alert) -> ScenarioFiredEvent:
    events = alert.scenario_fired_events.list(limit=1)
    assert events
    return events[0]


def _sfe_without_id(alerts_api: FakeAlertsAPI, service: AlertsService) -> ScenarioFiredEvent:
    return ScenarioFiredEvent(
        alerts_api=cast(Any, alerts_api),
        documents=service._documents,
        alert_id="alert-1",
        snapshot=ExtendedScenarioFiredEventRep(),
    )


def _assert_detail(detail: ScenarioFiredEventDetail) -> None:
    assert isinstance(detail, ScenarioFiredEventDetail)
    assert detail.id == "sfe-1"
    assert detail.alerting_event_id == "event-1"
    assert detail.scenario_id == "scenario-1"
    assert detail.scenario_name == "Outbound Payments"
    assert detail.scenario_description == "Large outbound payments"
    assert detail.scenario_origin_code == "DEFAULT"
    assert detail.score == 97
    assert detail.minimum_score == 0
    assert detail.maximum_score == 100
    assert detail.mean_score is None
    assert detail.weight == 1
    assert detail.message_template_text == "Paid {amount}"
    assert detail.message_values == {"amount": "125000.5"}
    assert detail.recommended_queue_id == "queue-1"
    # displayFlag says whether VI shows the event on the alert, which is what a
    # rater filters on before dispositioning.
    assert detail.display_flag is True
    assert detail.replicate_flag is True
    assert detail.replication_policy is None
    assert detail.scenario_fired_entity_type == "Person"
    assert detail.scenario_fired_entity_id == "person-1"
    assert detail.scenario_fired_entity_label == "Alice"
    assert detail.value == 125000.5
    assert detail.value_type == "NUMERIC"
    assert detail.created_by == "sas"
    assert detail.creation_time_stamp == "2026-04-01T12:00:00Z"
    refs = detail.contributing_object_refs
    assert [(ref.entity_type_name, ref.document_id) for ref in refs] == [("Account", "account-1")]
    payload = detail.to_dict()
    json.dumps(payload)
    assert payload["contributing_object_refs"] == [
        {"entity_type_name": "Account", "document_id": "account-1"}
    ]
    assert "links" not in payload


def _assert_bound_documents(documents: list[Document]) -> None:
    assert len(documents) == 2
    assert all(isinstance(document, Document) for document in documents)
    assert [(d.document_type, d.document_id) for d in documents] == [
        ("Person", "person-1"),
        ("Account", "account-1"),
    ]


def test_scenario_fired_event_details_and_replicated_objects() -> None:
    alerts_api, service, alert = _alert()
    event = _first_event(alert)

    detail = event.details()
    _assert_detail(detail)
    # details() returns a separate record; the alert-scoped snapshot is untouched.
    assert event.raw is not detail.raw
    call = _calls(alerts_api, "get_extended_scenario_fired_event")[0]
    assert call["sfe_id"] == "sfe-1"
    assert call["include_scenario_fired_event_labels"] is False
    event.details(include_labels=True)
    assert (
        _calls(alerts_api, "get_extended_scenario_fired_event")[1][
            "include_scenario_fired_event_labels"
        ]
        is True
    )

    replicated = event.get_replicated_objects(limit=5)
    _assert_bound_documents(replicated)
    call = _calls(alerts_api, "get_replicated_objects")[0]
    assert call["sfe_id"] == "sfe-1"
    assert call["limit"] == 5

    # The SDK default stays bounded; the raw operation defaults to 10000.
    event.get_replicated_objects()
    assert _calls(alerts_api, "get_replicated_objects")[1]["limit"] == 50

    # Sync twin of get_contributing_objects_async: same id check, same parsing.
    contributors = event.get_contributing_objects(limit=7)
    _assert_bound_documents(contributors)
    call = _calls(alerts_api, "get_contributing_objects")[0]
    assert call["sfe_id"] == "sfe-1"
    assert call["limit"] == 7

    orphan = _sfe_without_id(alerts_api, service)
    with pytest.raises(AlertOperationError, match="ScenarioFiredEvent has no id"):
        orphan.get_replicated_objects()
    with pytest.raises(AlertOperationError, match="ScenarioFiredEvent has no id"):
        orphan.get_contributing_objects()
    with pytest.raises(AlertOperationError, match="ScenarioFiredEvent has no id"):
        orphan.details()


def test_scenario_fired_event_details_and_replicated_objects_async() -> None:
    alerts_api, service, alert = _alert()
    event = _first_event(alert)

    detail = asyncio.run(event.details_async(include_labels=True))
    _assert_detail(detail)
    call = _calls(alerts_api, "get_extended_scenario_fired_event_async")[0]
    assert call["sfe_id"] == "sfe-1"
    assert call["include_scenario_fired_event_labels"] is True

    replicated = asyncio.run(event.get_replicated_objects_async(limit=5))
    _assert_bound_documents(replicated)
    call = _calls(alerts_api, "get_replicated_objects_async")[0]
    assert call["sfe_id"] == "sfe-1"
    assert call["limit"] == 5

    contributors = asyncio.run(event.get_contributing_objects_async(limit=7))
    _assert_bound_documents(contributors)
    call = _calls(alerts_api, "get_contributing_objects_async")[0]
    assert call["sfe_id"] == "sfe-1"
    assert call["limit"] == 7

    orphan = _sfe_without_id(alerts_api, service)
    with pytest.raises(AlertOperationError, match="ScenarioFiredEvent has no id"):
        asyncio.run(orphan.get_replicated_objects_async())
    with pytest.raises(AlertOperationError, match="ScenarioFiredEvent has no id"):
        asyncio.run(orphan.get_contributing_objects_async())
    with pytest.raises(AlertOperationError, match="ScenarioFiredEvent has no id"):
        asyncio.run(orphan.details_async())


# --------------------------------------------------------------------------- #
# client.alerts.events
# --------------------------------------------------------------------------- #

COMBINED_FILTER = "and(eq(domainId,'domain-1'),eq(alertId,'alert-1'),ge(score,10))"


def _assert_listed_events(events: list[AlertingEvent]) -> None:
    assert [event.id for event in events] == ["event-1", "event-2", "event-3"]
    first = events[0]
    assert isinstance(first, AlertingEvent)
    assert first.alert_id == "alert-1"
    assert first.domain_id == "domain-1"
    assert first.score == 97
    assert first.actionable_entity_label == "Alice"
    bound = first.scenario_fired_events
    assert len(bound) == 1
    assert isinstance(bound[0], ScenarioFiredEvent)
    assert bound[0].id == "sfe-1"
    assert bound[0].scenario_name == "Outbound Payments"
    json.dumps(first.to_dict())


def test_events_service_lists_with_combined_filters_and_pages() -> None:
    alerts_api, service = _service()
    assert isinstance(service.events, AlertingEventsService)
    assert ".list()" in repr(service.events)

    events = service.events.list(
        filter_="eq(domainId,'domain-1')",
        alert_id="alert-1",
        min_score=10,
        limit=5,
        deep=True,
        include_labels=True,
    )
    _assert_listed_events(events)
    call = _calls(alerts_api, "get_alerting_events")[0]
    assert call["filter_"] == COMBINED_FILTER
    assert call["start"] == 0
    assert call["limit"] == 5
    assert call["sort_by"] == "creationTimeStamp:descending"
    assert call["deep"] is True
    assert call["include_scenario_fired_event_labels"] is True

    service.events.list(max_score=50, domain_id="domain-1", actionable_entity_type="Person")
    assert _calls(alerts_api, "get_alerting_events")[1]["filter_"] == (
        "and(eq(domainId,'domain-1'),eq(actionableEntityType,'Person'),le(score,50))"
    )
    service.events.list()
    assert _calls(alerts_api, "get_alerting_events")[2]["filter_"] is UNSET

    everything = service.events.list_all(batch_size=2, alert_id="alert-1")
    _assert_listed_events(everything)
    paged = _calls(alerts_api, "get_alerting_events")[3:]
    assert [(c["start"], c["limit"]) for c in paged] == [(0, 2), (2, 2)]
    assert all(c["filter_"] == "eq(alertId,'alert-1')" for c in paged)

    with pytest.raises(AlertOperationError, match="batch_size"):
        service.events.list_all(batch_size=0)


def test_events_service_lists_with_combined_filters_and_pages_async() -> None:
    alerts_api, service = _service()

    events = asyncio.run(
        service.events.list_async(
            filter_="eq(domainId,'domain-1')",
            alert_id="alert-1",
            min_score=10,
            limit=5,
        )
    )
    _assert_listed_events(events)
    call = _calls(alerts_api, "get_alerting_events_async")[0]
    assert call["filter_"] == COMBINED_FILTER
    assert call["limit"] == 5

    everything = asyncio.run(service.events.list_all_async(batch_size=2))
    _assert_listed_events(everything)
    paged = _calls(alerts_api, "get_alerting_events_async")[1:]
    assert [(c["start"], c["limit"]) for c in paged] == [(0, 2), (2, 2)]

    with pytest.raises(AlertOperationError, match="batch_size"):
        asyncio.run(service.events.list_all_async(batch_size=0))


def test_events_service_get_returns_bound_event_or_none() -> None:
    alerts_api, service = _service()

    event = service.events.get(event_id="event-1")
    assert isinstance(event, AlertingEvent)
    assert event.id == "event-1"
    assert event.scenario_fired_events[0].id == "sfe-1"
    call = _calls(alerts_api, "get_alerting_event")[0]
    assert call["event_id"] == "event-1"
    assert call["include_scenario_fired_event_labels"] is True

    service.events.get(event_id="event-1", include_labels=False)
    assert (
        _calls(alerts_api, "get_alerting_event")[1]["include_scenario_fired_event_labels"] is False
    )

    class MissingEventAPI(FakeAlertsAPI):
        def get_alerting_event(self, **kwargs: Any) -> Any:
            from sasvi._generated.alerts.models.error_2 import Error2

            self.calls.append(("get_alerting_event", kwargs))
            return Error2(http_status_code=404, version=2, message="missing")

    missing_api = MissingEventAPI()
    missing_service = AlertsService(
        alerts_api=cast(Any, missing_api),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    assert missing_service.events.get(event_id="event-9") is None


def test_events_service_get_returns_bound_event_or_none_async() -> None:
    alerts_api, service = _service()

    event = asyncio.run(service.events.get_async(event_id="event-1", include_labels=False))
    assert isinstance(event, AlertingEvent)
    assert event.id == "event-1"
    call = _calls(alerts_api, "get_alerting_event_async")[0]
    assert call["event_id"] == "event-1"
    assert call["include_scenario_fired_event_labels"] is False


def test_history_wrappers_accept_live_key_spellings() -> None:
    """VI 11.1 rows carry actionType/localizedMessage rather than the spec's names."""
    from sasvi.alerts import AlertHistoryAction, AlertHistoryActionType

    row = AlertHistoryAction({
        "actionType": "CHECKIN",
        "localizedMessage": "Checked in",
        "version": 1,
    })
    assert row.action_type == "CHECKIN"
    assert row.action == "Checked in"
    assert row.action_sk is None
    kind = AlertHistoryActionType({"actionType": "CHECKIN", "localizedMessage": "Check in"})
    assert (kind.name, kind.label) == ("CHECKIN", "Check in")


def test_history_action_key_falls_back_to_the_self_link() -> None:
    """VI 11.1 omits the surrogate key from the item body; only the self link has it.

    Live-verified on 2026-09-13: ``GET /alerts/{id}/history/actions`` items carry
    ``links[rel=self].href = .../history/actions/212776`` and no key field, and the
    by-key endpoint answers for that number.
    """
    row = AlertHistoryAction({
        "actionType": "CREATE_ALERT_BATCH",
        "action": "Created the alert",
        "version": 1,
        "links": [
            {"method": "GET", "rel": "up", "href": "/svi-alert/alerts/a-1/history/actions"},
            {
                "method": "GET",
                "rel": "self",
                "href": "/svi-alert/alerts/a-1/history/actions/212776",
                "uri": "/svi-alert/alerts/a-1/history/actions/212776",
            },
        ],
    })
    assert row.action_sk == "212776"
    assert "links" not in row.to_dict()

    # A key field in the body still wins over the link.
    keyed = AlertHistoryAction({"alertActionSk": 7, "links": row.raw_dict()["links"]})
    assert keyed.action_sk == "7"

    # A self link that is not a history action, or has no numeric tail, yields None.
    assert (
        AlertHistoryAction({"links": [{"rel": "self", "href": "/x/alerts/a-1"}]}).action_sk is None
    )
    assert (
        AlertHistoryAction({"links": [{"rel": "self", "href": "/history/actions/"}]}).action_sk
        is None
    )


def test_history_action_detail_cells_flatten_typed_empty_values() -> None:
    """A typed cell with no value (``{"type": "STRING"}``) is an empty field, not a dict."""
    row = AlertHistoryAction({
        "actionType": "CREATE_ALERT_BATCH",
        "items": [
            {
                "type": "tableItem",
                "action": "Field values",
                "headings": ["Field", "Value"],
                "rows": [
                    [{"type": "STRING", "value": "Score"}, {"type": "NUMBER", "value": 517}],
                    [{"type": "STRING", "value": "Alert-trigger Text"}, {"type": "STRING"}],
                    [
                        {"type": "STRING", "value": "Enrichment"},
                        {"type": "MAP", "value": {"a": "1"}},
                    ],
                ],
            }
        ],
    })
    rows = row.details[0].rows
    assert rows == [["Score", 517], ["Alert-trigger Text", None], ["Enrichment", {"a": "1"}]]

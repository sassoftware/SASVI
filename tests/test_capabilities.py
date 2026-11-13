# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import inspect
import json
import logging
from collections.abc import Mapping
from datetime import datetime, timezone
from http import HTTPStatus
from types import SimpleNamespace
from typing import Any, ClassVar, Literal, cast

import httpx2
import pytest

from sasvi import ChildImageCreateInput, GroupRef, UserRef
from sasvi._document_runtime import DocumentRuntimeError
from sasvi._generated.alerts.api.alert_dispositions import (
    create_perform_dispositions as create_alert_dispositions_op,
)
from sasvi._generated.alerts.api.alerting_events import (
    create_alerting_events_from_flat_and_nested as create_alerting_events_op,
)
from sasvi._generated.alerts.api.alerts import (
    create_perform_action as create_perform_action_op,
)
from sasvi._generated.alerts.client import Client as GeneratedAlertsClient
from sasvi._generated.alerts.models.action_request import ActionRequest
from sasvi._generated.alerts.models.alert_rep import AlertRep
from sasvi._generated.alerts.models.alert_rep_disposition_data_json import (
    AlertRepDispositionDataJson,
)
from sasvi._generated.alerts.models.alert_version_summary_collection_rep import (
    AlertVersionSummaryCollectionRep,
)
from sasvi._generated.alerts.models.alerting_data_flat_rep import AlertingDataFlatRep
from sasvi._generated.alerts.models.alerting_data_nested_rep import AlertingDataNestedRep
from sasvi._generated.alerts.models.alerting_event_collection_rep import AlertingEventCollectionRep
from sasvi._generated.alerts.models.alerting_event_in_flat_alerting_data_rep import (
    AlertingEventInFlatAlertingDataRep,
)
from sasvi._generated.alerts.models.alerting_event_in_nested_alerting_data_rep import (
    AlertingEventInNestedAlertingDataRep,
)
from sasvi._generated.alerts.models.alerting_event_nested_collection_rep import (
    AlertingEventNestedCollectionRep,
)
from sasvi._generated.alerts.models.alerting_event_nested_rep import AlertingEventNestedRep
from sasvi._generated.alerts.models.detailed_history_action import DetailedHistoryAction
from sasvi._generated.alerts.models.disposition_request import DispositionRequest
from sasvi._generated.alerts.models.disposition_request_document_fields import (
    DispositionRequestDocumentFields,
)
from sasvi._generated.alerts.models.disposition_response_collection_rep import (
    DispositionResponseCollectionRep,
)
from sasvi._generated.alerts.models.disposition_response_rep import DispositionResponseRep
from sasvi._generated.alerts.models.enriched_document_collection_rep import (
    EnrichedDocumentCollectionRep as AlertsEnrichedDocumentCollectionRep,
)
from sasvi._generated.alerts.models.error_2 import Error2 as AlertsError2
from sasvi._generated.alerts.models.extended_scenario_fired_event_collection_rep import (
    ExtendedScenarioFiredEventCollectionRep,
)
from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from sasvi._generated.alerts.models.history_action_type_collection_rep import (
    HistoryActionTypeCollectionRep,
)
from sasvi._generated.alerts.models.scenario_fired_event_disposition_collection_rep import (
    ScenarioFiredEventDispositionCollectionRep,
)
from sasvi._generated.alerts.models.scenario_fired_event_disposition_rep import (
    ScenarioFiredEventDispositionRep,
)
from sasvi._generated.alerts.models.scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
from sasvi._generated.alerts.models.score_card_rep import ScoreCardRep
from sasvi._generated.alerts.models.score_collection_rep import ScoreCollectionRep
from sasvi._generated.alerts.types import UNSET as ALERTS_UNSET
from sasvi._generated.datahub.api.documents import create_document_lock as create_document_lock_op
from sasvi._generated.datahub.api.documents import patch_document as patch_document_op
from sasvi._generated.datahub.client import Client as GeneratedDatahubClient
from sasvi._generated.datahub.models.child_version import ChildVersion
from sasvi._generated.datahub.models.child_version_summary import ChildVersionSummary
from sasvi._generated.datahub.models.child_version_summary_collection import (
    ChildVersionSummaryCollection,
)
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.document_field_values import DocumentFieldValues
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.datahub.models.field_value import FieldValue
from sasvi._generated.datahub.models.file import File as AttachmentFile
from sasvi._generated.datahub.models.historyinfo_collection import HistoryinfoCollection
from sasvi._generated.datahub.models.json_patch_add_operation import JsonPatchAddOperation
from sasvi._generated.datahub.models.reference_list import ReferenceList
from sasvi._generated.datahub.models.reference_list_item import ReferenceListItem
from sasvi._generated.datahub.models.reference_list_summary import ReferenceListSummary
from sasvi._generated.datahub.models.reference_list_summary_collection import (
    ReferenceListSummaryCollection,
)
from sasvi._generated.datahub.models.relationship_type import RelationshipType
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.models.version_summary import VersionSummary
from sasvi._generated.datahub.models.version_summary_collection import VersionSummaryCollection
from sasvi._generated.datahub.types import Response as DatahubResponse
from sasvi._generated.sand.models.graph import Graph
from sasvi._generated.sand.models.highlighting import Highlighting
from sasvi._generated.sand.models.path_collection import PathCollection
from sasvi._generated.sand.models.search_request import SearchRequest
from sasvi._generated.sand.models.search_response import SearchResponse
from sasvi._generated.sand.types import UNSET as SAND_UNSET
from sasvi._generated.workflows.api.tasks import (
    update_claim_workflow_task as claim_workflow_task_op,
)
from sasvi._generated.workflows.api.tasks import (
    update_complete_workflow_task as complete_workflow_task_op,
)
from sasvi._generated.workflows.api.workflows import (
    start_workflow_process_by_name as start_workflow_process_by_name_op,
)
from sasvi._generated.workflows.client import Client as GeneratedWorkflowsClient
from sasvi._generated.workflows.models.action_rep import ActionRep
from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowError2
from sasvi._generated.workflows.models.historical_workflow_task_rep import (
    HistoricalWorkflowTaskRep,
)
from sasvi._generated.workflows.models.selection_rep import SelectionRep
from sasvi._generated.workflows.models.variable_rep import VariableRep
from sasvi._generated.workflows.models.workflow_instance_context_rep import (
    WorkflowInstanceContextRep,
)
from sasvi._generated.workflows.models.workflow_process_rep import WorkflowProcessRep
from sasvi._generated.workflows.models.workflow_rep import WorkflowRep
from sasvi._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from sasvi.admin import ConfigDomain
from sasvi.admin.service import (
    AlertDispositionDocumentFieldRequirement,
    AlertDispositionOption,
    AlertDispositionRequirements,
    EntityTypeRecord,
    EntityTypesService,
    RelationshipTypeRecord,
    RelationshipTypesService,
)
from sasvi.alerts._dispositions import AlertDispositionResult, AlertScenarioDispositionInput
from sasvi.alerts._inputs import (
    ContributingObjectInput,
    ObjectRef,
    ScenarioFiredEventInput,
    _normalize_alerting_data,
    _normalize_contributing_object_inputs,
    _normalize_object_ref,
    _resolve_sfe_value_fields,
)
from sasvi.alerts._records import (
    _as_extended_scenario_fired_event,
    _collection_items,
    _normalize_sfe_value,
)
from sasvi.alerts._services import (
    AlertsService,
    _build_alert_filter_clauses,
    _combine_filter,
    _parse_alert_collection,
)
from sasvi.api import AlertsAPI, DatahubAPI, SandAPI, WorkflowsAPI
from sasvi.documents import DocumentCollection
from sasvi.errors import (
    AdminNotFoundError,
    AdminOperationError,
    AlertOperationError,
    DispositionPromptRequiredError,
    MalformedResponseError,
)
from sasvi.handles import RawBackedHandle, raw_get
from sasvi.reference_lists import ReferenceListsService
from sasvi.search import (
    F,
    PathResults,
    Q,
    Search,
    SearchResponseSnapshot,
    SearchResults,
    SearchVisualization,
    SelectionSpec,
)
from sasvi.search._responses import _normalize_path_collection
from sasvi.workflows import WorkflowDocumentRef, WorkflowOperationError, WorkflowsService

# --- The fakes reject a keyword the generated facade does not accept ----


def _check_kwargs(fake: object, operation: str, kwargs: Mapping[str, Any]) -> None:
    """Raise ``TypeError`` when ``kwargs`` carries a key the facade method lacks.

    Every fake took ``**kwargs`` and ignored what it did not read, so a
    service that renamed ``if_match``, dropped ``filter_`` or added a bogus
    parameter stayed green. The allowed set is read from the matching
    ``sasvi.api`` facade method, so the fakes track the generated bindings.
    """
    facade = type(fake)._facade  # type: ignore[attr-defined]
    method = getattr(facade, operation)
    allowed = {name for name in inspect.signature(method).parameters if name != "self"}
    unknown = sorted(set(kwargs) - allowed)
    if unknown:
        raise TypeError(
            f"{type(fake).__name__}.{operation}() got keyword(s) {unknown} that "
            f"{facade.__name__}.{operation}() does not accept; allowed: {sorted(allowed)}"
        )


class _FacadeFake:
    """Base for a fake that stands in for one ``sasvi.api`` facade."""

    _facade: ClassVar[type]
    calls: list[tuple[str, dict[str, Any]]]

    def _record(self, operation: str, kwargs: dict[str, Any]) -> None:
        _check_kwargs(self, operation, kwargs)
        self.calls.append((operation, kwargs))


class FakeAlertsAPI(_FacadeFake):
    _facade = AlertsAPI

    def __init__(self) -> None:
        self.alert_ids = ["alert-1", "alert-2", "alert-3"]
        self.alerting_event_ids = ["event-1", "event-2", "event-3"]
        self.created_alert_ids = ["alert-1", "alert-2"]
        self.include_alert_ids_in_create_response = False
        self.event_ready_after: dict[str, int] = {}
        self._event_lookup_counts: dict[str, int] = {}
        self._event_alert_ids: dict[str, str] = {}
        self._sfe_productivity_state: dict[str, dict[str, Any]] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get_alert(self, **kwargs: Any) -> AlertRep:
        self._record("get_alert", kwargs)
        alert_id = kwargs["alert_id"]
        score = int(alert_id.rsplit("-", 1)[-1]) * 10
        return AlertRep(
            alert_id=alert_id,
            disposition_note="Initial note",
            disposition_reason_code="INITIAL_REASON",
            disposition_time_stamp="2026-04-01T12:00:00Z",
            queue_id="queue-1",
            alert_status_id="status-open",
            current_score=score,
            alert_disposition_id="disp-2",
            alert_disposition_resolution_code="PRODUCTIVE",
            current_alerting_event_id="event-1",
            disposition_data_json=AlertRepDispositionDataJson.from_dict({
                "linkedObjectId": "investigation-1",
                "linkedObjectType": "investigation",
            }),
        )

    def get_alerts(self, **kwargs: Any) -> AlertRep:
        self._record("get_alerts", kwargs)
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", 10)
        payload = AlertRep(alert_id=self.alert_ids[0]) if self.alert_ids else AlertRep()
        payload.additional_properties["items"] = [
            {"alertId": alert_id} for alert_id in self.alert_ids[start : start + limit]
        ]
        # Without a server total the fake could only exercise the
        # page-size heuristic of ``list_all``, never the server-count branch.
        payload.additional_properties["count"] = len(self.alert_ids)
        return payload

    def create_perform_action(self, **kwargs: Any) -> dict[str, Any]:
        self._record("create_perform_action", kwargs)
        return {"status": "ok"}

    def get_dispositions_all(self, **kwargs: Any) -> list[dict[str, Any]]:
        self._record("get_dispositions_all", kwargs)
        return [
            {
                "alertDispositionId": "disp-1",
                "alertDispositionName": "Close",
                "alertDispositionResolutionCode": "NON_PRODUCTIVE",
                "scenarioProductivityCode": "NO",
                "promptForNoteFlag": False,
                "promptForReasonFlag": False,
            },
            {
                "alertDispositionId": "disp-2",
                "alertDispositionName": "Escalate",
                "alertDispositionResolutionCode": "PRODUCTIVE",
                "scenarioProductivityCode": "PROMPT",
                "promptForNoteFlag": True,
                "promptForReasonFlag": True,
            },
        ]

    def get_alert_disposition(self, **kwargs: Any) -> dict[str, Any]:
        self._record("get_alert_disposition", kwargs)
        disposition_id = kwargs["disposition_id"]
        for item in self.get_dispositions_all():
            if item["alertDispositionId"] == disposition_id:
                return item
        raise AssertionError(f"Unknown disposition id {disposition_id!r}")

    # `alert_dispositions.get` reads through the detailed operation.
    def get_alert_disposition_detailed(self, **kwargs: Any) -> Any:
        _check_kwargs(self, "get_alert_disposition_detailed", kwargs)
        return SimpleNamespace(
            parsed=self.get_alert_disposition(**kwargs), headers={}, status_code=200
        )

    def get_dispositions_for_alert(self, **kwargs: Any) -> Any:
        self._record("get_dispositions_for_alert", kwargs)
        payload = AlertRep(alert_id=kwargs["alert_id"])
        payload.additional_properties["items"] = self.get_dispositions_all()
        return payload

    def get_alert_disposition_request(self, **kwargs: Any) -> DispositionRequest:
        self._record("get_alert_disposition_request", kwargs)
        disposition = self.get_alert_disposition(disposition_id=kwargs["disposition_id"])
        request = DispositionRequest(
            version=1,
            disposition_id=kwargs["disposition_id"],
            prompt_for_note_flag=bool(disposition["promptForNoteFlag"]),
            prompt_for_reason_flag=bool(disposition["promptForReasonFlag"]),
            prompt_for_document=disposition["alertDispositionId"] == "disp-2",
            document_type_name="investigation",
            document_type_label="Investigation",
            document_template_name="new-investigation-page",
            prompt_for_scenario_fired=disposition["alertDispositionId"] == "disp-2",
            document_fields=(
                DispositionRequestDocumentFields.from_dict({
                    "investigation_name": "",
                    "investigation_domain": "",
                    "investigation_owner": "",
                })
                if disposition["alertDispositionId"] == "disp-2"
                else ALERTS_UNSET
            ),
            disposition_reason_reference_table_name=(
                "ALERT_REASON_CODES" if disposition["promptForReasonFlag"] else ALERTS_UNSET
            ),
            scenario_fired_events=(
                [
                    ExtendedScenarioFiredEventRep(
                        scenario_fired_event_id="sfe-1",
                        scenario_id="scenario-1",
                        scenario_name="Scenario 1",
                        scenario_fired_entity_type="Person",
                        scenario_fired_entity_id="person-1",
                        display_flag=True,
                    )
                ]
                if disposition["alertDispositionId"] == "disp-2"
                else ALERTS_UNSET
            ),
        )
        if disposition["alertDispositionId"] == "disp-2":
            request.additional_properties["documentValidation"] = {
                "investigation_name": {"fieldDataType": "STRING"},
                "investigation_domain": {
                    "fieldDataType": "REFERENCE_DATA",
                    "constrainingListName": "INVESTIGATION_DOMAIN",
                },
                "investigation_owner": {
                    "fieldDataType": "USER_GROUP",
                    "allowMultipleSelections": True,
                },
            }
        return request

    def get_alert_fields(self, **kwargs: Any) -> list[dict[str, Any]]:
        self._record("get_alert_fields", kwargs)
        return [{"name": "queue_id"}]

    def get_domain(self, **kwargs: Any) -> dict[str, Any]:
        self._record("get_domain", kwargs)
        return {
            "domainId": kwargs["domain_id"],
            "promptForSFEReasonCode": True,
            "dispositionReasonReferenceTableName": "SFE_REASON_CODES",
        }

    def create_alerting_events_from_flat_and_nested(
        self,
        **kwargs: Any,
    ) -> AlertingEventNestedCollectionRep:
        self._record("create_alerting_events_from_flat_and_nested", kwargs)
        event_inputs = getattr(kwargs["body"], "alerting_events", ALERTS_UNSET)
        requested_event_ids: list[str] = []
        if event_inputs is not ALERTS_UNSET:
            for index, item in enumerate(cast(list[Any], event_inputs), start=1):
                event_id = getattr(item, "alerting_event_id", ALERTS_UNSET)
                requested_event_ids.append(
                    cast(str, event_id)
                    if event_id is not ALERTS_UNSET and cast(str, event_id)
                    else f"ae-{index}"
                )
        items = [
            AlertingEventNestedRep(
                alert_id=alert_id if self.include_alert_ids_in_create_response else ALERTS_UNSET,
                alerting_event_id=(
                    requested_event_ids[index - 1]
                    if index - 1 < len(requested_event_ids)
                    else f"ae-{index}"
                ),
                actionable_entity_type="Person",
                actionable_entity_id=f"person-{index}",
                alert_origin_code="SCENARIO",
                alert_type_code="ALERT",
            )
            for index, alert_id in enumerate(self.created_alert_ids, start=1)
        ]
        for item, alert_id in zip(items, self.created_alert_ids, strict=True):
            if item.alerting_event_id is not ALERTS_UNSET:
                self._event_alert_ids[cast(str, item.alerting_event_id)] = alert_id
        return AlertingEventNestedCollectionRep(items=items)

    async def create_alerting_events_from_flat_and_nested_async(
        self,
        **kwargs: Any,
    ) -> AlertingEventNestedCollectionRep:
        self._record("create_alerting_events_from_flat_and_nested_async", kwargs)
        return self.create_alerting_events_from_flat_and_nested(**kwargs)

    def get_alerting_event(self, **kwargs: Any) -> AlertingEventNestedRep:
        self._record("get_alerting_event", kwargs)
        event_id = kwargs["event_id"]
        self._event_lookup_counts[event_id] = self._event_lookup_counts.get(event_id, 0) + 1
        ready_after = self.event_ready_after.get(event_id, 0)
        alert_id = self._event_alert_ids.get(event_id)
        resolved_alert_id: Any = "alert-1"
        if alert_id is not None:
            resolved_alert_id = (
                alert_id if self._event_lookup_counts[event_id] > ready_after else ALERTS_UNSET
            )
        sfe_state = self._sfe_productivity_state.get(
            "sfe-1",
            {
                "resolution_code": "PRODUCTIVE",
                "resolution_label": "Productive",
                "comment": "Initial review",
                "reason_code": "TRUE_POSITIVE",
                "reason_label": "True Positive",
                "productive_user_id": "sas",
                "productive_user_name": "sas",
                "productive_time_stamp": "2026-04-03T12:00:00Z",
            },
        )
        return AlertingEventNestedRep(
            domain_id="domain-1",
            alerting_event_id=event_id,
            alert_id=resolved_alert_id,
            actionable_entity_type="Person",
            actionable_entity_id="person-1",
            alert_origin_code="SCENARIO",
            alert_type_code="ALERT",
            scenario_fired_events=[
                ExtendedScenarioFiredEventRep(
                    alert_id=(
                        resolved_alert_id if resolved_alert_id is not ALERTS_UNSET else "alert-1"
                    ),
                    alerting_event_id=event_id,
                    scenario_fired_event_id="sfe-1",
                    scenario_name="Outbound Payments",
                    scenario_id="scenario-1",
                    scenario_fired_entity_type="Person",
                    scenario_fired_entity_id="person-1",
                    scenario_fired_entity_label="Alice",
                    score=97,
                    value_numeric=125000.5,
                    value_type="NUMERIC",
                    current_disposition_resolution_code=sfe_state["resolution_code"],
                    current_disposition_resolution_label=sfe_state["resolution_label"],
                    current_disposition_comment=sfe_state["comment"],
                    reason_code=sfe_state["reason_code"],
                    reason_label=sfe_state["reason_label"],
                    current_productive_user_id=sfe_state["productive_user_id"],
                    current_productive_user_name=sfe_state["productive_user_name"],
                    current_productive_time_stamp=sfe_state["productive_time_stamp"],
                )
            ],
        )

    def create_perform_simple_disposition_on_alert(self, **kwargs: Any) -> dict[str, Any]:
        self._record("create_perform_simple_disposition_on_alert", kwargs)
        return {"status": "ok"}

    def create_perform_dispositions(self, **kwargs: Any) -> DispositionResponseCollectionRep:
        self._record("create_perform_dispositions", kwargs)
        body = kwargs["body"]
        disposition_id = kwargs["disposition_id"]
        note = cast(str | None, raw_get(body, "disposition_note", "dispositionNote"))
        reason_code = cast(
            str | None,
            raw_get(body, "disposition_reason_code", "dispositionReasonCode"),
        )
        resolution_code = "PRODUCTIVE" if disposition_id == "disp-2" else "NON_PRODUCTIVE"
        queue_id = "queue-2" if disposition_id == "disp-2" else "queue-1"
        linked_type = "investigation" if disposition_id == "disp-2" else "alert"
        linked_id = "linked-46" if disposition_id == "disp-2" else "alert-1"
        alert_id = cast(
            str,
            raw_get(body, "alerts", default=[{"alertId": "alert-1"}])[0].alert_id
            if hasattr(raw_get(body, "alerts", default=[None])[0], "alert_id")
            else raw_get(
                raw_get(body, "alerts", default=[{"alertId": "alert-1"}])[0],
                "alert_id",
                "alertId",
                default="alert-1",
            ),
        )
        alert = AlertRep(
            alert_id=alert_id,
            disposition_note=note if note is not None else ALERTS_UNSET,
            disposition_reason_code=reason_code if reason_code is not None else ALERTS_UNSET,
            disposition_time_stamp="2026-04-04T02:26:31.107Z",
            queue_id=queue_id,
            alert_status_id="ACTIVE",
            current_score=20,
            alert_disposition_id=disposition_id,
            alert_disposition_resolution_code=resolution_code,
            alert_productive_flag=disposition_id == "disp-2",
            current_alerting_event_id="event-1",
            disposition_data_json={
                "linkedObjectId": linked_id,
                "linkedObjectType": linked_type,
            },
        )
        return DispositionResponseCollectionRep(
            version=2,
            count=1,
            items=[
                DispositionResponseRep(
                    success=True,
                    alert_changed=True,
                    alert_id=alert_id,
                    alert=alert,
                    message=(
                        f'The disposition with the ID "{disposition_id}" was '
                        f'successfully applied to the alert with the ID "{alert_id}".'
                    ),
                )
            ],
        )

    async def get_alert_async(self, **kwargs: Any) -> AlertRep:
        self._record("get_alert_async", kwargs)
        return self.get_alert(**kwargs)

    # Async twins of the disposition, domain and rating reads above, for the
    # native async disposition and scenario-fired-event paths.
    async def get_dispositions_for_alert_async(self, **kwargs: Any) -> Any:
        self._record("get_dispositions_for_alert_async", kwargs)
        return self.get_dispositions_for_alert(**kwargs)

    async def get_alert_disposition_request_async(self, **kwargs: Any) -> DispositionRequest:
        self._record("get_alert_disposition_request_async", kwargs)
        return self.get_alert_disposition_request(**kwargs)

    async def create_perform_dispositions_async(
        self, **kwargs: Any
    ) -> DispositionResponseCollectionRep:
        self._record("create_perform_dispositions_async", kwargs)
        return self.create_perform_dispositions(**kwargs)

    async def get_domain_async(self, **kwargs: Any) -> dict[str, Any]:
        self._record("get_domain_async", kwargs)
        return self.get_domain(**kwargs)

    async def create_perform_action_async(self, **kwargs: Any) -> dict[str, Any]:
        self._record("create_perform_action_async", kwargs)
        return self.create_perform_action(**kwargs)

    async def get_extended_scenario_fired_events_async(
        self, **kwargs: Any
    ) -> ExtendedScenarioFiredEventCollectionRep:
        self._record("get_extended_scenario_fired_events_async", kwargs)
        return self.get_extended_scenario_fired_events(**kwargs)

    async def create_scenario_fired_event_dispositions_async(self, **kwargs: Any) -> Any:
        self._record("create_scenario_fired_event_dispositions_async", kwargs)
        return self.create_scenario_fired_event_dispositions(**kwargs)

    def get_extended_scenario_fired_events(
        self, **kwargs: Any
    ) -> ExtendedScenarioFiredEventCollectionRep:
        self._record("get_extended_scenario_fired_events", kwargs)
        return ExtendedScenarioFiredEventCollectionRep(
            items=[
                ExtendedScenarioFiredEventRep(
                    alert_id=kwargs["alert_id"],
                    scenario_fired_event_id="sfe-1",
                    scenario_name="Outbound Payments",
                    scenario_id="scenario-1",
                    scenario_fired_entity_type="Person",
                    scenario_fired_entity_id="person-1",
                    scenario_fired_entity_label="Alice",
                    score=97,
                    value_numeric=125000.5,
                    value_type="NUMERIC",
                    current_disposition_resolution_code="PRODUCTIVE",
                    current_disposition_resolution_label="Productive",
                    current_disposition_comment="Initial review",
                    reason_code="TRUE_POSITIVE",
                    reason_label="True Positive",
                    current_productive_user_id="sas",
                    current_productive_user_name="sas",
                    current_productive_time_stamp="2026-04-03T12:00:00Z",
                )
            ]
        )

    def get_all_scenario_dispositions(self, **kwargs: Any) -> Any:
        self._record("get_all_scenario_dispositions", kwargs)
        payload = AlertRep(alert_id="alert-1")
        payload.additional_properties["items"] = [
            {
                "scenarioId": "scenario-1",
                "scenarioName": "Outbound Payments",
                "dispositionId": "scenario-disp-1",
                "dispositionDefinitionId": "definition-1",
                "dispositionResolution": "PRODUCTIVE",
                "displayOrder": 1,
            },
            {
                "scenarioId": "scenario-1",
                "scenarioName": "Outbound Payments",
                "dispositionId": "scenario-disp-2",
                "dispositionDefinitionId": "definition-2",
                "dispositionResolution": "NON_PRODUCTIVE",
                "displayOrder": 2,
            },
        ]
        return payload

    def create_scenario_fired_event_dispositions(
        self, **kwargs: Any
    ) -> ScenarioFiredEventDispositionCollectionRep:
        self._record("create_scenario_fired_event_dispositions", kwargs)
        body = cast(ScenarioFiredEventDispositionCollectionRep, kwargs["body"])
        items = cast(list[ScenarioFiredEventDispositionRep], body.items)
        item = items[0]
        sfe_id = cast(str, item.scenario_fired_event_id)
        resolution_code = cast(str, item.resolution_code)
        reason_code = cast(str, item.reason_code) if item.reason_code is not ALERTS_UNSET else None
        resolution_label = {
            "PRODUCTIVE": "Productive",
            "NON_PRODUCTIVE": "Non-Productive",
        }.get(resolution_code, resolution_code.title())
        self._sfe_productivity_state[sfe_id] = {
            "resolution_code": resolution_code,
            "resolution_label": resolution_label,
            "comment": cast(str | None, item.resolution_comment)
            if item.resolution_comment is not ALERTS_UNSET
            else None,
            "reason_code": reason_code,
            "reason_label": "True Positive" if reason_code == "TRUE_POSITIVE" else None,
            "productive_user_id": "sas",
            "productive_user_name": "sas",
            "productive_time_stamp": "2026-04-03T13:00:00Z",
        }
        return ScenarioFiredEventDispositionCollectionRep(
            items=[
                ScenarioFiredEventDispositionRep(
                    scenario_fired_event_id=sfe_id,
                    resolution_code=resolution_code,
                    reason_code=reason_code if reason_code is not None else ALERTS_UNSET,
                    resolution_comment=item.resolution_comment,
                )
            ]
        )

    def create_scenario_fired_event_bulk_dispositions(
        self, **kwargs: Any
    ) -> ScenarioFiredEventDispositionCollectionRep:
        self._record("create_scenario_fired_event_bulk_dispositions", kwargs)
        return self.create_scenario_fired_event_dispositions(**kwargs)

    def get_contributing_objects(self, **kwargs: Any) -> Any:
        self._record("get_contributing_objects", kwargs)
        return type(
            "ContributingCollection",
            (),
            {
                "items": [
                    EnrichedDocument(object_type_name="Person", id="person-1"),
                    EnrichedDocument(object_type_name="Account", id="account-1"),
                ]
            },
        )()

    async def get_contributing_objects_async(self, **kwargs: Any) -> Any:
        self._record("get_contributing_objects_async", kwargs)
        return self.get_contributing_objects(**kwargs)

    # -- alert-service audit trail, versions, scorecards, scores, events ------

    #: camelCase collection rows exactly as ``GET /alerts/{id}/history/actions``
    #: serves them; the spec types the body as one ``DetailedHistoryAction``,
    #: so the rows land in ``additional_properties["items"]``.
    _HISTORY_ROWS: list[dict[str, Any]] = [
        {
            "alertActionSk": 11,
            "actionType": "SFE_RATING_ACTION",
            "action": "Rated a scenario-fired event",
            "objectType": "Alert",
            "objectId": "alert-1",
            "objectVersion": "2",
            "createdBy": "sas",
            "createdAt": "2026-04-03T12:00:00Z",
            "version": 1,
            "items": [
                {
                    "type": "tableItem",
                    "action": "Scenario-fired event settings",
                    "headings": ["Object Type", "Object", "New Productivity Rating"],
                    "rows": [
                        [
                            {"type": "STRING", "value": "Person"},
                            {"type": "STRING", "value": "Alice"},
                            {"type": "STRING", "value": "Productive"},
                        ]
                    ],
                }
            ],
        },
        {
            "alertActionSk": 10,
            "actionType": "CHECKOUT",
            "action": "Checked out the alert",
            "objectType": "Alert",
            "objectId": "alert-1",
            "objectVersion": "1",
            "createdBy": "sas",
            "createdAt": "2026-04-01T12:00:00Z",
            "version": 1,
        },
    ]

    def get_base_summarized_history_actions(self, **kwargs: Any) -> DetailedHistoryAction:
        self._record("get_base_summarized_history_actions", kwargs)
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", 10)
        action_type = kwargs.get("action_type")
        rows = self._HISTORY_ROWS
        if isinstance(action_type, str):
            rows = [row for row in rows if row["actionType"] == action_type]
        return DetailedHistoryAction.from_dict({
            "name": "actions",
            "accept": "application/vnd.sas.investigate.action",
            "count": len(rows),
            "items": rows[start : start + limit],
        })

    async def get_base_summarized_history_actions_async(
        self, **kwargs: Any
    ) -> DetailedHistoryAction:
        self._record("get_base_summarized_history_actions_async", kwargs)
        return self.get_base_summarized_history_actions(**kwargs)

    def get_detailed_history_action(self, **kwargs: Any) -> DetailedHistoryAction | AlertsError2:
        self._record("get_detailed_history_action", kwargs)
        action_sk = kwargs["alert_action_sk"]
        row = next((row for row in self._HISTORY_ROWS if row["alertActionSk"] == action_sk), None)
        if action_sk == 999 or row is None:
            return AlertsError2(http_status_code=404, version=2, message="No such action")
        # The by-key endpoint answers in the schema's own field names.
        return DetailedHistoryAction.from_dict({
            "alertActionSk": action_sk,
            "type": {"name": row["actionType"], "label": row["action"]},
            "objectTypeLabel": row["objectType"],
            "objectId": row["objectId"],
            "objectVersion": int(row["objectVersion"]),
            "user": row["createdBy"],
            "timestamp": row["createdAt"],
            "details": list(row.get("items", [])),
        })

    async def get_detailed_history_action_async(
        self, **kwargs: Any
    ) -> DetailedHistoryAction | AlertsError2:
        self._record("get_detailed_history_action_async", kwargs)
        return self.get_detailed_history_action(**kwargs)

    def get_base_history_action_types(self, **kwargs: Any) -> HistoryActionTypeCollectionRep:
        self._record("get_base_history_action_types", kwargs)
        return HistoryActionTypeCollectionRep.from_dict({
            "items": [
                {"name": "CHECKOUT", "label": "Checked out"},
                {"name": "SFE_RATING_ACTION", "label": "Rated a scenario-fired event"},
            ]
        })

    async def get_base_history_action_types_async(
        self, **kwargs: Any
    ) -> HistoryActionTypeCollectionRep:
        self._record("get_base_history_action_types_async", kwargs)
        return self.get_base_history_action_types(**kwargs)

    def get_alert_version_summaries(self, **kwargs: Any) -> AlertVersionSummaryCollectionRep:
        self._record("get_alert_version_summaries", kwargs)
        alert_id = kwargs["alert_id"]
        return AlertVersionSummaryCollectionRep.from_dict({
            "items": [
                {
                    "alertId": alert_id,
                    "alertVersion": 1,
                    "versionStatusId": "status-open",
                    "versionCreationTimeStamp": "2026-04-01T12:00:00Z",
                    "versionDispositionId": "disp-2",
                    "versionDispositionResolutionCode": "PRODUCTIVE",
                    "versionScore": 10,
                    "versionLastUpdateTimeStamp": "2026-04-02T12:00:00Z",
                },
                {
                    "alertId": alert_id,
                    "alertVersion": 2,
                    "versionStatusId": "status-closed",
                    "versionCreationTimeStamp": "2026-04-03T12:00:00Z",
                    "versionScore": 20,
                    "versionLastUpdateTimeStamp": "2026-04-03T12:00:00Z",
                },
            ]
        })

    async def get_alert_version_summaries_async(
        self, **kwargs: Any
    ) -> AlertVersionSummaryCollectionRep:
        self._record("get_alert_version_summaries_async", kwargs)
        return self.get_alert_version_summaries(**kwargs)

    def _scorecard(self) -> ScoreCardRep:
        return ScoreCardRep.from_dict({
            "score": 97,
            "scoreRangeLow": 0,
            "scoreRangeHigh": 100,
            "scoreDescription": "High",
            "entityScenarios": [
                {
                    "entityId": "person-1",
                    "entityLabel": "Alice",
                    "entityType": "Person",
                    "scenarios": [
                        {
                            "scenarioFiredEventId": "sfe-1",
                            "scenarioId": "scenario-1",
                            "scenarioName": "Outbound Payments",
                            "scenarioFiredEntityType": "Person",
                            "scenarioFiredEntityId": "person-1",
                            "scenarioFiredEntityLabel": "Alice",
                            "score": 97,
                            "valueNumeric": 125000.5,
                            "valueType": "NUMERIC",
                        }
                    ],
                }
            ],
        })

    def get_score_card_new_for_alert(self, **kwargs: Any) -> ScoreCardRep:
        self._record("get_score_card_new_for_alert", kwargs)
        return self._scorecard()

    async def get_score_card_new_for_alert_async(self, **kwargs: Any) -> ScoreCardRep:
        self._record("get_score_card_new_for_alert_async", kwargs)
        return self._scorecard()

    def get_score_card(self, **kwargs: Any) -> ScoreCardRep:
        self._record("get_score_card", kwargs)
        return self._scorecard()

    async def get_score_card_async(self, **kwargs: Any) -> ScoreCardRep:
        self._record("get_score_card_async", kwargs)
        return self._scorecard()

    def get_scores(self, **kwargs: Any) -> ScoreCollectionRep:
        self._record("get_scores", kwargs)
        return ScoreCollectionRep.from_dict({
            "items": [
                {
                    "scoreId": "score-1",
                    "alertingEventId": kwargs["event_id"],
                    "score": 97,
                    "scenarioFiredEventIds": ["sfe-1"],
                    "suppressedScenarioFiredEventIds": ["sfe-9"],
                    "scoreCalculatedFlag": True,
                    "creationTimeStamp": "2026-04-01T12:00:00Z",
                    "createdBy": "sas",
                }
            ]
        })

    async def get_scores_async(self, **kwargs: Any) -> ScoreCollectionRep:
        self._record("get_scores_async", kwargs)
        return self.get_scores(**kwargs)

    def get_extended_scenario_fired_event(self, **kwargs: Any) -> ScenarioFiredEventFlatRep:
        self._record("get_extended_scenario_fired_event", kwargs)
        return ScenarioFiredEventFlatRep.from_dict({
            "scenarioFiredEventId": kwargs["sfe_id"],
            "alertingEventId": "event-1",
            "scenarioId": "scenario-1",
            "scenarioName": "Outbound Payments",
            "scenarioDescription": "Large outbound payments",
            "scenarioOriginCode": "DEFAULT",
            "score": 97,
            "minimumScore": 0,
            "maximumScore": 100,
            "weight": 1,
            "messageTemplateText": "Paid {amount}",
            "messageValuesJson": {"amount": "125000.5"},
            "recommendedQueueId": "queue-1",
            "displayFlag": True,
            "replicateFlag": True,
            "scenarioFiredEntityType": "Person",
            "scenarioFiredEntityId": "person-1",
            "scenarioFiredEntityLabel": "Alice",
            "valueNumeric": 125000.5,
            "valueType": "NUMERIC",
            "contributingObjects": [
                {"contributingObjectType": "Account", "contributingObjectId": "account-1"}
            ],
            "creationTimeStamp": "2026-04-01T12:00:00Z",
            "createdBy": "sas",
        })

    async def get_extended_scenario_fired_event_async(
        self, **kwargs: Any
    ) -> ScenarioFiredEventFlatRep:
        self._record("get_extended_scenario_fired_event_async", kwargs)
        return self.get_extended_scenario_fired_event(**kwargs)

    def get_replicated_objects(self, **kwargs: Any) -> AlertsEnrichedDocumentCollectionRep:
        self._record("get_replicated_objects", kwargs)
        return AlertsEnrichedDocumentCollectionRep.from_dict({
            "items": [
                {"objectTypeName": "Person", "id": "person-1"},
                {"objectTypeName": "Account", "id": "account-1"},
            ]
        })

    async def get_replicated_objects_async(
        self, **kwargs: Any
    ) -> AlertsEnrichedDocumentCollectionRep:
        self._record("get_replicated_objects_async", kwargs)
        return self.get_replicated_objects(**kwargs)

    def _alerting_event_payload(self, event_id: str) -> dict[str, Any]:
        return {
            "alertingEventId": event_id,
            "alertId": "alert-1",
            "domainId": "domain-1",
            "actionableEntityType": "Person",
            "actionableEntityId": "person-1",
            "actionableEntityLabel": "Alice",
            "score": 97,
            "alertOriginCode": "SCENARIO",
            "alertTypeCode": "ALERT",
            "scenarioFiredEvents": [
                {
                    "alertId": "alert-1",
                    "alertingEventId": event_id,
                    "scenarioFiredEventId": "sfe-1",
                    "scenarioId": "scenario-1",
                    "scenarioName": "Outbound Payments",
                    "scenarioFiredEntityType": "Person",
                    "scenarioFiredEntityId": "person-1",
                    "score": 97,
                }
            ],
        }

    def get_alerting_events(self, **kwargs: Any) -> AlertingEventCollectionRep:
        self._record("get_alerting_events", kwargs)
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", 10)
        event_ids = self.alerting_event_ids[start : start + limit]
        return AlertingEventCollectionRep.from_dict({
            "count": len(self.alerting_event_ids),
            "items": [self._alerting_event_payload(event_id) for event_id in event_ids],
        })

    async def get_alerting_events_async(self, **kwargs: Any) -> AlertingEventCollectionRep:
        self._record("get_alerting_events_async", kwargs)
        return self.get_alerting_events(**kwargs)

    async def get_alerting_event_async(self, **kwargs: Any) -> AlertingEventNestedRep:
        self._record("get_alerting_event_async", kwargs)
        return self.get_alerting_event(**kwargs)


class _GeneratedClientStub:
    def __init__(self) -> None:
        self.raise_on_unexpected_status = True


class _DummyHandle(RawBackedHandle):
    def __init__(self, raw: Any) -> None:
        self._raw = raw


class FakeAlertDocumentsAPI(_FacadeFake):
    _facade = DatahubAPI

    def __init__(self, *, missing_alert_ids: set[str] | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.missing_alert_ids = missing_alert_ids or set()
        self.documents: dict[tuple[str, str], EnrichedDocument] = {}
        self.locked_documents: set[tuple[str, str]] = set()
        self.reference_lists: dict[str, ReferenceList] = {
            "SFE_REASON_CODES": ReferenceList(
                name="SFE_REASON_CODES",
                archived=False,
                max_code_length=32,
                alphabetical_sort=False,
                id=1,
                label="SFE Reason Codes",
                items=[
                    ReferenceListItem(
                        code="TRUE_POSITIVE",
                        archived=False,
                        display_index=0,
                        label="True Positive",
                    ),
                    ReferenceListItem(
                        code="FALSE_POSITIVE",
                        archived=False,
                        display_index=1,
                        label="False Positive",
                    ),
                ],
            ),
            "ALERT_REASON_CODES": ReferenceList(
                name="ALERT_REASON_CODES",
                archived=False,
                max_code_length=32,
                alphabetical_sort=False,
                id=2,
                label="Alert Reason Codes",
                items=[
                    ReferenceListItem(
                        code="REVIEWED",
                        archived=False,
                        display_index=0,
                        label="Reviewed",
                    ),
                    ReferenceListItem(
                        code="ESCALATED",
                        archived=False,
                        display_index=1,
                        label="Escalated",
                    ),
                ],
            ),
            "INVESTIGATION_DOMAIN": ReferenceList(
                name="INVESTIGATION_DOMAIN",
                archived=False,
                max_code_length=32,
                alphabetical_sort=False,
                id=3,
                label="Investigation Domain",
                items=[
                    ReferenceListItem(
                        code="PROCURETOPAY",
                        archived=False,
                        display_index=0,
                        label="Procure to Pay",
                    ),
                    ReferenceListItem(
                        code="TRAVEL",
                        archived=False,
                        display_index=1,
                        label="Travel",
                    ),
                ],
            ),
        }

    def get_document(self, **kwargs: Any) -> EnrichedDocument | SasError:
        self._record("get_document", kwargs)
        if kwargs["document_id"] in self.missing_alert_ids:
            return SasError(http_status_code=404, message="missing")
        return self._snapshot(kwargs["entity_type_name"], kwargs["document_id"])

    def _snapshot(self, entity_type_name: str, document_id: str) -> EnrichedDocument:
        key = (entity_type_name, document_id)
        snapshot = self.documents.get(key)
        if snapshot is None:
            field_values = DocumentFieldValues()
            if entity_type_name == "alerts":
                field_values.additional_properties = {
                    "title": "Alert title",
                    "domain_id": "domain-1",
                }
            else:
                field_values.additional_properties = {"label": document_id}
            snapshot = EnrichedDocument(
                object_type_name=entity_type_name,
                id=document_id,
                field_values=field_values,
            )
            self.documents[key] = snapshot
        return snapshot

    def patch_document(self, **kwargs: Any) -> EnrichedDocument:
        self._record("patch_document", kwargs)
        # C3a-12: the fake must see the precondition the SDK sends, or a
        # regression that drops If-Match passes every test driven through it.
        assert kwargs["if_match"] == '"alert-etag"', kwargs.get("if_match")
        snapshot = cast(
            EnrichedDocument,
            self.get_document(
                entity_type_name=kwargs["entity_type_name"], document_id=kwargs["document_id"]
            ),
        )
        field_values = cast(DocumentFieldValues, snapshot.field_values)
        for operation in kwargs["body"]:
            field_name = str(operation.path).split("/")[-1]
            field_values.additional_properties[field_name] = operation.value
        return snapshot

    def create_document_lock(self, **kwargs: Any) -> None:
        self._record("create_document_lock", kwargs)
        return None

    def delete_document_lock(self, **kwargs: Any) -> None:
        self._record("delete_document_lock", kwargs)
        return None

    def headers_for_document_detailed(self, **kwargs: Any) -> Any:
        self._record("headers_for_document_detailed", kwargs)
        return type(
            "HeadersResponse", (), {"headers": {"ETag": '"alert-etag"'}, "status_code": 200}
        )()

    def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
        self._record("get_stored_object_by_name", kwargs)
        name = kwargs["name"]
        if name == "alerts":
            fields = [
                EntityTypeField(name="title", data_type="STRING"),
                EntityTypeField(name="domain_id", data_type="STRING"),
            ]
        else:
            fields = [EntityTypeField(name="label", data_type="STRING")]
        return EntityType(name=name, type_="MANAGED", fields=fields)

    def get_all_stored_objects(self, **kwargs: Any) -> list[EntityType]:
        self._record("get_all_stored_objects", kwargs)
        return [
            EntityType(
                name="alerts",
                type_="MANAGED",
                fields=[
                    EntityTypeField(name="title", data_type="STRING"),
                    EntityTypeField(name="domain_id", data_type="STRING"),
                ],
            )
        ]

    def get_reference_list_or_lists(self, **kwargs: Any) -> ReferenceList | SasError:
        self._record("get_reference_list_or_lists", kwargs)
        name = kwargs.get("name")
        if not isinstance(name, str):
            return SasError(http_status_code=400, message="name required")
        snapshot = self.reference_lists.get(name)
        if snapshot is None:
            return SasError(http_status_code=404, message="missing")
        return snapshot

    def get_reference_list_or_lists_detailed(self, **kwargs: Any) -> Any:
        # The reference-list layer requires the detailed binding.
        return detailed_response(self.get_reference_list_or_lists(**kwargs))

    async def get_reference_list_or_lists_detailed_async(self, **kwargs: Any) -> Any:
        return detailed_response(self.get_reference_list_or_lists(**kwargs))

    def get_is_document_locked(self, **kwargs: Any) -> bool:
        self._record("get_is_document_locked", kwargs)
        key = (kwargs["type_"], kwargs["id"])
        return key in self.locked_documents

    async def get_document_async(self, **kwargs: Any) -> EnrichedDocument | SasError:
        self._record("get_document_async", kwargs)
        return self.get_document(**kwargs)

    def _documents_by_id(self, entity_type_name: str, body: Any) -> SimpleNamespace:
        found = [
            self._snapshot(entity_type_name, document_id)
            for document_id in body.document_ids
            if document_id not in self.missing_alert_ids
        ]
        start, limit = body.start or 0, body.limit or len(found)
        return SimpleNamespace(items=found[start : start + limit], count=len(found))

    def get_filtered_document_collection(self, **kwargs: Any) -> SimpleNamespace:
        self._record("get_filtered_document_collection", kwargs)
        return self._documents_by_id(kwargs["entity_type_name"], kwargs["body"])

    async def get_filtered_document_collection_async(self, **kwargs: Any) -> SimpleNamespace:
        self._record("get_filtered_document_collection_async", kwargs)
        return self._documents_by_id(kwargs["entity_type_name"], kwargs["body"])

    async def patch_document_async(self, **kwargs: Any) -> EnrichedDocument:
        self._record("patch_document_async", kwargs)
        return self.patch_document(**kwargs)

    async def create_document_lock_async(self, **kwargs: Any) -> None:
        self._record("create_document_lock_async", kwargs)
        return None

    async def delete_document_lock_async(self, **kwargs: Any) -> None:
        self._record("delete_document_lock_async", kwargs)
        return None

    async def headers_for_document_detailed_async(self, **kwargs: Any) -> Any:
        self._record("headers_for_document_detailed_async", kwargs)
        return self.headers_for_document_detailed(**kwargs)


def detailed_response(parsed: Any, *, etag: str | None = '"fake-etag"') -> DatahubResponse[Any]:
    """Wrap a fake's parsed body the way a generated ``_detailed`` binding does."""
    headers: dict[str, str] = {} if etag is None else {"ETag": etag}
    return DatahubResponse(status_code=HTTPStatus.OK, content=b"", headers=headers, parsed=parsed)


class FakeReferenceListsAPI(_FacadeFake):
    _facade = DatahubAPI

    def __init__(self) -> None:
        self.snapshot = ReferenceList(
            name="Priority",
            archived=False,
            max_code_length=10,
            alphabetical_sort=True,
            id=1,
            label="Priority",
            items=[ReferenceListItem(code="HIGH", archived=False, display_index=0, label="High")],
        )
        self.reference_lists = {
            "Priority": self.snapshot,
            "ALERT_REASON_CODES": ReferenceList(
                name="ALERT_REASON_CODES",
                archived=False,
                max_code_length=32,
                alphabetical_sort=True,
                id=2,
                label="Alert Reasons",
                items=[
                    ReferenceListItem(
                        code="REVIEWED",
                        archived=False,
                        display_index=0,
                        label="Reviewed",
                    ),
                    ReferenceListItem(
                        code="ESCALATED",
                        archived=False,
                        display_index=1,
                        label="Escalated",
                    ),
                ],
            ),
            "INVESTIGATION_DOMAIN": ReferenceList(
                name="INVESTIGATION_DOMAIN",
                archived=False,
                max_code_length=32,
                alphabetical_sort=True,
                id=3,
                label="Investigation Domain",
                items=[
                    ReferenceListItem(
                        code="PROCURETOPAY",
                        archived=False,
                        display_index=0,
                        label="Procure to Pay",
                    ),
                    ReferenceListItem(
                        code="TRAVEL",
                        archived=False,
                        display_index=1,
                        label="Travel",
                    ),
                ],
            ),
        }
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get_reference_list_or_lists(self, **kwargs: Any) -> Any:
        self._record("get_reference_list_or_lists", kwargs)
        if kwargs.get("name"):
            name = kwargs["name"]
            if self.snapshot.name == name:
                return self.snapshot
            return self.reference_lists.get(name)
        extra_snapshot = 0 if self.snapshot.name in self.reference_lists else 1
        return ReferenceListSummaryCollection(
            name="referenceLists",
            count=len(self.reference_lists) + extra_snapshot,
            items=[
                ReferenceListSummary(name=name, label=cast(str, snapshot.label))
                for name, snapshot in self.reference_lists.items()
            ]
            + (
                []
                if self.snapshot.name in self.reference_lists
                else [
                    ReferenceListSummary(
                        name=self.snapshot.name,
                        label=cast(str, self.snapshot.label),
                    )
                ]
            ),
        )

    def get_reference_list_or_lists_detailed(self, **kwargs: Any) -> Any:
        # The reference-list layer requires the detailed binding. The
        # plain method stays the single place a test overrides.
        return detailed_response(self.get_reference_list_or_lists(**kwargs))

    def create_reference_list(self, **kwargs: Any) -> ReferenceList:
        self._record("create_reference_list", kwargs)
        self.snapshot = kwargs["body"]
        self.snapshot.id = 1
        self.reference_lists[self.snapshot.name] = self.snapshot
        return self.snapshot

    def create_reference_list_detailed(self, **kwargs: Any) -> Any:
        return detailed_response(self.create_reference_list(**kwargs))

    def update_reference_list(self, **kwargs: Any) -> ReferenceList:
        self._record("update_reference_list", kwargs)
        self.snapshot = kwargs["body"]
        self.reference_lists[self.snapshot.name] = self.snapshot
        return self.snapshot


class FakeHierarchicalConfigDatahubAPI(FakeReferenceListsAPI):
    def __init__(self) -> None:
        super().__init__()
        self.entity_types = [
            EntityType.from_dict({
                "name": "investigation",
                "type": "MANAGED",
                "fields": [
                    {
                        "name": "region",
                        "label": "Region",
                        "dataType": "STRING",
                        "logicalDataType": "REFERENCE_DATA",
                        "constrainingListName": "Geo",
                    },
                    {
                        "name": "country",
                        "label": "Country",
                        "dataType": "STRING",
                        "logicalDataType": "REFERENCE_DATA",
                        "constrainingListName": "Geo",
                        "cascadingReferenceDataFilterByField": "region",
                    },
                    {
                        "name": "state",
                        "label": "State",
                        "dataType": "STRING",
                        "logicalDataType": "REFERENCE_DATA",
                        "constrainingListName": "Geo",
                        "cascadingReferenceDataFilterByCode": "USA",
                    },
                ],
            })
        ]

    def get_all_stored_objects(self, *, exclude_unauthorized: bool = False) -> list[EntityType]:
        self.calls.append((
            "get_all_stored_objects",
            {"exclude_unauthorized": exclude_unauthorized},
        ))
        return self.entity_types

    def get_stored_object_by_name(self, *, name: str, exclude_unauthorized: bool = False) -> Any:
        self.calls.append((
            "get_stored_object_by_name",
            {"name": name, "exclude_unauthorized": exclude_unauthorized},
        ))
        for entity_type in self.entity_types:
            if entity_type.name == name:
                return entity_type
        return None


class FakeDispositionConfigDatahubAPI(FakeReferenceListsAPI):
    def __init__(self) -> None:
        super().__init__()
        self.entity_types = [
            EntityType.from_dict({
                "name": "investigation",
                "type": "MANAGED",
                "fields": [
                    {
                        "name": "investigation_name",
                        "label": "Investigation Name",
                        "dataType": "STRING",
                        "required": True,
                    },
                    {
                        "name": "investigation_domain",
                        "label": "Investigation Domain",
                        "dataType": "STRING",
                        "logicalDataType": "REFERENCE_DATA",
                        "constrainingListName": "INVESTIGATION_DOMAIN",
                        "required": True,
                    },
                    {
                        "name": "investigation_owner",
                        "label": "Owner",
                        "dataType": "STRING",
                        "logicalDataType": "USER_GROUP",
                        "allowMultipleSelections": True,
                        "required": True,
                    },
                    {
                        "name": "investigation_summary",
                        "label": "Summary",
                        "dataType": "STRING",
                        "required": False,
                    },
                ],
            })
        ]

    def get_all_stored_objects(self, *, exclude_unauthorized: bool = False) -> list[EntityType]:
        self.calls.append((
            "get_all_stored_objects",
            {"exclude_unauthorized": exclude_unauthorized},
        ))
        return self.entity_types

    def get_stored_object_by_name(self, *, name: str, exclude_unauthorized: bool = False) -> Any:
        self.calls.append((
            "get_stored_object_by_name",
            {"name": name, "exclude_unauthorized": exclude_unauthorized},
        ))
        for entity_type in self.entity_types:
            if entity_type.name == name:
                return entity_type
        return None


class FakeChildDocumentsAPI(_FacadeFake):
    _facade = DatahubAPI

    def __init__(self, *, child_type_mode: Literal["MANAGED", "SOURCE"] = "MANAGED") -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.attachment_contents: dict[str, bytes | Any] = {}
        self.child_attachments: dict[tuple[str, str], list[AttachmentFile]] = {}
        self.child_attachment_contents: dict[tuple[str, str], dict[str, bytes | Any]] = {}
        investigation = EntityType(
            name="investigation",
            type_="MANAGED",
            fields=[EntityTypeField(name="title", data_type="STRING")],
        )
        investigation.additional_properties = {
            "fileCategories": [
                {
                    "name": "evidence",
                    "label": "Evidence",
                    "required": True,
                    "allowMultiple": False,
                },
            ]
        }
        participant = EntityType(
            name="participant",
            type_=child_type_mode,
            parent_name="investigation",
            fields=[
                EntityTypeField(name="name", data_type="STRING"),
                EntityTypeField(name="role", data_type="STRING"),
            ],
        )
        participant.additional_properties = {
            "fileCategories": [
                {
                    "name": "profile_photo",
                    "label": "Profile Photo",
                    "required": False,
                    "allowMultiple": True,
                },
            ]
        }
        note = EntityType(
            name="note",
            type_="MANAGED",
            parent_name="investigation",
            fields=[EntityTypeField(name="title", data_type="STRING")],
        )
        self.entity_types = [investigation, participant, note]
        self.parent_snapshot = EnrichedDocument(
            object_type_name="investigation",
            id="investigation-1",
            field_values=DocumentFieldValues(),
        )
        cast(DocumentFieldValues, self.parent_snapshot.field_values).additional_properties = {
            "title": "Investigation",
            "participant": [
                {
                    "objectTypeName": "participant",
                    "id": "participant-1",
                    "fieldValues": {"name": "Alice", "role": "Subject"},
                }
            ],
            "note": [],
        }

    def get_document(self, **kwargs: Any) -> EnrichedDocument:
        self._record("get_document", kwargs)
        return self.parent_snapshot

    def get_related_documents(self, **kwargs: Any) -> Any:
        self._record("get_related_documents", kwargs)
        child_type = kwargs["relationship_type_name"]
        items = [
            PlainDocument.from_dict(item)
            for item in cast(
                DocumentFieldValues,
                self.parent_snapshot.field_values,
            ).additional_properties.get(child_type, [])
        ]
        return type("ChildCollection", (), {"items": items})()

    def update_internal_document(self, **kwargs: Any) -> EnrichedDocument:
        self._record("update_internal_document", kwargs)
        self.parent_snapshot = kwargs["body"]
        field_values = cast(DocumentFieldValues, self.parent_snapshot.field_values)
        participants = field_values.additional_properties.get("participant", [])
        if isinstance(participants, list):
            next_index = 2
            for child in participants:
                if not isinstance(child, dict) or "id" in child:
                    continue
                child["id"] = f"participant-{next_index}"
                next_index += 1
        return self.parent_snapshot

    def patch_document(self, **kwargs: Any) -> EnrichedDocument:
        self._record("patch_document", kwargs)
        # C3a-12: see FakeAlertDocumentsAPI.patch_document.
        assert kwargs["if_match"] == '"investigation-etag"', kwargs.get("if_match")
        field_values = cast(DocumentFieldValues, self.parent_snapshot.field_values)
        for operation in kwargs["body"]:
            path = str(operation.path)
            if path.endswith("/-") and "/fieldValues/" in path:
                field_name = path.split("/fieldValues/", 1)[1].rsplit("/", 1)[0]
                items = list(field_values.additional_properties.get(field_name, []))
                created = dict(cast(dict[str, Any], operation.value))
                if "id" not in created:
                    created["id"] = f"{field_name}-{len(items) + 1}"
                file_operations = created.pop("fileOperations", [])
                items.append(created)
                field_values.additional_properties[field_name] = items
                child_id = cast(str, created["id"])
                for file_operation in file_operations:
                    if not isinstance(file_operation, dict):
                        continue
                    body = file_operation.get("body")
                    if not isinstance(body, dict):
                        continue
                    attachment = AttachmentFile.from_dict(body)
                    key = (field_name, child_id)
                    self.child_attachments.setdefault(key, []).append(attachment)
                    file_id = str(getattr(attachment, "id", ""))
                    if file_id:
                        self.child_attachment_contents.setdefault(key, {})[file_id] = (
                            self.attachment_contents.get(file_id, b"")
                        )
                continue
            field_name = path.split("/")[-1]
            field_values.additional_properties[field_name] = operation.value
        return self.parent_snapshot

    def create_document_lock(self, **kwargs: Any) -> None:
        self._record("create_document_lock", kwargs)
        return None

    def delete_document_lock(self, **kwargs: Any) -> None:
        self._record("delete_document_lock", kwargs)
        return None

    def headers_for_document_detailed(self, **kwargs: Any) -> Any:
        self._record("headers_for_document_detailed", kwargs)
        return type(
            "HeadersResponse", (), {"headers": {"ETag": '"investigation-etag"'}, "status_code": 200}
        )()

    def get_all_stored_objects(self, *, exclude_unauthorized: bool = False) -> list[EntityType]:
        self.calls.append((
            "get_all_stored_objects",
            {"exclude_unauthorized": exclude_unauthorized},
        ))
        return self.entity_types

    def get_stored_object_by_name(self, *, name: str, exclude_unauthorized: bool = False) -> Any:
        self.calls.append((
            "get_stored_object_by_name",
            {"name": name, "exclude_unauthorized": exclude_unauthorized},
        ))
        for entity_type in self.entity_types:
            if entity_type.name == name:
                return entity_type
        return None

    def get_version_history_summary_document(self, **kwargs: Any) -> VersionSummaryCollection:
        self._record("get_version_history_summary_document", kwargs)
        return VersionSummaryCollection(items=[VersionSummary(id="investigation-1", version="3")])

    async def get_version_history_summary_document_async(
        self, **kwargs: Any
    ) -> VersionSummaryCollection:
        self._record("get_version_history_summary_document_async", kwargs)
        return self.get_version_history_summary_document(**kwargs)

    def get_version_history_summary_child_document(
        self,
        **kwargs: Any,
    ) -> ChildVersionSummaryCollection:
        self._record("get_version_history_summary_child_document", kwargs)
        return ChildVersionSummaryCollection(
            items=[
                ChildVersionSummary(
                    id="participant-1",
                    version="2",
                    parent_version=kwargs["version"],
                    type_name=kwargs["child_doc_type"],
                ),
                ChildVersionSummary(
                    id="participant-2",
                    version="1",
                    parent_version=kwargs["version"],
                    type_name=kwargs["child_doc_type"],
                ),
            ]
        )

    async def get_version_history_summary_child_document_async(
        self, **kwargs: Any
    ) -> ChildVersionSummaryCollection:
        self._record("get_version_history_summary_child_document_async", kwargs)
        return self.get_version_history_summary_child_document(**kwargs)

    def get_version_history_child_document(self, **kwargs: Any) -> ChildVersion | SasError:
        self._record("get_version_history_child_document", kwargs)
        if kwargs["version"] == "999":
            return SasError(http_status_code=404, message="missing")
        return ChildVersion.from_dict({
            "typeName": kwargs["child_doc_type"],
            "id": kwargs["child_doc_id"],
            "version": "2",
            "parentTypeName": kwargs["object_type_name"],
            "parentId": kwargs["document_id"],
            "parentVersion": kwargs["version"],
            "operation": "update",
            "values": [
                {
                    "name": "role",
                    "label": "Role",
                    "value": "Witness",
                    "previousVersionValue": "Subject",
                    "valueChanged": True,
                },
                {"name": "name", "label": "Name", "value": "Alice", "valueChanged": False},
            ],
        })

    async def get_version_history_child_document_async(
        self, **kwargs: Any
    ) -> ChildVersion | SasError:
        self._record("get_version_history_child_document_async", kwargs)
        return self.get_version_history_child_document(**kwargs)

    def get_version_additional_history_child_document(self, **kwargs: Any) -> HistoryinfoCollection:
        self._record("get_version_additional_history_child_document", kwargs)
        return HistoryinfoCollection.from_dict({
            "items": [
                {
                    "historyInfoId": 7,
                    "itemRefId": "sheet-1",
                    "itemType": "NOTESHEET",
                    "itemLabel": "Notes",
                    "operation": "create",
                    "ownerType": kwargs["child_doc_type"],
                    "ownerId": kwargs["child_doc_id"],
                    "ownerVersion": kwargs["version"],
                }
            ],
            "count": 1,
        })

    async def get_version_additional_history_child_document_async(
        self, **kwargs: Any
    ) -> HistoryinfoCollection:
        self._record("get_version_additional_history_child_document_async", kwargs)
        return self.get_version_additional_history_child_document(**kwargs)

    def get_child_document_field_value_history(self, **kwargs: Any) -> FieldValue:
        self._record("get_child_document_field_value_history", kwargs)
        field_value = FieldValue(field_name=kwargs["field_name"])
        field_value.additional_properties["raw"] = "historic-value"
        return field_value

    async def get_child_document_field_value_history_async(self, **kwargs: Any) -> FieldValue:
        self._record("get_child_document_field_value_history_async", kwargs)
        return self.get_child_document_field_value_history(**kwargs)

    def get_child_document_files(self, **kwargs: Any) -> Any:
        self._record("get_child_document_files", kwargs)
        key = (kwargs["child_doc_type"], kwargs["child_doc_id"])
        return type(
            "ChildFileCollection", (), {"items": list(self.child_attachments.get(key, []))}
        )()

    def get_file_associated_with_child_object(self, **kwargs: Any) -> bytes | SasError:
        self._record("get_file_associated_with_child_object", kwargs)
        key = (kwargs["child_doc_type"], kwargs["child_doc_id"])
        file_id = kwargs["file_id"]
        return self.child_attachment_contents.get(key, {}).get(
            file_id,
            SasError(http_status_code=404, message="missing"),
        )


class FakeWorkflowsAPI(_FacadeFake):
    _facade = WorkflowsAPI

    def __init__(self) -> None:
        self.snapshot = WorkflowTaskRep(
            id="task-1",
            name="Review",
            assignee="analyst",
            process_instance_id="process-1",
            entity_name="person",
            entity_instance_id="person-1",
            workflow_name="person_verification_workflow",
        )
        self.calls: list[tuple[str, dict[str, Any]]] = []
        # Build every workflow-shaped response from the generated snake_case
        # models via ``from_dict`` (fed the camelCase wire payload the server
        # sends). This exercises the production ``raw_get`` snake_case attribute
        # branch used by the real bindings — a hand-rolled camelCase dict/object
        # would only ever hit the camelCase *fallback* leg and never pin the
        # attribute-access behavior the SDK relies on against live tenants.
        self.definition = WorkflowRep.from_dict({
            "id": "wf-1",
            "name": "investigation_workflow",
            "label": "Investigation Workflow",
            "entityLabel": "Investigation",
            "entityName": "investigation",
            "enabled": True,
            "userDefinedProcessVariables": [
                {
                    "id": "var-1",
                    "name": "WF_OWNER",
                    "label": "Owner",
                    "type": "USER_GROUP",
                }
            ],
        })
        self.definitions = [self.definition]
        # Detail view returned by ``get_workflow``: carries the server-only
        # decorations (links, resourceStrings) and the ``lastUpdatedAt`` the
        # definitions service derives its If-Unmodified-Since header from.
        self.definition_detail = WorkflowRep.from_dict({
            "id": "wf-1",
            "name": "investigation_workflow",
            "label": "Investigation Workflow",
            "description": "Review investigations",
            "entityLabel": "Investigation",
            "entityName": "investigation",
            "entityId": 7,
            "enabled": True,
            "useForAutoStart": False,
            "startOnNewEntityInstance": False,
            "version": 1,
            "workflowVersion": 3,
            "createdAt": "2026-02-01T09:00:00Z",
            "createdBy": "designer",
            "lastUpdatedAt": "2026-03-01T10:00:00Z",
            "lastUpdatedBy": "designer",
            "entityDefinedProcessVariables": ["investigation_status"],
            "userDefinedProcessVariables": [
                {"id": "var-1", "name": "WF_OWNER", "label": "Owner", "type": "USER_GROUP"}
            ],
            "links": [{"rel": "self", "href": "/workflows/wf-1"}],
            "resourceStrings": {"label": "Investigation Workflow"},
        })
        self.revisions = [
            WorkflowRep.from_dict({
                "id": "wf-1",
                "name": "investigation_workflow",
                "entityName": "investigation",
                "workflowVersion": 3,
            }),
            WorkflowRep.from_dict({
                "id": "wf-1-rev2",
                "name": "investigation_workflow",
                "entityName": "investigation",
                "workflowVersion": 2,
            }),
            WorkflowRep.from_dict({
                "id": "wf-other",
                "name": "other_workflow",
                "entityName": "person",
                "workflowVersion": 1,
            }),
        ]
        self.started_process = WorkflowProcessRep.from_dict({
            "id": "process-3",
            "workflowName": "investigation_workflow",
            "workflowDefinitionId": "wf-1",
            "workflowVersion": 3,
            "entityName": "investigation",
            "entityInstanceId": "inv-1",
            "startedAt": "2026-03-21T10:00:00Z",
            "startedBy": "analyst",
            "state": "RUNNING",
            "isSuspended": False,
        })
        self.active_process = WorkflowProcessRep.from_dict({
            "id": "process-1",
            "workflowName": "person_verification_workflow",
            "workflowDefinitionId": "wf-1",
            "workflowVersion": 2,
            "entityName": "person",
            "entityInstanceId": "person-1",
            "entityInstanceLabel": "Marilyn Jackson",
            "startedAt": "2026-03-20T10:00:00Z",
            "startedBy": "analyst",
            "state": "RUNNING",
            "isSuspended": False,
        })
        self.active_processes = [self.active_process]
        self.completed_process = WorkflowProcessRep.from_dict({
            "id": "process-2",
            "workflowName": "person_verification_workflow",
            "workflowDefinitionId": "wf-1",
            "workflowVersion": 2,
            "entityName": "person",
            "entityInstanceId": "person-2",
            "entityInstanceLabel": "Alex Smith",
            "startedAt": "2026-03-10T10:00:00Z",
            "completedAt": "2026-03-11T11:00:00Z",
            "startedBy": "manager",
            "state": "COMPLETE",
            "isSuspended": False,
        })
        self.processes = [self.active_process, self.completed_process]
        self.tasks = [self.snapshot]
        self.history_items = [
            HistoricalWorkflowTaskRep.from_dict({
                "id": "history-1",
                "processInstanceId": "process-2",
                "name": "Review",
                "action": "approve",
                "startedAt": "2026-03-10T10:00:00Z",
                "completedAt": "2026-03-10T10:30:00Z",
                "assignee": "reviewer",
                "entityInstanceId": "person-2",
                "entityInstanceLabel": "Alex Smith",
                "entityName": "person",
                "workflowName": "person_verification_workflow",
                "workflowDefinitionId": "wf-1",
                "workflowVersion": 2,
            }),
            HistoricalWorkflowTaskRep.from_dict({
                "id": "history-2",
                "processInstanceId": "process-2",
                "name": "Approve",
                "action": "complete",
                "startedAt": "2026-03-11T10:00:00Z",
                "completedAt": "2026-03-11T11:00:00Z",
                "assignee": "manager",
                "entityInstanceId": "person-2",
                "entityInstanceLabel": "Alex Smith",
                "entityName": "person",
                "workflowName": "person_verification_workflow",
                "workflowDefinitionId": "wf-1",
                "workflowVersion": 2,
            }),
            HistoricalWorkflowTaskRep.from_dict({
                "id": "history-cancelled",
                "processInstanceId": "process-cancelled",
                "name": "Cancel",
                "action": "cancel",
                "startedAt": "2026-03-12T10:00:00Z",
                "completedAt": "2026-03-12T10:15:00Z",
                "assignee": "manager",
                "entityInstanceId": "person-3",
                "entityName": "person",
                "workflowName": "person_verification_workflow",
            }),
        ]

    def get_workflows(self, **kwargs: Any) -> Any:
        self._record("get_workflows", kwargs)
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", len(self.definitions))
        return type(
            "Collection",
            (),
            {"items": self.definitions[start : start + limit], "count": len(self.definitions)},
        )()

    def get_active_workflow_processes(self, **kwargs: Any) -> Any:
        self._record("get_active_workflow_processes", kwargs)
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", len(self.active_processes))
        return type(
            "Collection",
            (),
            {
                "items": self.active_processes[start : start + limit],
                "count": len(self.active_processes),
            },
        )()

    def get_workflow_processes(self, **kwargs: Any) -> Any:
        self._record("get_workflow_processes", kwargs)
        processes = list(self.processes)
        filter_ = kwargs.get("filter_")
        if isinstance(filter_, str):
            # The one filter the service sends: eq(state,'<STATE>').
            state = filter_.split("'")[1]
            processes = [item for item in processes if raw_get(item, "state") == state]
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", len(processes))
        return type(
            "Collection",
            (),
            {"items": processes[start : start + limit], "count": len(processes)},
        )()

    def get_workflow_process(self, **kwargs: Any) -> Any:
        self._record("get_workflow_process", kwargs)
        process_id = kwargs["process_id"]
        if process_id == "process-1":
            return self.active_process
        if process_id == "process-2":
            return self.completed_process
        return WorkflowError2(http_status_code=404, version=2, message="missing process")

    def get_workflow_processes_history(self, **kwargs: Any) -> Any:
        self._record("get_workflow_processes_history", kwargs)
        items = list(self.history_items)
        filter_ = kwargs.get("filter_")
        if isinstance(filter_, str) and "processInstanceId" in filter_:
            process_id = filter_.split("'")[1]
            items = [
                item
                for item in items
                if raw_get(item, "processInstanceId", "process_instance_id") == process_id
            ]
        if kwargs.get("remove_cancelled_processes"):
            items = [
                item
                for item in items
                if raw_get(item, "processInstanceId", "process_instance_id") != "process-cancelled"
            ]
        return type("Collection", (), {"items": items})()

    def get_workflow_tasks(self, **kwargs: Any) -> Any:
        self._record("get_workflow_tasks", kwargs)
        items = list(self.tasks)
        filter_ = kwargs.get("filter_")
        if isinstance(filter_, str) and "processInstanceId" in filter_:
            process_id = filter_.split("'")[1]
            items = [item for item in items if item.process_instance_id == process_id]
        if isinstance(filter_, str) and "entityName" in filter_ and "entityInstanceId" in filter_:
            parts = filter_.split("'")
            entity_name = parts[1] if len(parts) > 1 else None
            entity_instance_id = parts[3] if len(parts) > 3 else None
            items = [
                item
                for item in items
                if raw_get(item, "entityName", "entity_name") == entity_name
                and item.entity_instance_id == entity_instance_id
            ]
        if kwargs.get("include_only_workable_tasks") is True and kwargs.get("filter_"):
            items = []
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", len(items))
        total = len(items)
        items = items[start : start + limit]
        return type("Collection", (), {"items": items, "count": total})()

    def get_workflow_task(self, **kwargs: Any) -> object:
        self._record("get_workflow_task", kwargs)
        return self.snapshot

    def claim_workflow_tasks_selected(self, **kwargs: Any) -> object:
        _check_kwargs(self, "claim_workflow_tasks_selected", kwargs)
        if isinstance(kwargs.get("body"), SelectionRep):
            self._record_selection("claim_workflow_tasks_selected", kwargs)
        else:
            self._record("claim_workflow_tasks_selected", kwargs)
        self.snapshot.assignee = kwargs["assignee"]
        return None

    def update_claim_workflow_task(self, **kwargs: Any) -> object:
        self._record("update_claim_workflow_task", kwargs)
        body = kwargs.get("body")
        if isinstance(body, WorkflowTaskRep):
            self.snapshot.assignee = body.assignee
        return None

    def update_claim_released_workflow_task(self, **kwargs: Any) -> object:
        self._record("update_claim_released_workflow_task", kwargs)
        self.snapshot.assignee = None
        return None

    def update_claim_released_by_administrator_workflow_task(self, **kwargs: Any) -> object:
        self._record("update_claim_released_by_administrator_workflow_task", kwargs)
        self.snapshot.assignee = None
        return None

    def update_complete_workflow_task(self, **kwargs: Any) -> object:
        self._record("update_complete_workflow_task", kwargs)
        return None

    def start_workflow_process(self, **kwargs: Any) -> Any:
        self._record("start_workflow_process", kwargs)
        return type("Collection", (), {"items": [self.started_process]})()

    def start_workflow_process_by_name(self, **kwargs: Any) -> dict[str, Any]:
        self._record("start_workflow_process_by_name", kwargs)
        return self.active_process

    def delete_workflow_process(self, **kwargs: Any) -> object:
        self._record("delete_workflow_process", kwargs)
        return None

    # -- workflow definitions ------------------------------------------------

    def get_workflow(self, **kwargs: Any) -> Any:
        self._record("get_workflow", kwargs)
        if kwargs["workflow_id"] == "wf-1":
            return self.definition_detail
        return WorkflowError2(http_status_code=404, version=2, message="missing workflow")

    def update_workflow(self, **kwargs: Any) -> Any:
        self._record("update_workflow", kwargs)
        if kwargs["workflow_id"] != "wf-1":
            return WorkflowError2(http_status_code=404, version=2, message="missing workflow")
        body = kwargs["body"]
        sent = body.to_dict() if isinstance(body, WorkflowRep) else dict(body)
        # Like the service: the stored definition with the sent fields applied,
        # answered as a new version.
        payload = {**self.definition_detail.to_dict(), **sent}
        payload["workflowVersion"] = int(payload.get("workflowVersion") or 0) + 1
        return WorkflowRep.from_dict(payload)

    def delete_workflow(self, **kwargs: Any) -> Any:
        self._record("delete_workflow", kwargs)
        if kwargs["workflow_id"] != "wf-1":
            return WorkflowError2(http_status_code=404, version=2, message="missing workflow")
        return None

    def get_workflow_revisions(self, **kwargs: Any) -> Any:
        self._record("get_workflow_revisions", kwargs)
        items = list(self.revisions)
        filter_ = kwargs.get("filter_")
        if isinstance(filter_, str) and "eq(name," in filter_:
            name = filter_.split("eq(name,'", 1)[1].split("'", 1)[0]
            items = [item for item in items if item.name == name]
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", len(items))
        return type(
            "Collection", (), {"items": items[start : start + limit], "count": len(items)}
        )()

    def get_workflow_revision(self, **kwargs: Any) -> Any:
        self._record("get_workflow_revision", kwargs)
        for item in self.revisions:
            if item.id == kwargs["workflow_id"]:
                return item
        return WorkflowError2(http_status_code=404, version=2, message="missing revision")

    # -- process control -----------------------------------------------------

    def update_suspend_workflow_process(self, **kwargs: Any) -> Any:
        self._record("update_suspend_workflow_process", kwargs)
        if kwargs["process_id"] != "process-1":
            return WorkflowError2(http_status_code=404, version=2, message="missing process")
        self.active_process.is_suspended = True
        return None

    def update_resume_workflow_process(self, **kwargs: Any) -> Any:
        self._record("update_resume_workflow_process", kwargs)
        if kwargs["process_id"] != "process-1":
            return WorkflowError2(http_status_code=404, version=2, message="missing process")
        self.active_process.is_suspended = False
        return None

    def _record_selection(self, op: str, kwargs: dict[str, Any]) -> None:
        _check_kwargs(self, op, kwargs)
        body = kwargs["body"]
        assert isinstance(body, SelectionRep)
        recorded = dict(kwargs)
        recorded["resources"] = list(body.resources)  # type: ignore[arg-type]
        self.calls.append((op, recorded))

    def suspend_workflow_processes_selected(self, **kwargs: Any) -> object:
        _check_kwargs(self, "suspend_workflow_processes_selected", kwargs)
        self._record_selection("suspend_workflow_processes_selected", kwargs)
        return None

    def resume_workflow_processes_selected(self, **kwargs: Any) -> object:
        _check_kwargs(self, "resume_workflow_processes_selected", kwargs)
        self._record_selection("resume_workflow_processes_selected", kwargs)
        return None

    def delete_workflow_processes_selected(self, **kwargs: Any) -> object:
        _check_kwargs(self, "delete_workflow_processes_selected", kwargs)
        self._record_selection("delete_workflow_processes_selected", kwargs)
        return None

    def claim_released_workflow_tasks_selected(self, **kwargs: Any) -> object:
        _check_kwargs(self, "claim_released_workflow_tasks_selected", kwargs)
        self._record_selection("claim_released_workflow_tasks_selected", kwargs)
        return None

    def claim_released_workflow_tasks_by_administrator_selected(self, **kwargs: Any) -> object:
        _check_kwargs(self, "claim_released_workflow_tasks_by_administrator_selected", kwargs)
        self._record_selection("claim_released_workflow_tasks_by_administrator_selected", kwargs)
        return None


class FakeSandAPI(_FacadeFake):
    _facade = SandAPI

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def search(self, **kwargs: Any) -> SearchResponse:
        self._record("search", kwargs)
        assert isinstance(kwargs["body"], SearchRequest)
        # The fake sees the wire form, so a body that cannot be JSON-encoded fails here.
        json.dumps(kwargs["body"].to_dict())
        visualizations = kwargs["body"].visualizations
        assert visualizations is not None and visualizations is not SAND_UNSET
        visualizations_map = cast(Any, visualizations).additional_properties
        responses: list[dict[str, Any]] = []
        for visualization_request in visualizations_map.values():
            if hasattr(visualization_request, "to_dict"):
                request_type = visualization_request.to_dict()["type"]
            else:
                request_type = cast(dict[str, Any], visualization_request)["type"]
            if request_type == "summary":
                responses.append({
                    "type": "summary",
                    "hitCount": 2,
                    "results": [
                        {
                            "id": "alert-1",
                            "type": "alerts",
                            "label": "Alert 1",
                            "fields": [{"fieldName": "status", "value": "OPEN"}],
                        },
                        {
                            "id": "person-1",
                            "type": "Person",
                            "label": "Alice",
                            "fields": [{"fieldName": "status", "value": "ACTIVE"}],
                        },
                    ],
                })
                continue
            if request_type == "table":
                responses.append({
                    "type": "table",
                    "hitCount": 1,
                    "columnHeadings": [
                        {"field": "status", "label": "Status", "type": "text"},
                        {"field": "score", "label": "Score", "type": "integer"},
                    ],
                    "data": [
                        {
                            "id": "person-1",
                            "type": "Person",
                            "label": "Alice",
                            "status": "ACTIVE",
                            "score": 99,
                        }
                    ],
                })
                continue
            if request_type == "hits":
                responses.append({
                    "type": "hits",
                    "hitCount": 3,
                    "hitsPerType": [
                        {"type": "alerts", "typeLabel": "Alerts", "hitCount": 1},
                        {"type": "Person", "typeLabel": "Person", "hitCount": 2},
                    ],
                })
                continue
            if request_type == "facets":
                responses.append({
                    "type": "facets",
                    "mode": "filter",
                    "types": ["Person"],
                    "facets": [],
                })
                continue
            raise AssertionError(f"Unexpected visualization request type: {request_type}")
        return SearchResponse.from_dict({"visualizations": responses})

    def graph_search(self, **kwargs: Any) -> Graph:
        self._record("graph_search", kwargs)
        return Graph.from_dict({"vertices": [], "edges": []})

    def graph_traversal(self, **kwargs: Any) -> Graph:
        self._record("graph_traversal", kwargs)
        return Graph.from_dict({"vertices": [], "edges": []})

    def paths_search(self, **kwargs: Any) -> PathCollection:
        self._record("paths_search", kwargs)
        return PathCollection.from_dict({"items": [], "count": 0})

    def related_objects_search(self, **kwargs: Any) -> PathCollection:
        self._record("related_objects_search", kwargs)
        return PathCollection.from_dict({"items": [], "count": 0})

    def highlight(self, **kwargs: Any) -> Highlighting:
        self._record("highlight", kwargs)
        return Highlighting.from_dict({
            "type": kwargs["body"].type_,
            "id": kwargs["body"].id,
            "fieldHighlighting": {"name": ["<em>Alice</em>"]},
        })


class FakeDocumentsCapability:
    def get(self, *, entity_type_name: str, document_id: str) -> str:
        return f"{entity_type_name}:{document_id}"


class FakeAlertsCapability:
    def get(self, *, alert_id: str) -> str:
        return f"alerts:{alert_id}"


def _assert_disposition_result(
    result: AlertDispositionResult,
    *,
    disposition_id: str,
    resolution_code: str,
    reason_code: str | None = None,
    note: str | None = None,
) -> None:
    assert isinstance(result, AlertDispositionResult)
    assert result.success is True
    assert result.alert_changed is True
    assert result.disposition_id == disposition_id
    assert result.resolution_code == resolution_code
    assert result.reason_code == reason_code
    assert result.note == note
    assert result.alert.alert_disposition_id == disposition_id
    assert result.alert.alert_disposition_resolution_code == resolution_code


def test_alerts_service_returns_specialized_document_and_actions() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    assert alert.fields["title"] == "Alert title"
    assert alert.label == "Alert title"
    assert alert.disposition_note == "Initial note"
    assert alert.disposition_reason_code == "INITIAL_REASON"
    assert alert.disposition_time_stamp == "2026-04-01T12:00:00Z"
    assert alert.linked_object_id == "investigation-1"
    assert alert.linked_object_type == "investigation"
    assert alert.perform_action(action_type="CHECKOUT") == {"status": "ok"}
    close_result = alert.disposition(disposition_id="disp-1")
    _assert_disposition_result(
        close_result,
        disposition_id="disp-1",
        resolution_code="NON_PRODUCTIVE",
    )
    escalate_result = alert.disposition(
        disposition_id="PRODUCTIVE",
        note="Escalating",
        reason_code="REVIEWED",
        document_fields={"investigation_name": "Escalation"},
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-1",
                resolution_code="INDETERMINATE",
            )
        ],
    )
    _assert_disposition_result(
        escalate_result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalating",
    )
    non_productive_result = alert.disposition(resolution_code="NON_PRODUCTIVE")
    _assert_disposition_result(
        non_productive_result,
        disposition_id="disp-1",
        resolution_code="NON_PRODUCTIVE",
    )
    disposition_request_calls = [
        kwargs for name, kwargs in alerts_api.calls if name == "get_alert_disposition_request"
    ]
    assert disposition_request_calls == [
        {"disposition_id": "disp-1", "alert_id": "alert-1"},
        {"disposition_id": "disp-2", "alert_id": "alert-1"},
        {"disposition_id": "disp-1", "alert_id": "alert-1"},
    ]
    disposition_calls = [
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    ]
    assert [call["body"].disposition_id for call in disposition_calls] == [
        "disp-1",
        "disp-2",
        "disp-1",
    ]
    assert [
        call["body"].additional_properties["alertDispositionName"] for call in disposition_calls
    ] == ["Close", "Escalate", "Close"]
    assert all(
        call["body"].additional_properties["relationshipsLabelsNames"] == {}
        for call in disposition_calls
    )


def test_alert_disposition_uses_explicit_body_without_fetching_request_template() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(disposition_id="disp-1", disposition_note="Reviewed")

    result = alert.disposition(disposition_id="disp-1", body=body)

    _assert_disposition_result(
        result,
        disposition_id="disp-1",
        resolution_code="NON_PRODUCTIVE",
        note="Reviewed",
    )
    assert all(name != "get_alert_disposition_request" for name, _ in alerts_api.calls)
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    assert disposition_call["body"] is body


def test_alert_disposition_returns_typed_result_wrapper() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    result = alert.disposition(
        disposition_id="disp-2",
        note="Escalating",
        reason_code="REVIEWED",
        document_fields={"investigation_name": "Example"},
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-1",
                resolution_code="INDETERMINATE",
            )
        ],
    )

    assert isinstance(result, AlertDispositionResult)
    assert result.success is True
    assert result.message is not None
    assert result.alert is alert
    assert result.alert_id == "alert-1"
    assert result.disposition_id == "disp-2"
    assert result.resolution_code == "PRODUCTIVE"
    assert result.reason_code == "REVIEWED"
    assert result.note == "Escalating"
    assert result.linked_object_id == "linked-46"
    assert result.linked_object_type == "investigation"
    assert result.to_dict()["alert"]["alert_disposition_id"] == "disp-2"


def test_alert_disposition_requires_prompted_inputs() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")

    # One DispositionPromptRequiredError lists every missing keyword.
    with pytest.raises(DispositionPromptRequiredError) as first:
        alert.disposition(disposition_id="disp-2")
    assert first.value.disposition_id == "disp-2"
    assert first.value.missing[:2] == ("note", "reason_code")

    with pytest.raises(DispositionPromptRequiredError) as second:
        alert.disposition(disposition_id="disp-2", note="Escalating")
    assert "note" not in second.value.missing
    assert "reason_code" in second.value.missing


def test_alert_disposition_async_raises_the_typed_prompt_error() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None

    with pytest.raises(DispositionPromptRequiredError) as excinfo:
        asyncio.run(alert.disposition_async(disposition_id="disp-2"))
    assert excinfo.value.missing[:2] == ("note", "reason_code")
    # A prompt error is also a validation error and an alert error.
    assert isinstance(excinfo.value, AlertOperationError)


def test_alert_disposition_requires_document_fields_and_sfe_inputs_when_prompted() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    prompted_request = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                scenario_id="scenario-1",
                scenario_name="Scenario 1",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-1",
                current_disposition_resolution_code="INDETERMINATE",
                current_disposition_comment="existing comment",
            )
        ],
    )

    with pytest.raises(DispositionPromptRequiredError, match="requires document_fields"):
        alert.disposition(
            disposition_id="disp-2",
            body=prompted_request,
            note="Escalate",
            reason_code="REVIEWED",
        )

    result = alert.disposition(
        disposition_id="disp-2",
        body=prompted_request,
        note="Escalate",
        reason_code="REVIEWED",
        document_fields={"investigation_name": "Test Investigation"},
    )

    _assert_disposition_result(
        result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalate",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    payload = disposition_call["body"].to_dict()
    assert payload["documentFields"]["investigation_name"] == "Test Investigation"
    assert payload["scenarioFiredEventDispositions"] == [
        {
            "scenarioFiredEventId": "sfe-1",
            "resolutionCode": "INDETERMINATE",
            "resolutionComment": "existing comment",
        }
    ]


def test_alert_disposition_accepts_explicit_sfe_disposition_inputs() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                scenario_id="scenario-1",
                scenario_name="Scenario 1",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-1",
            ),
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-2",
                scenario_id="scenario-2",
                scenario_name="Scenario 2",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-2",
            ),
        ],
    )

    result = alert.disposition(
        disposition_id="disp-2",
        body=body,
        note="Escalate",
        reason_code="REVIEWED",
        document_fields={"investigation_name": "Test Investigation"},
        scenario_fired_event_dispositions=[
            ("sfe-1", "INDETERMINATE", "comment 1"),
            {
                "scenarioFiredEventId": "sfe-2",
                "resolutionCode": "PRODUCTIVE",
                "reasonCode": "GOOD",
            },
        ],
    )

    _assert_disposition_result(
        result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalate",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    payload = disposition_call["body"].to_dict()
    assert payload["newDocument"] is True
    assert payload["scenarioFiredEvents"][0]["currentDispositionResolutionCode"] == "INDETERMINATE"
    assert payload["scenarioFiredEvents"][0]["currentDispositionComment"] == "comment 1"
    assert payload["scenarioFiredEventDispositions"] == [
        {
            "scenarioFiredEventId": "sfe-1",
            "resolutionCode": "INDETERMINATE",
            "resolutionComment": "comment 1",
        },
        {
            "scenarioFiredEventId": "sfe-2",
            "resolutionCode": "PRODUCTIVE",
            "reasonCode": "GOOD",
        },
    ]


def test_alert_disposition_requires_all_prompted_sfe_inputs() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                scenario_id="scenario-1",
                scenario_name="Scenario 1",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-1",
            ),
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-2",
                scenario_id="scenario-2",
                scenario_name="Scenario 2",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-2",
            ),
        ],
    )

    with pytest.raises(DispositionPromptRequiredError, match="scenario fired events sfe-2"):
        alert.disposition(
            disposition_id="disp-2",
            body=body,
            note="Escalate",
            reason_code="REVIEWED",
            document_fields={"investigation_name": "Test Investigation"},
            scenario_fired_event_dispositions=[
                AlertScenarioDispositionInput(
                    scenario_fired_event="sfe-1",
                    resolution_code="INDETERMINATE",
                )
            ],
        )


def test_alert_disposition_ignores_hidden_sfe_inputs() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-visible",
                scenario_id="scenario-1",
                scenario_name="Visible Scenario",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-1",
                display_flag=True,
            ),
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-hidden",
                scenario_id="network_for_alert",
                scenario_name="network_for_alert",
                scenario_fired_entity_type="Network",
                scenario_fired_entity_id="network-1",
                display_flag=False,
            ),
        ],
    )

    result = alert.disposition(
        disposition_id="disp-2",
        body=body,
        note="Escalate",
        reason_code="REVIEWED",
        document_fields={"investigation_name": "Test Investigation"},
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-visible",
                resolution_code="INDETERMINATE",
            ),
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-hidden",
                resolution_code="INDETERMINATE",
            ),
        ],
    )

    _assert_disposition_result(
        result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalate",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    payload = disposition_call["body"].to_dict()
    assert [item["scenarioFiredEventId"] for item in payload["scenarioFiredEventDispositions"]] == [
        "sfe-visible"
    ]
    assert [item["scenarioFiredEventId"] for item in payload["scenarioFiredEvents"]] == [
        "sfe-visible"
    ]


def test_alert_disposition_serializes_document_fields_with_python_values() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
    )
    body.additional_properties["documentValidation"] = {
        "investigation_owner": {
            "fieldDataType": "USER_GROUP",
            "allowMultipleSelections": True,
        },
        "investigation_domain": {
            "fieldDataType": "REFERENCE_DATA",
            "constrainingListName": "investigation_domain",
        },
    }

    result = alert.disposition(
        disposition_id="disp-2",
        body=body,
        note="Escalate",
        reason_code="REVIEWED",
        document_fields={
            "investigation_owner": [UserRef("sas"), GroupRef("reviewers")],
            "investigation_domain": {"code": "PROCURETOPAY"},
        },
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-1",
                resolution_code="INDETERMINATE",
                comment="comment 1",
            )
        ],
    )

    _assert_disposition_result(
        result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalate",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    payload = disposition_call["body"].to_dict()
    assert payload["documentFields"]["investigation_owner"] == (
        '[{"id":"sas","type":"user"},{"id":"reviewers","type":"group"}]'
    )
    assert payload["documentFields"]["investigation_domain"] == "PROCURETOPAY"
    assert payload["newDocument"] is True
    assert payload["workspacesAndInsightsToCopy"] == []
    assert payload["scenarioFiredEventDispositions"] == [
        {
            "scenarioFiredEventId": "sfe-1",
            "resolutionCode": "INDETERMINATE",
            "resolutionComment": "comment 1",
        }
    ]


def test_alert_disposition_raises_when_response_reports_failure() -> None:
    class FailingDispositionAlertsAPI(FakeAlertsAPI):
        def create_perform_dispositions(self, **kwargs: Any) -> DispositionResponseCollectionRep:
            self._record("create_perform_dispositions", kwargs)
            return DispositionResponseCollectionRep(
                items=[
                    DispositionResponseRep(
                        success=False,
                        alert_changed=False,
                        message=(
                            'The alert disposition with the ID "disp-2" could not be completed.'
                        ),
                    )
                ]
            )

    alerts_api = FailingDispositionAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(disposition_id="disp-2")

    with pytest.raises(
        AlertOperationError,
        match='The alert disposition with the ID "disp-2" could not be completed.',
    ):
        alert.disposition(disposition_id="disp-2", body=body)


def test_alert_disposition_serializes_user_group_fields_without_validation_metadata() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
    )

    result = alert.disposition(
        disposition_id="disp-2",
        body=body,
        note="Escalate",
        reason_code="REVIEWED",
        document_fields={"investigation_owner": UserRef("sas")},
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-1",
                resolution_code="INDETERMINATE",
            )
        ],
    )

    _assert_disposition_result(
        result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalate",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    payload = disposition_call["body"].to_dict()
    assert payload["documentFields"]["investigation_owner"] == '[{"id":"sas","type":"user"}]'


def test_alert_disposition_serializes_reference_data_without_validation_metadata() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-2",
        prompt_for_note_flag=True,
        prompt_for_reason_flag=True,
        prompt_for_document=True,
        prompt_for_scenario_fired=True,
    )

    result = alert.disposition(
        disposition_id="disp-2",
        body=body,
        note="Escalate",
        reason_code="REVIEWED",
        document_fields={"investigation_domain": {"code": "PROCURETOPAY"}},
        scenario_fired_event_dispositions=[
            AlertScenarioDispositionInput(
                scenario_fired_event="sfe-1",
                resolution_code="INDETERMINATE",
            )
        ],
    )

    _assert_disposition_result(
        result,
        disposition_id="disp-2",
        resolution_code="PRODUCTIVE",
        reason_code="REVIEWED",
        note="Escalate",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    payload = disposition_call["body"].to_dict()
    assert payload["documentFields"]["investigation_domain"] == "PROCURETOPAY"


def test_alert_disposition_normalizes_embedded_sfe_values_for_serialization() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    alert = service.get(alert_id="alert-1")
    body = DispositionRequest(
        disposition_id="disp-1",
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                scenario_id="scenario-1",
                scenario_name="Scenario 1",
                scenario_fired_entity_type="Person",
                scenario_fired_entity_id="person-1",
                value="raw-string-value",
                value_text="raw-string-value",
                value_type="TEXT",
            )
        ],
    )

    result = alert.disposition(disposition_id="disp-1", body=body)

    _assert_disposition_result(
        result,
        disposition_id="disp-1",
        resolution_code="NON_PRODUCTIVE",
    )
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    serialized = disposition_call["body"].to_dict()
    assert serialized["scenarioFiredEvents"][0]["value"] == "raw-string-value"
    assert serialized["scenarioFiredEvents"][0]["valueText"] == "raw-string-value"


def test_disposition_request_to_dict_tolerates_raw_sfe_mappings_and_values() -> None:
    payload = DispositionRequest(
        alerts=[AlertRep(alert_id="alert-1")],
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                value="raw-string-value",
                value_text="raw-string-value",
                value_type="TEXT",
            )
        ],
    )
    payload.scenario_fired_event_dispositions = cast(
        Any,
        [
            {
                "scenarioFiredEventId": "sfe-1",
                "resolutionCode": "INDETERMINATE",
            }
        ],
    )

    serialized = payload.to_dict()

    assert serialized["scenarioFiredEvents"][0]["value"] == "raw-string-value"
    assert serialized["scenarioFiredEvents"][0]["valueText"] == "raw-string-value"
    assert serialized["scenarioFiredEventDispositions"] == [
        {"scenarioFiredEventId": "sfe-1", "resolutionCode": "INDETERMINATE"}
    ]


def test_alert_generated_action_requests_use_vendor_media_type() -> None:
    action_kwargs = create_perform_action_op._get_kwargs(
        alert_id="alert-1",
        action_type="CHECKOUT",
        body=ActionRequest(alert_id="alert-1", action_type="CHECKOUT"),
    )
    disposition_kwargs = create_alert_dispositions_op._get_kwargs(
        disposition_id="disp-1",
        body=DispositionRequest(disposition_id="disp-1"),
    )

    assert (
        action_kwargs["headers"]["Content-Type"]
        == "application/vnd.sas.investigation.triage.action.request+json"
    )
    assert (
        disposition_kwargs["headers"]["Content-Type"]
        == "application/vnd.sas.investigation.triage.disposition.request+json"
    )


def test_alert_exposes_curated_raw_surface() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    # `raw` is the Data Hub document, the same model Document promises.
    # The Alerts-service payload has its own accessor and its own dict.
    assert isinstance(alert.raw, EnrichedDocument)
    assert alert.raw_dict() == alert.raw.to_dict()
    assert alert.alert_raw is not None
    alert_payload = alert.alert_raw_dict()
    assert alert_payload is not None
    assert alert_payload["alertId"] == "alert-1"
    assert alert.to_dict()["queue_id"] == "queue-1"
    assert "Alert(" in repr(alert)
    assert "ScenarioFiredEventsManager" in repr(alert.scenario_fired_events)


def test_alert_update_fields_are_explicit_and_attribute_assignment_is_blocked() -> None:
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=FakeAlertsAPI(), datahub_api=cast(Any, documents_api))

    alert = service.get(alert_id="alert-1")

    assert alert is not None

    alert.update_fields(title="Case review")
    with pytest.raises(AttributeError, match="not autosavable on Alert"):
        alert.title = "Escalated review"
    alert.set_field("title", "Escalated review")

    assert alert.fields["title"] == "Escalated review"
    assert [name for name, _ in documents_api.calls].count("patch_document") == 2


def test_alerts_service_lists_all_alerts_with_filters() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alerts = service.list_all(
        batch_size=2,
        filter_="eq(dispositionNote,'present')",
        queue_id="queue-1",
        status_id="status-open",
        min_score=10,
        max_score=30,
    )

    assert [alert.document_id for alert in alerts] == ["alert-1", "alert-2", "alert-3"]

    get_alerts_calls = [kwargs for name, kwargs in alerts_api.calls if name == "get_alerts"]
    assert [call["start"] for call in get_alerts_calls] == [0, 2]
    assert [call["limit"] for call in get_alerts_calls] == [2, 2]
    assert (
        get_alerts_calls[0]["filter_"] == "and(eq(dispositionNote,'present'),eq(queueId,'queue-1'),"
        "eq(alertStatusId,'status-open'),ge(currentScore,10),le(currentScore,30))"
    )
    assert get_alerts_calls[1]["filter_"] == get_alerts_calls[0]["filter_"]
    assert get_alerts_calls[0]["sort_by"] == "creationTimeStamp:descending"
    assert not any(name == "get_alert" for name, _ in alerts_api.calls)


def test_alert_helper_filter_and_payload_normalizers() -> None:
    assert _build_alert_filter_clauses(
        queue_id="queue-1",
        status_id="status-open",
        min_score=10,
        max_score=30,
        assigned_user_id="user-1",
        checkout_user_id="user-2",
        actionable_entity_id="person-1",
        actionable_entity_type="Person",
    ) == [
        "eq(queueId,'queue-1')",
        "eq(alertStatusId,'status-open')",
        "ge(currentScore,10)",
        "le(currentScore,30)",
        "eq(assignedUserId,'user-1')",
        "eq(checkoutUserId,'user-2')",
        "eq(actionableEntityId,'person-1')",
        "eq(actionableEntityType,'Person')",
    ]
    assert _combine_filter("eq(status,'OPEN')", ["eq(queueId,'queue-1')"]) == (
        "and(eq(status,'OPEN'),eq(queueId,'queue-1'))"
    )
    assert _combine_filter(None, ["eq(queueId,'queue-1')"]) == "eq(queueId,'queue-1')"
    assert _combine_filter(None, []) is None

    flat = _normalize_alerting_data(
        layout="flat",
        body={"jsonLayout": "flat", "alertingEvents": []},
    )
    nested = _normalize_alerting_data(
        layout="nested",
        body={"jsonLayout": "nested", "alertingEvents": []},
    )

    assert isinstance(flat, AlertingDataFlatRep)
    assert flat.json_layout == "flat"
    assert isinstance(nested, AlertingDataNestedRep)
    assert nested.json_layout == "nested"


@pytest.mark.parametrize(
    ("kwargs", "expected_filter"),
    [
        ({"queue_id": "queue-1"}, "eq(queueId,'queue-1')"),
        ({"status_id": "OPEN"}, "eq(alertStatusId,'OPEN')"),
        ({"min_score": 500}, "ge(currentScore,500)"),
        ({"max_score": 750}, "le(currentScore,750)"),
        ({"assigned_user_id": "analyst"}, "eq(assignedUserId,'analyst')"),
        ({"checkout_user_id": "reviewer"}, "eq(checkoutUserId,'reviewer')"),
        ({"actionable_entity_id": "person-1"}, "eq(actionableEntityId,'person-1')"),
        ({"actionable_entity_type": "Person"}, "eq(actionableEntityType,'Person')"),
    ],
)
def test_alerts_service_list_builds_valid_filter_for_each_typed_parameter(
    kwargs: dict[str, Any],
    expected_filter: str,
) -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.alert_ids = []
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alerts = service.list(limit=10, **kwargs)

    assert alerts == []
    get_alerts_calls = [kwargs for name, kwargs in alerts_api.calls if name == "get_alerts"]
    assert get_alerts_calls == [
        {
            "start": 0,
            "limit": 10,
            "sort_by": "creationTimeStamp:descending",
            "filter_": expected_filter,
        }
    ]


@pytest.mark.parametrize(
    ("kwargs", "expected_filter"),
    [
        (
            {"queue_id": "queue-1", "min_score": 500},
            "and(eq(queueId,'queue-1'),ge(currentScore,500))",
        ),
        (
            {"min_score": 10, "max_score": 30},
            "and(ge(currentScore,10),le(currentScore,30))",
        ),
        (
            {"filter_": "eq(dispositionNote,'OPEN')", "queue_id": "queue-1"},
            "and(eq(dispositionNote,'OPEN'),eq(queueId,'queue-1'))",
        ),
        (
            {
                "filter_": "eq(dispositionNote,'OPEN')",
                "queue_id": "queue-1",
                "min_score": 500,
            },
            "and(eq(dispositionNote,'OPEN'),eq(queueId,'queue-1'),ge(currentScore,500))",
        ),
        (
            {
                "queue_id": "queue-1",
                "status_id": "OPEN",
                "min_score": 10,
                "max_score": 30,
                "assigned_user_id": "user-1",
                "checkout_user_id": "user-2",
                "actionable_entity_id": "person-1",
                "actionable_entity_type": "Person",
            },
            "and(eq(queueId,'queue-1'),eq(alertStatusId,'OPEN'),ge(currentScore,10),"
            "le(currentScore,30),eq(assignedUserId,'user-1'),eq(checkoutUserId,'user-2'),"
            "eq(actionableEntityId,'person-1'),eq(actionableEntityType,'Person'))",
        ),
    ],
)
def test_alerts_service_list_builds_valid_combined_filters(
    kwargs: dict[str, Any],
    expected_filter: str,
) -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.alert_ids = []
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alerts = service.list(limit=10, **kwargs)

    assert alerts == []
    get_alerts_calls = [kwargs for name, kwargs in alerts_api.calls if name == "get_alerts"]
    assert get_alerts_calls[0]["filter_"] == expected_filter


def test_alerts_service_list_all_rejects_non_positive_batch_size() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    with pytest.raises(AlertOperationError, match="batch_size must be greater than 0"):
        service.list_all(batch_size=0)


def test_alert_helper_id_ref_and_value_resolvers_cover_error_paths() -> None:
    object_ref = _normalize_object_ref(("Person", "person-1"), parameter_name="entity")
    assert object_ref == ObjectRef(entity_type_name="Person", document_id="person-1")
    contributors = _normalize_contributing_object_inputs(
        [("Account", "account-1"), ObjectRef("Org", "org-1")],
        parameter_prefix="contributors",
    )
    assert [item.object_ref.entity_type_name for item in contributors] == ["Account", "Org"]

    with pytest.raises(AlertOperationError, match="must include a non-empty"):
        _normalize_object_ref(ObjectRef("", ""), parameter_name="entity")
    with pytest.raises(AlertOperationError, match="must be a Document, ObjectRef, or"):
        _normalize_object_ref(cast(Any, ("Person", 1)), parameter_name="entity")
    with pytest.raises(AlertOperationError, match="contributors\\[0\\] must be a Document"):
        _normalize_contributing_object_inputs([cast(Any, 123)], parameter_prefix="contributors")

    assert _resolve_sfe_value_fields(None, None)["value_type"] == "TEXT"
    assert _resolve_sfe_value_fields(True, None)["value_type"] == "BOOLEAN"

    with pytest.raises(AlertOperationError, match="requires value"):
        _resolve_sfe_value_fields(None, "TEXT")
    with pytest.raises(AlertOperationError, match="requires an int or float value"):
        _resolve_sfe_value_fields(True, "NUMERIC")
    with pytest.raises(AlertOperationError, match="requires a bool value"):
        _resolve_sfe_value_fields("true", "BOOLEAN")
    with pytest.raises(AlertOperationError, match="requires a str, date, or datetime value"):
        _resolve_sfe_value_fields(5, "TIMESTAMP")
    with pytest.raises(
        AlertOperationError,
        match="must be one of TEXT, NUMERIC, BOOLEAN, TIMESTAMP",
    ):
        _resolve_sfe_value_fields("value", "MYSTERY")


def test_alert_helper_collection_and_sfe_normalizers_cover_raw_shapes() -> None:
    class _ValueStub:
        def to_dict(self) -> dict[str, str]:
            return {"code": "B"}

    alert_collection = AlertRep()
    alert_collection.additional_properties["items"] = [
        {"alertId": "alert-1"},
        {"alertId": "alert-2"},
    ]
    additional_items = AlertRep()
    additional_items.additional_properties["items"] = [3, 4]
    fallback_alert = AlertRep(alert_id="alert-3")

    assert [item.alert_id for item in _parse_alert_collection(alert_collection)] == [
        "alert-1",
        "alert-2",
    ]
    assert [item.alert_id for item in _parse_alert_collection(fallback_alert)] == ["alert-3"]

    assert _collection_items({"items": [1, 2]}) == [1, 2]
    assert _collection_items(additional_items) == [3, 4]
    assert _collection_items([5, 6]) == [5, 6]

    assert _normalize_sfe_value({"valueBoolean": True}) is True
    assert _normalize_sfe_value({"valueNumeric": 12.5}) == 12.5
    assert _normalize_sfe_value({"valueText": "risk"}) == "risk"
    assert _normalize_sfe_value({"value": {"code": "A"}}) == {"code": "A"}
    assert _normalize_sfe_value({"value": _ValueStub()}) == {"code": "B"}
    assert _normalize_sfe_value({"value": ALERTS_UNSET}) is None

    normalized = _as_extended_scenario_fired_event(
        {"scenarioFiredEventId": "sfe-1"},
        alert_id="alert-1",
    )
    assert normalized.alert_id == "alert-1"
    assert normalized.scenario_fired_event_id == "sfe-1"

    with pytest.raises(AlertOperationError, match="Unsupported scenario-fired-event payload"):
        _as_extended_scenario_fired_event(123)


def test_alert_scenario_fired_events_are_bound_objects() -> None:
    alerts_api = FakeAlertsAPI()
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    events = alert.scenario_fired_events.list()

    assert len(events) == 1
    assert events[0].id == "sfe-1"
    assert events[0].scenario_name == "Outbound Payments"
    assert events[0].score == 97
    assert events[0].display_flag is True
    assert events[0].display_flag is True
    assert events[0].value == 125000.5
    assert events[0].value_type == "NUMERIC"
    options = events[0].productivity_options()
    assert [option.resolution_code for option in options] == [
        "PRODUCTIVE",
        "NON_PRODUCTIVE",
        "INDETERMINATE",
    ]
    assert events[0].current_disposition_resolution_code == "PRODUCTIVE"
    assert events[0].current_disposition_resolution_label == "Productive"
    assert events[0].current_disposition_comment == "Initial review"
    assert events[0].current_reason_code == "TRUE_POSITIVE"
    assert events[0].current_reason_label == "True Positive"
    assert events[0].current_productive_user_id == "sas"
    assert events[0].current_productive_user_name == "sas"
    assert events[0].current_productive_time_stamp == "2026-04-03T12:00:00Z"
    assert events[0].productivity_rating == "PRODUCTIVE"
    assert events[0].productivity_rating_label == "Productive"
    assert events[0].productivity_comment == "Initial review"
    assert events[0].productivity_reason_code == "TRUE_POSITIVE"
    assert events[0].productivity_reason_label == "True Positive"
    assert options[0].prompt_for_reason is True
    assert options[0].reason_reference_list_name == "SFE_REASON_CODES"
    reasons = options[0].reasons()
    assert [reason.code for reason in reasons] == ["TRUE_POSITIVE", "FALSE_POSITIVE"]
    assert any(name == "get_alerting_event" for name, _ in alerts_api.calls)
    assert any(name == "get_domain" for name, _ in alerts_api.calls)
    assert any(name == "get_reference_list_or_lists" for name, _ in documents_api.calls)


def test_scenario_fired_event_refresh_prefers_current_alerting_event_state() -> None:
    class AlertingEventStateAlertsAPI(FakeAlertsAPI):
        def get_extended_scenario_fired_events(
            self, **kwargs: Any
        ) -> ExtendedScenarioFiredEventCollectionRep:
            self._record("get_extended_scenario_fired_events", kwargs)
            return ExtendedScenarioFiredEventCollectionRep(
                items=[
                    ExtendedScenarioFiredEventRep(
                        alert_id=kwargs["alert_id"],
                        alerting_event_id="event-1",
                        scenario_fired_event_id="sfe-1",
                        scenario_name="Outbound Payments",
                        scenario_id="scenario-1",
                        current_disposition_resolution_code="OLD_VALUE",
                    )
                ]
            )

        def get_alerting_event(self, **kwargs: Any) -> AlertingEventNestedRep:
            self._record("get_alerting_event", kwargs)
            return AlertingEventNestedRep(
                alerting_event_id=kwargs["event_id"],
                alert_id="alert-1",
                actionable_entity_type="Person",
                actionable_entity_id="person-1",
                alert_origin_code="SCENARIO",
                alert_type_code="ALERT",
                scenario_fired_events=[
                    ExtendedScenarioFiredEventRep(
                        alert_id="alert-1",
                        alerting_event_id=kwargs["event_id"],
                        scenario_fired_event_id="sfe-1",
                        scenario_name="Outbound Payments",
                        scenario_id="scenario-1",
                        current_disposition_resolution_code="PRODUCTIVE",
                        current_disposition_comment="UI value",
                    )
                ],
            )

    service = AlertsService(
        alerts_api=AlertingEventStateAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")
    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")
    assert event is not None

    refreshed = event.refresh()

    assert refreshed.current_disposition_resolution_code == "PRODUCTIVE"
    assert refreshed.current_disposition_comment == "UI value"


def test_productivity_option_reasons_are_filtered_by_mapping() -> None:
    alerts_api = FakeAlertsAPI()
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    original_get_domain = alerts_api.get_domain

    def get_domain_with_mapping(**kwargs: Any) -> dict[str, Any]:
        payload = dict(original_get_domain(**kwargs))
        payload["sfeDispositionReasonProductivityMappingJson"] = {
            "TRUE_POSITIVE": "PRODUCTIVE",
            "FALSE_POSITIVE": "NON_PRODUCTIVE",
        }
        return payload

    alerts_api.get_domain = get_domain_with_mapping  # type: ignore[method-assign]

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    options = alert.scenario_fired_events.list()[0].productivity_options()
    assert [reason.code for reason in options[0].reasons()] == ["TRUE_POSITIVE"]
    assert [reason.code for reason in options[1].reasons()] == ["FALSE_POSITIVE"]
    assert options[2].reasons() == []


def test_alerts_service_ingests_alerts_from_flat_mapping() -> None:
    alerts_api = FakeAlertsAPI()
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    events = service.ingest(
        layout="flat",
        body={
            "jsonLayout": "flat",
            "alertingEvents": [
                {
                    "domainId": "domain-1",
                    "alertingEventId": "ae-1",
                    "actionableEntityType": "Person",
                    "actionableEntityId": "person-1",
                    "alertOriginCode": "SCENARIO",
                    "alertTypeCode": "ALERT",
                }
            ],
        },
        generate_ids=True,
    )

    assert [event.id for event in events] == ["ae-1", "ae-2"]
    create_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_alerting_events_from_flat_and_nested"
    )
    assert create_call["generate_ids"] is True
    assert isinstance(create_call["body"], AlertingDataFlatRep)


def test_alerts_service_ingests_alerts_from_nested_model_async() -> None:
    alerts_api = FakeAlertsAPI()
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    events = asyncio.run(
        service.ingest_async(
            layout="nested",
            body=AlertingDataNestedRep(
                alerting_events=[
                    AlertingEventInNestedAlertingDataRep(
                        actionable_entity_type="Person",
                        actionable_entity_id="person-1",
                        alert_origin_code="SCENARIO",
                        alert_type_code="ALERT",
                    )
                ]
            ),
        )
    )

    assert [event.id for event in events] == ["ae-1", "ae-2"]
    assert any(
        name == "create_alerting_events_from_flat_and_nested_async" for name, _ in alerts_api.calls
    )
    assert not any(name == "get_document_async" for name, _ in documents_api.calls)


def test_alerts_service_rejects_invalid_layout_and_mismatched_model() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    try:
        service.ingest(layout=cast(Any, "invalid"), body={})
    except AlertOperationError as exc:
        assert "layout must be" in str(exc)
    else:
        raise AssertionError("Expected invalid layout to fail")

    try:
        service.ingest(
            layout="flat",
            body=AlertingDataNestedRep(
                alerting_events=[
                    AlertingEventInNestedAlertingDataRep(
                        actionable_entity_type="Person",
                        actionable_entity_id="person-1",
                        alert_origin_code="SCENARIO",
                        alert_type_code="ALERT",
                    )
                ]
            ),
        )
    except AlertOperationError as exc:
        assert "does not accept AlertingDataNestedRep" in str(exc)
    else:
        raise AssertionError("Expected mismatched layout/model to fail")


def test_alerting_event_alert_wait_false_returns_none_when_alert_not_ready() -> None:
    alerts_api = FakeAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alerts_api.event_ready_after["ae-1"] = 10
    event = service.ingest(
        layout="flat",
        body=AlertingDataFlatRep(
            alerting_events=[
                AlertingEventInFlatAlertingDataRep(
                    domain_id="domain-1",
                    alerting_event_id="ae-1",
                    actionable_entity_type="Person",
                    actionable_entity_id="person-1",
                    alert_origin_code="SCENARIO",
                    alert_type_code="ALERT",
                )
            ]
        ),
    )[0]

    assert event.alert(wait=False) is None
    assert any(name == "get_alerting_event" for name, _ in alerts_api.calls)
    assert not any(name == "get_alerts" for name, _ in alerts_api.calls)


def test_alerting_event_alert_wait_true_polls_event_until_alert_exists() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    alerts_api.event_ready_after["ae-1"] = 2
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    event = service.ingest(
        layout="flat",
        body=AlertingDataFlatRep(
            alerting_events=[
                AlertingEventInFlatAlertingDataRep(
                    domain_id="domain-1",
                    alerting_event_id="ae-1",
                    actionable_entity_type="Person",
                    actionable_entity_id="person-1",
                    alert_origin_code="SCENARIO",
                    alert_type_code="ALERT",
                )
            ]
        ),
    )[0]

    alert = event.alert(timeout=5.0, poll_interval=0.001)

    assert alert is not None
    assert alert.document_id == "alert-1"
    assert sum(1 for name, _ in alerts_api.calls if name == "get_alerting_event") >= 3
    assert not any(name == "get_alerts" for name, _ in alerts_api.calls)


def test_alerting_event_alert_wait_true_returns_none_on_timeout() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    alerts_api.event_ready_after["ae-1"] = 100_000
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    event = service.ingest(
        layout="flat",
        body=AlertingDataFlatRep(
            alerting_events=[
                AlertingEventInFlatAlertingDataRep(
                    domain_id="domain-1",
                    alerting_event_id="ae-1",
                    actionable_entity_type="Person",
                    actionable_entity_id="person-1",
                    alert_origin_code="SCENARIO",
                    alert_type_code="ALERT",
                )
            ]
        ),
    )[0]

    assert event.alert(timeout=0.01, poll_interval=0.001) is None
    assert not any(name == "get_alerts" for name, _ in alerts_api.calls)


def test_alerts_service_create_builds_nested_payload_and_returns_single_event() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    actionable_entity = service._documents.get(entity_type_name="Person", document_id="person-1")
    assert actionable_entity is not None

    created = service.create(
        domain_id="domain-1",
        actionable_entity=actionable_entity,
        scenario_fired_events=[
            ScenarioFiredEventInput.for_entity(
                scenario_id="scenario-1",
                entity=("Account", "account-1"),
                scenario_name="High Risk",
                score=125,
                message="Threshold met",
                recommended_queue_id="queue-2",
                contributing_objects=[
                    ContributingObjectInput.from_document(actionable_entity, workspace=True),
                    ObjectRef("Account", "account-1"),
                ],
            )
        ],
        score=125,
        recommended_queue_id="queue-1",
        alert_trigger_text="Single alert",
        generate_ids=True,
    )

    assert created.id is not None
    assert created.alert_id is None
    create_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_alerting_events_from_flat_and_nested"
    )
    payload = create_call["body"]
    assert isinstance(payload, AlertingDataNestedRep)
    assert payload.alerting_events is not ALERTS_UNSET
    alerting_events = cast(list[Any], payload.alerting_events)
    assert len(alerting_events) == 1
    event = alerting_events[0]
    assert event.domain_id == "domain-1"
    assert event.actionable_entity_type == "Person"
    assert event.actionable_entity_id == "person-1"
    assert event.alert_trigger_text == "Single alert"
    assert event.score == 125
    assert event.recommended_queue_id == "queue-1"
    assert event.alerting_event_id
    assert event.scenario_fired_events is not ALERTS_UNSET
    scenario_items = cast(list[Any], event.scenario_fired_events)
    assert len(scenario_items) == 1
    scenario = scenario_items[0]
    assert scenario.scenario_id == "scenario-1"
    assert scenario.scenario_fired_entity_type == "Account"
    assert scenario.scenario_fired_entity_id == "account-1"
    assert scenario.scenario_fired_event_id
    assert scenario.scenario_description == "High Risk"
    assert scenario.scenario_origin_code == "DEFAULT"
    assert scenario.minimum_score == 0
    assert scenario.maximum_score == 100
    assert scenario.display_flag is True
    assert scenario.display_type_code == "TEXT"
    assert scenario.message_template_text == "Threshold met"
    assert scenario.recommended_queue_id == "queue-2"
    contributors = cast(list[Any], scenario.contributing_objects)
    assert [item.contributing_object_type for item in contributors] == ["Person", "Account"]


def test_alerts_service_builds_nested_payload_with_sfe_owned_contributors() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    payload = service._build_nested_create_payload(
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
        scenario_fired_events=[
            ScenarioFiredEventInput(
                scenario_id="scenario-1",
                contributing_objects=[("Account", "account-1")],
            ),
            ScenarioFiredEventInput(
                scenario_id="scenario-2",
                contributing_objects=[("Org", "org-1"), ("Device", "device-1")],
            ),
        ],
        score=None,
        recommended_queue_id=None,
        alert_trigger_text=None,
        alert_origin_code="SCENARIO",
        alert_type_code="DEFAULT",
        generate_ids=True,
    )

    alerting_events = cast(list[Any], payload.alerting_events)
    scenario_items = cast(list[Any], alerting_events[0].scenario_fired_events)
    assert [scenario.scenario_id for scenario in scenario_items] == ["scenario-1", "scenario-2"]
    first_contributors = cast(list[Any], scenario_items[0].contributing_objects)
    second_contributors = cast(list[Any], scenario_items[1].contributing_objects)
    assert [item.contributing_object_type for item in first_contributors] == ["Account"]
    assert [item.contributing_object_type for item in second_contributors] == ["Org", "Device"]


def test_alerts_service_create_rejects_legacy_top_level_contributing_objects() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    try:
        service.create(
            domain_id="domain-1",
            actionable_entity=("Person", "person-1"),
            scenario_fired_events=[ScenarioFiredEventInput(scenario_id="scenario-1")],
            contributing_objects=[("Account", "account-1")],
        )
    except AlertOperationError as exc:
        assert "no longer accept top-level contributing_objects" in str(exc)
    else:
        raise AssertionError("Expected legacy top-level contributing objects to fail")


def test_alerts_service_create_flattens_nested_contributors_across_multiple_sfes() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    created = service.create(
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
        scenario_fired_events=[
            ScenarioFiredEventInput(
                scenario_id="scenario-1",
                contributing_objects=[("Account", "account-1"), ("Org", "org-1")],
            ),
            ScenarioFiredEventInput(
                scenario_id="scenario-2",
                contributing_objects=[("Device", "device-1")],
            ),
        ],
        generate_ids=True,
    )

    assert created.id is not None
    create_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_alerting_events_from_flat_and_nested"
    )
    payload = create_call["body"]
    alerting_events = cast(list[Any], payload.alerting_events)
    scenario_items = cast(list[Any], alerting_events[0].scenario_fired_events)
    assert [item.scenario_id for item in scenario_items] == ["scenario-1", "scenario-2"]
    assert [item.contributing_objects[0].contributing_object_type for item in scenario_items] == [
        "Account",
        "Device",
    ]
    first_contributors = [
        contributor.contributing_object_type
        for contributor in scenario_items[0].contributing_objects
    ]
    assert first_contributors == ["Account", "Org"]


def test_alerts_service_create_uses_explicit_scenario_score_range() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    created = service.create(
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
        scenario_fired_events=[
            ScenarioFiredEventInput(
                scenario_id="scenario-1",
                score=125,
                minimum_score=25,
                maximum_score=250,
            )
        ],
    )

    assert created.id is not None
    create_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_alerting_events_from_flat_and_nested"
    )
    payload = create_call["body"]
    scenario_items = cast(
        list[Any],
        cast(list[Any], payload.alerting_events)[0].scenario_fired_events,
    )
    scenario = scenario_items[0]
    assert scenario.score == 125
    assert scenario.minimum_score == 25
    assert scenario.maximum_score == 250
    assert scenario.display_flag is True
    assert scenario.display_type_code == "TEXT"


def test_alerts_service_create_infers_numeric_sfe_value() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    created = service.create(
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
        scenario_fired_events=[
            ScenarioFiredEventInput(
                scenario_id="scenario-1",
                value=12.5,
            )
        ],
    )

    assert created.id is not None
    create_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_alerting_events_from_flat_and_nested"
    )
    scenario = cast(list[Any], create_call["body"].alerting_events)[0].scenario_fired_events[0]
    assert scenario.value_numeric == 12.5
    assert scenario.value_type == "NUMERIC"


def test_alerts_service_create_accepts_explicit_timestamp_sfe_value() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )
    value = datetime(2026, 3, 25, 10, 30, 0)

    created = service.create(
        domain_id="domain-1",
        actionable_entity=("Person", "person-1"),
        scenario_fired_events=[
            ScenarioFiredEventInput(
                scenario_id="scenario-1",
                value=value,
                value_type="TIMESTAMP",
            )
        ],
    )

    assert created.id is not None
    create_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_alerting_events_from_flat_and_nested"
    )
    scenario = cast(list[Any], create_call["body"].alerting_events)[0].scenario_fired_events[0]
    assert scenario.value_time_stamp == "2026-03-25T10:30:00"
    assert scenario.value_type == "TIMESTAMP"


def test_generated_alert_create_accepts_201_and_keeps_vendor_content_type() -> None:
    payload = AlertingDataFlatRep(
        json_layout="flat",
        alerting_events=[
            AlertingEventInFlatAlertingDataRep(
                alerting_event_id="event-1",
                domain_id="domain-1",
                actionable_entity_type="Person",
                actionable_entity_id="person-1",
                alert_origin_code="SCENARIO",
                alert_type_code="DEFAULT",
            )
        ],
    )

    kwargs = create_alerting_events_op._get_kwargs(body=payload, generate_ids=True)
    assert (
        kwargs["headers"]["Content-Type"]
        == "application/vnd.sas.investigation.triage.alerting.data.flat+json"
    )

    response = httpx2.Response(
        201,
        json={"items": [{"alertingEventId": "event-1", "actionableEntityId": "person-1"}]},
    )
    parsed = create_alerting_events_op._parse_response(
        client=_GeneratedClientStub(),
        response=response,
    )

    assert parsed is not None
    assert parsed.items is not ALERTS_UNSET


def test_alerts_service_create_raises_when_backend_returns_zero_or_multiple_events() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = []
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    try:
        service.create(
            domain_id="domain-1",
            actionable_entity=("Person", "person-1"),
        )
    except AlertOperationError as exc:
        assert "produced no alerting events" in str(exc)
    else:
        raise AssertionError("Expected zero created alerts to fail")

    alerts_api.created_alert_ids = ["alert-1", "alert-2"]
    try:
        service.create(
            domain_id="domain-1",
            actionable_entity=("Person", "person-1"),
        )
    except AlertOperationError as exc:
        assert "exactly one alerting event" in str(exc)
    else:
        raise AssertionError("Expected multiple created alerts to fail")


def test_alerts_service_create_async_accepts_object_refs() -> None:
    alerts_api = FakeAlertsAPI()
    alerts_api.created_alert_ids = ["alert-1"]
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    created = asyncio.run(
        service.create_async(
            domain_id="domain-1",
            actionable_entity=ObjectRef("Person", "person-1"),
            scenario_fired_events=[
                ScenarioFiredEventInput(
                    scenario_id="scenario-1",
                    scenario_fired_event_id="sfe-1",
                    contributing_objects=[
                        ContributingObjectInput(
                            object_ref=ObjectRef("Account", "account-1"),
                        )
                    ],
                )
            ],
            generate_ids=False,
            alerting_event_id="ae-1",
        )
    )

    assert created.id == "ae-1"
    assert any(
        name == "create_alerting_events_from_flat_and_nested_async" for name, _ in alerts_api.calls
    )


def test_scenario_fired_event_can_rate_productivity_and_fetch_contributing_objects() -> None:
    alerts_api = FakeAlertsAPI()
    documents_api = FakeAlertDocumentsAPI()
    service = AlertsService(alerts_api=alerts_api, datahub_api=cast(Any, documents_api))

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")

    assert event is not None

    response = event.rate_productivity(
        resolution_code="PRODUCTIVE",
        reason_code="TRUE_POSITIVE",
        comment="Confirmed by analyst",
    )
    contributors = event.get_contributing_objects()

    assert response is event
    assert event.current_disposition_resolution_code == "PRODUCTIVE"
    assert event.current_disposition_comment == "Confirmed by analyst"
    assert [document.document_type for document in contributors] == ["Person", "Account"]
    assert [document.document_id for document in contributors] == ["person-1", "account-1"]

    disposition_call = next(
        kwargs
        for name, kwargs in alerts_api.calls
        if name == "create_scenario_fired_event_dispositions"
    )
    action_types = [
        cast(str, kwargs["action_type"])
        for name, kwargs in alerts_api.calls
        if name == "create_perform_action"
    ]
    payload = disposition_call["body"]
    assert isinstance(payload, ScenarioFiredEventDispositionCollectionRep)
    assert payload.items is not ALERTS_UNSET
    items = cast(list[ScenarioFiredEventDispositionRep], payload.items)
    assert items[0].scenario_fired_event_id == "sfe-1"
    assert items[0].alert_disposition_id is ALERTS_UNSET
    assert items[0].resolution_code == "PRODUCTIVE"
    assert items[0].reason_code == "TRUE_POSITIVE"
    # C5-13: the item carries no alertId; the schema does not define one.
    assert "alertId" not in items[0].additional_properties
    assert action_types == ["CHECKOUT", "CHECKIN"]


def test_scenario_fired_event_rate_productivity_without_alert_disposition_uses_single_endpoint() -> (
    None
):
    class NoDispositionAlertsAPI(FakeAlertsAPI):
        def get_alert(self, **kwargs: Any) -> AlertRep:
            alert = super().get_alert(**kwargs)
            alert.alert_disposition_id = ALERTS_UNSET
            alert.alert_disposition_resolution_code = ALERTS_UNSET
            return alert

        def create_scenario_fired_event_dispositions(
            self, **kwargs: Any
        ) -> ScenarioFiredEventDispositionCollectionRep:
            self._record("create_scenario_fired_event_dispositions", kwargs)
            return ScenarioFiredEventDispositionCollectionRep(
                items=[
                    ScenarioFiredEventDispositionRep(
                        scenario_fired_event_id="sfe-1",
                        resolution_code="PRODUCTIVE",
                    )
                ]
            )

    service = AlertsService(
        alerts_api=NoDispositionAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")
    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")
    assert event is not None

    response = event.rate_productivity(resolution_code="PRODUCTIVE", comment="Confirmed")

    assert response is event
    assert event.current_disposition_resolution_code == "PRODUCTIVE"
    disposition_call = next(
        kwargs
        for name, kwargs in service._alerts_api.calls
        if name == "create_scenario_fired_event_dispositions"
    )
    payload = disposition_call["body"]
    assert payload.items is not ALERTS_UNSET
    items = cast(list[ScenarioFiredEventDispositionRep], payload.items)
    assert items[0].alert_disposition_id is ALERTS_UNSET
    # C5-13: the item carries no alertId; the schema does not define one.
    assert "alertId" not in items[0].additional_properties


def test_scenario_fired_event_rate_productivity_honors_explicit_alert_disposition_id() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")
    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")
    assert event is not None

    event.rate_productivity(
        resolution_code="PRODUCTIVE",
        comment="Confirmed",
        alert_disposition_id="disp-explicit",
    )

    disposition_call = next(
        kwargs
        for name, kwargs in service._alerts_api.calls
        if name == "create_scenario_fired_event_dispositions"
    )
    payload = disposition_call["body"]
    assert payload.items is not ALERTS_UNSET
    items = cast(list[ScenarioFiredEventDispositionRep], payload.items)
    assert items[0].alert_disposition_id == "disp-explicit"


def test_scenario_fired_event_rate_productivity_leaves_existing_checkout_untouched() -> None:
    class CheckedOutAlertsAPI(FakeAlertsAPI):
        def get_alert(self, **kwargs: Any) -> AlertRep:
            alert = super().get_alert(**kwargs)
            alert.checkout_user_id = "sas"
            return alert

    alerts_api = CheckedOutAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")
    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")
    assert event is not None

    event.rate_productivity(resolution_code="PRODUCTIVE", comment="Confirmed")

    action_types = [
        cast(str, kwargs["action_type"])
        for name, kwargs in alerts_api.calls
        if name == "create_perform_action"
    ]
    assert action_types == []


def test_scenario_fired_event_rate_productivity_checks_in_after_failure() -> None:
    class FailingDispositionAlertsAPI(FakeAlertsAPI):
        def create_scenario_fired_event_dispositions(self, **kwargs: Any) -> AlertsError2:
            self._record("create_scenario_fired_event_dispositions", kwargs)
            return AlertsError2(
                http_status_code=403,
                version=2,
                message="The alert could not be accessed because it was not checked out.",
            )

    alerts_api = FailingDispositionAlertsAPI()
    service = AlertsService(
        alerts_api=alerts_api,
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")
    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="sfe-1")
    assert event is not None

    with pytest.raises(AlertOperationError, match="not checked out"):
        event.rate_productivity(resolution_code="PRODUCTIVE", comment="Confirmed")

    action_types = [
        cast(str, kwargs["action_type"])
        for name, kwargs in alerts_api.calls
        if name == "create_perform_action"
    ]
    assert action_types == ["CHECKOUT", "CHECKIN"]


def test_reference_list_record_requires_explicit_metadata_updates_and_keeps_item_helpers() -> None:
    service = ReferenceListsService(datahub_api=cast(Any, FakeReferenceListsAPI()))

    reference_list = service.get(name="Priority")

    assert reference_list is not None

    with pytest.raises(AttributeError, match="not autosavable on ReferenceListRecord"):
        reference_list.label = "Priority Levels"
    reference_list.update_metadata(label="Priority Levels")
    reference_list.items.append(
        ReferenceListItem(code="LOW", archived=False, display_index=1, label="Low")
    )

    assert reference_list.label == "Priority Levels"
    assert [item.code for item in reference_list.items.list()] == ["HIGH", "LOW"]


def test_reference_list_record_exposes_explicit_metadata_update() -> None:
    api = FakeReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    reference_list = service.get(name="Priority")

    assert reference_list is not None

    updated = reference_list.update_metadata(
        label="Priority Levels",
        description="Severity order",
    )

    assert updated is reference_list
    assert reference_list.label == "Priority Levels"
    assert reference_list.description == "Severity order"
    assert [name for name, _ in api.calls].count("update_reference_list") == 1


def test_reference_list_record_exposes_raw_and_curated_dict() -> None:
    service = ReferenceListsService(datahub_api=cast(Any, FakeReferenceListsAPI()))

    reference_list = service.get(name="Priority")

    assert reference_list is not None
    assert reference_list.raw is not None
    assert reference_list.raw_dict()["maxCodeLength"] == 10
    assert reference_list.to_dict()["name"] == "Priority"
    assert reference_list.to_dict()["max_code_length"] == 10
    assert reference_list.to_dict()["items"][0]["code"] == "HIGH"


def test_entity_type_fields_resolve_cascading_reference_options() -> None:
    api = FakeHierarchicalConfigDatahubAPI()
    api.snapshot = ReferenceList.from_dict({
        "name": "Geo",
        "archived": False,
        "maxCodeLength": 20,
        "alphabeticalSort": False,
        "id": 1,
        "label": "Geography",
        "items": [
            {"code": "AMER", "label": "Americas", "archived": False, "displayIndex": 0},
            {
                "code": "USA",
                "label": "United States",
                "archived": False,
                "displayIndex": 1,
                "parentCode": "AMER",
            },
            {
                "code": "CAN",
                "label": "Canada",
                "archived": False,
                "displayIndex": 2,
                "parentCode": "AMER",
            },
            {"code": "EMEA", "label": "Europe", "archived": False, "displayIndex": 3},
            {
                "code": "CO",
                "label": "Colorado",
                "archived": False,
                "displayIndex": 4,
                "parentCode": "USA",
            },
        ],
    })
    config = ConfigDomain(
        datahub_api=cast(Any, api),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, FakeAlertsAPI()),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    entity_type = config.entity_types.get(name="investigation")

    assert entity_type is not None
    country = entity_type.field("country")
    state = entity_type.field("state")

    assert country is not None
    assert state is not None
    assert country.cascading_reference_data_filter_by_field == "region"
    assert state.cascading_reference_data_filter_by_code == "USA"
    fields = {field.name: field for field in entity_type.fields()}
    assert fields["country"].cascading_reference_data_filter_by_field == "region"
    assert fields["state"].cascading_reference_data_filter_by_code == "USA"
    assert country.resolve_reference_options(field_values={"region": "AMER"}) == []
    assert state.resolve_reference_options() == []


def test_entity_types_fields_can_filter_to_required_fields_only() -> None:
    config = ConfigDomain(
        datahub_api=cast(Any, FakeDispositionConfigDatahubAPI()),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, FakeAlertsAPI()),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    all_fields = config.entity_types.fields(
        name="investigation",
        writable_only=True,
        required_only=False,
    )
    required_fields = config.entity_types.fields(
        name="investigation",
        writable_only=True,
        required_only=True,
    )

    assert list(all_fields.names()) == [
        "investigation_name",
        "investigation_domain",
        "investigation_owner",
        "investigation_summary",
    ]
    assert list(required_fields.names()) == [
        "investigation_name",
        "investigation_domain",
        "investigation_owner",
    ]
    assert all(field.required for field in required_fields.list())


def test_config_domain_exposes_typed_admin_services() -> None:
    alerts_api = FakeAlertsAPI()
    config = ConfigDomain(
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, alerts_api),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    dispositions = config.alert_dispositions.list()
    fields = config.alert_metadata.fields()
    workflows = config.workflows.list()

    assert dispositions[0].id == "disp-1"
    assert dispositions[0].resolution_code == "NON_PRODUCTIVE"
    assert fields[0]["name"] == "queue_id"
    assert workflows[0].id == "wf-1"


def test_alert_dispositions_are_exposed_as_curated_options() -> None:
    config = ConfigDomain(
        datahub_api=cast(Any, FakeReferenceListsAPI()),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, FakeAlertsAPI()),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    option = config.alert_dispositions.get(disposition_id="disp-2")
    for_alert = config.alert_dispositions.for_alert(alert_id="alert-1")

    assert option is not None
    assert option.name == "Escalate"
    assert option.prompt_for_reason is True
    assert option.scenario_productivity_code == "PROMPT"
    assert [item.id for item in for_alert] == ["disp-1", "disp-2"]


def test_alert_disposition_option_requires_alert_context_for_requirements() -> None:
    option = AlertDispositionOption({
        "alertDispositionId": "disp-2",
        "alertDispositionName": "Escalate",
    })

    with pytest.raises(
        AdminOperationError,
        match="alert.disposition_options\\(\\)|config.alert_dispositions.for_alert",
    ):
        option.request()


def test_alert_bound_disposition_option_exposes_requirements_and_reference_choices() -> None:
    datahub_api = FakeReferenceListsAPI()
    config = ConfigDomain(
        datahub_api=cast(Any, datahub_api),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, FakeAlertsAPI()),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    option = config.alert_dispositions.for_alert(alert_id="alert-1")[1]
    requirements = option.requirements()
    reason_options = option.reason_options()
    document_fields = option.document_field_requirements()
    investigation_domain = next(
        item for item in document_fields if item.name == "investigation_domain"
    )

    assert isinstance(requirements, AlertDispositionRequirements)
    assert requirements.document_type_name == "investigation"
    assert requirements.document_template_name == "new-investigation-page"
    assert [item.code for item in reason_options] == ["REVIEWED", "ESCALATED"]
    assert all(
        isinstance(item, AlertDispositionDocumentFieldRequirement) for item in document_fields
    )
    assert investigation_domain.required is True
    assert investigation_domain.constraining_list_name == "INVESTIGATION_DOMAIN"
    assert investigation_domain.default_value == ""
    assert [item.code for item in option.reference_options("investigation_domain")] == [
        "PROCURETOPAY",
        "TRAVEL",
    ]


def test_alert_bound_disposition_option_falls_back_to_entity_type_fields_when_validation_missing() -> (
    None
):
    class MissingValidationAlertsAPI(FakeAlertsAPI):
        def get_alert_disposition_request(self, **kwargs: Any) -> DispositionRequest:
            request = super().get_alert_disposition_request(**kwargs)
            request.document_fields = ALERTS_UNSET
            request.additional_properties.pop("documentValidation", None)
            return request

    datahub_api = FakeDispositionConfigDatahubAPI()
    config = ConfigDomain(
        datahub_api=cast(Any, datahub_api),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, MissingValidationAlertsAPI()),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    option = config.alert_dispositions.for_alert(alert_id="alert-1")[1]
    document_fields = option.document_field_requirements()
    requirements = option.requirements()
    investigation_domain = next(
        item for item in document_fields if item.name == "investigation_domain"
    )

    assert [item.name for item in document_fields] == [
        "investigation_name",
        "investigation_domain",
        "investigation_owner",
    ]
    assert all(item.required for item in document_fields)
    assert requirements.to_dict()["document_field_requirements"]
    assert investigation_domain.constraining_list_name == "INVESTIGATION_DOMAIN"
    assert [item.code for item in option.reference_options("investigation_domain")] == [
        "PROCURETOPAY",
        "TRAVEL",
    ]


def test_alert_exposes_curated_disposition_options() -> None:
    service = AlertsService(
        alerts_api=FakeAlertsAPI(),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alert = service.get(alert_id="alert-1")

    assert alert is not None
    options = alert.disposition_options()

    assert [item.id for item in options] == ["disp-1", "disp-2"]
    assert options[1].name == "Escalate"
    assert options[1].prompt_for_reason is True
    requirements = options[1].requirements()
    assert requirements.prompt_for_document is True
    assert requirements.reason_reference_list_name == "ALERT_REASON_CODES"


def test_config_domain_admin_services_expose_editor_friendly_signatures() -> None:
    config = ConfigDomain(
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, FakeAlertsAPI()),
        workflows_api=cast(Any, FakeWorkflowsAPI()),
    )

    alert_dispositions_get = inspect.signature(config.alert_dispositions.get)
    alert_dispositions_for_alert = inspect.signature(config.alert_dispositions.for_alert)
    domain_strategies = inspect.signature(config.domains.strategies)
    strategy_scenarios = inspect.signature(config.strategies.scenarios)
    queue_get = inspect.signature(config.queues.get)
    alert_metadata_fields = inspect.signature(config.alert_metadata.fields)

    assert "disposition_id" in alert_dispositions_get.parameters
    assert "alert_id" in alert_dispositions_for_alert.parameters
    assert "domain_id" in domain_strategies.parameters
    assert "strategy_id" in strategy_scenarios.parameters
    assert "queue_id" in queue_get.parameters
    assert not alert_metadata_fields.parameters


def test_entity_type_record_exposes_child_entity_types() -> None:
    service = EntityTypesService(datahub_api=cast(Any, FakeChildDocumentsAPI()))

    entity_type = service.get(name="investigation")

    assert entity_type is not None
    assert [child.name for child in entity_type.child_entity_types] == [
        "participant",
        "note",
    ]
    assert entity_type.child_entity_type_names == ["participant", "note"]
    assert entity_type.to_dict()["child_entity_type_names"] == ["participant", "note"]


def test_entity_type_record_exposes_image_categories_on_parent_and_child() -> None:
    service = EntityTypesService(datahub_api=cast(Any, FakeChildDocumentsAPI()))

    entity_type = service.get(name="investigation")

    assert entity_type is not None
    assert list(entity_type.image_categories) == ["evidence"]
    assert entity_type.image_categories["evidence"].label == "Evidence"
    assert entity_type.image_categories["evidence"].required is True
    assert entity_type.image_categories["evidence"].allow_multiple is False

    child = entity_type.child_entity_types[0]
    assert child.name == "participant"
    assert list(child.image_categories) == ["profile_photo"]
    assert child.image_categories["profile_photo"].label == "Profile Photo"
    assert child.image_categories["profile_photo"].required is False
    assert child.image_categories["profile_photo"].allow_multiple is True

    assert not hasattr(service, "image_categories")


def test_a_file_category_label_is_read_from_its_display_name() -> None:
    """Data Hub returns the label as ``displayName`` (live wire shape)."""
    from sasvi._entity_metadata import entity_type_file_categories

    wire = {
        "name": "photo",
        "displayName": "Photo",
        "allowMultiple": True,
        "required": False,
        "documentLockRequired": False,
    }
    entity_type = SimpleNamespace(additional_properties={"fileCategories": [wire]})

    (category,) = entity_type_file_categories(cast(Any, entity_type)).values()

    assert category.label == "Photo"
    assert category.allow_multiple is True


def test_entity_type_record_can_infer_child_entity_types_from_relationships() -> None:
    entity_type = EntityTypeRecord(
        EntityType.from_dict({
            "name": "alerts",
            "relationshipsFrom": [
                {
                    "type": "DIRECT_CHILD",
                    "toObjectName": "alerting_event",
                    "toObjectLabel": "Alerting Event",
                },
                {
                    "type": "LINK",
                    "toObjectName": "investigation",
                },
            ],
        })
    )

    assert [child.name for child in entity_type.child_entity_types] == ["alerting_event"]
    assert entity_type.child_entity_type_names == ["alerting_event"]


def test_raw_dict_normalizes_generated_unset_to_none() -> None:
    raw = type("RawPayload", (), {})()
    raw.present = "value"
    raw.optional = SAND_UNSET

    payload = _DummyHandle(raw).raw_dict()

    assert payload["present"] == "value"
    assert payload["optional"] is None


def test_create_document_lock_tolerates_empty_201_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/locks/documents"
        assert request.url.params["type"] == "investigation"
        assert request.url.params["id"] == "investigation-1"
        return httpx2.Response(201, content=b"")

    client = GeneratedDatahubClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = create_document_lock_op.sync(
        client=client,
        type_="investigation",
        id="investigation-1",
    )

    assert result is None


def test_patch_document_accepts_patch_operation_list_on_python_314() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PATCH"
        assert request.url.path == "/documents/investigation/investigation-1"
        assert request.headers["If-Match"] == "3"
        assert request.headers["Content-Type"] == "application/json-patch+json"
        assert json.loads(request.read()) == [
            {
                "op": "add",
                "path": "/fieldValues/manager_review_summary",
                "value": "<p>Summary</p>",
            }
        ]
        return httpx2.Response(
            200,
            json={
                "id": "investigation-1",
                "fieldValues": {"manager_review_summary": "<p>Summary</p>"},
            },
        )

    client = GeneratedDatahubClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = patch_document_op.sync(
        client=client,
        entity_type_name="investigation",
        document_id="investigation-1",
        if_match=3,
        body=[
            JsonPatchAddOperation(
                op="add",
                path="/fieldValues/manager_review_summary",
                value="<p>Summary</p>",
            )
        ],
    )

    assert result is not None


def test_claim_workflow_task_reports_an_empty_400_body_as_an_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PUT"
        assert request.url.path == "/processes/tasks/tasks/task-1/claimed"
        return httpx2.Response(400, content=b"")

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = claim_workflow_task_op.sync(
        client=client,
        task_id="task-1",
    )

    # An empty error body used to parse to None, which the workflow layer
    # read as success. It now parses to the error model with the real status.
    assert isinstance(result, WorkflowError2)
    assert result.http_status_code == 400


def test_claim_workflow_task_tolerates_non_json_400_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PUT"
        assert request.url.path == "/processes/tasks/tasks/task-1/claimed"
        return httpx2.Response(400, text="Task cannot be claimed")

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = claim_workflow_task_op.sync(
        client=client,
        task_id="task-1",
    )

    assert isinstance(result, WorkflowError2)
    assert result.message == "Task cannot be claimed"


def test_complete_workflow_task_reports_an_empty_400_body_as_an_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PUT"
        assert request.url.path == "/processes/tasks/tasks/task-1/completed"
        return httpx2.Response(400, content=b"")

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = complete_workflow_task_op.sync(
        client=client,
        task_id="task-1",
    )

    # An empty error body used to parse to None, which the workflow layer
    # read as success. It now parses to the error model with the real status.
    assert isinstance(result, WorkflowError2)
    assert result.http_status_code == 400


def test_complete_workflow_task_tolerates_non_json_400_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PUT"
        assert request.url.path == "/processes/tasks/tasks/task-1/completed"
        return httpx2.Response(400, text="Task cannot be completed")

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = complete_workflow_task_op.sync(
        client=client,
        task_id="task-1",
    )

    assert isinstance(result, WorkflowError2)
    assert result.message == "Task cannot be completed"


def test_create_scenario_fired_event_dispositions_tolerates_json_403_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/scenarioFiredEventDispositions"
        assert request.headers["Content-Type"] == "application/vnd.sas.collection+json"
        return httpx2.Response(
            403,
            json={
                "errorCode": 0,
                "message": "The alert could not be accessed because it was not checked out.",
                "details": ["path: /svi-alert/scenarioFiredEventDispositions"],
                "id": "sviAlertAlertCheckoutError",
                "links": [],
                "version": 2,
                "httpStatusCode": 403,
            },
        )

    client = GeneratedAlertsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = AlertsAPI(client).create_scenario_fired_event_dispositions(
        body=ScenarioFiredEventDispositionCollectionRep(
            items=[
                ScenarioFiredEventDispositionRep(
                    scenario_fired_event_id="sfe-1",
                    resolution_code="PRODUCTIVE",
                )
            ]
        )
    )

    assert isinstance(result, AlertsError2)
    assert result.message == "The alert could not be accessed because it was not checked out."


def test_create_perform_action_tolerates_json_403_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/alerts/alert-1/alertActions/CHECKOUT"
        assert (
            request.headers["Content-Type"]
            == "application/vnd.sas.investigation.triage.action.request+json"
        )
        return httpx2.Response(
            403,
            json={
                "errorCode": 0,
                "message": "The alert is already checked out by another user.",
                "details": ["path: /svi-alert/alerts/alert-1/alertActions/CHECKOUT"],
                "id": "sviAlertAlertCheckoutConflict",
                "links": [],
                "version": 2,
                "httpStatusCode": 403,
            },
        )

    client = GeneratedAlertsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = AlertsAPI(client).create_perform_action(
        alert_id="alert-1",
        action_type="CHECKOUT",
        body=ActionRequest(alert_id="alert-1", action_type=cast(Any, "CHECKOUT")),
    )

    assert isinstance(result, AlertsError2)
    assert result.message == "The alert is already checked out by another user."


def test_create_perform_dispositions_detailed_normalizes_primitive_sfe_value() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/alertDecisions/disp-1"
        assert (
            request.headers["Content-Type"]
            == "application/vnd.sas.investigation.triage.disposition.request+json"
        )
        captured["json"] = json.loads(request.content.decode())
        return httpx2.Response(
            400,
            json={
                "message": "backend validation failed",
                "details": ["field X is invalid"],
                "version": 2,
                "httpStatusCode": 400,
            },
        )

    client = GeneratedAlertsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    payload = DispositionRequest(
        alerts=[AlertRep(alert_id="alert-1")],
        scenario_fired_events=[
            ExtendedScenarioFiredEventRep(
                scenario_fired_event_id="sfe-1",
                value="raw-string-value",
                value_text="raw-string-value",
            )
        ],
    )

    result = AlertsAPI(client).create_perform_dispositions_detailed(
        disposition_id="disp-1",
        body=payload,
    )

    assert result.status_code == 400
    assert captured["json"]["scenarioFiredEvents"][0]["value"] == "raw-string-value"
    assert captured["json"]["scenarioFiredEvents"][0]["valueText"] == "raw-string-value"
    assert isinstance(result.parsed, AlertsError2)
    assert result.parsed.message == "backend validation failed"


def test_create_perform_dispositions_detailed_normalizes_mapping_sfe_dispositions() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        captured["json"] = json.loads(request.content.decode())
        return httpx2.Response(
            400,
            json={
                "message": "backend validation failed",
                "details": ["field X is invalid"],
                "version": 2,
                "httpStatusCode": 400,
            },
        )

    client = GeneratedAlertsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    payload = DispositionRequest(
        alerts=[AlertRep(alert_id="alert-1")],
    )
    payload.scenario_fired_event_dispositions = cast(
        Any,
        [
            {
                "scenarioFiredEventId": "sfe-1",
                "resolutionCode": "INDETERMINATE",
            }
        ],
    )

    result = AlertsAPI(client).create_perform_dispositions_detailed(
        disposition_id="disp-1",
        body=payload,
    )

    assert result.status_code == 400
    assert captured["json"]["scenarioFiredEventDispositions"] == [
        {"scenarioFiredEventId": "sfe-1", "resolutionCode": "INDETERMINATE"}
    ]
    assert isinstance(result.parsed, AlertsError2)
    assert result.parsed.message == "backend validation failed"


def test_workflows_api_claim_workflow_tasks_selected_parses_xml_unexpected_status() -> None:
    from sasvi.api.workflows import WorkflowsAPI

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/processes/tasks/claimed"
        return httpx2.Response(
            500,
            text=(
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<error errorCode="84072" httpStatusCode="500" '
                'id="sviDatahubWorkflowErrorClaimFailedtoclaimMultiselect">'
                "<details><detail>"
                "path: /svi-datahub/workflows/processes/tasks/claimed"
                "</detail></details>"
                "<links/>"
                "<message>"
                "Workflow tasks were not claimed for the following task IDs: [task-1]"
                "</message>"
                "<version>2</version>"
                "</error>"
            ),
        )

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    api = WorkflowsAPI(client)
    result = api.claim_workflow_tasks_selected(
        assignee="sas.cli",
        body=SelectionRep(resources=["task-1"], version=1),
    )

    assert isinstance(result, WorkflowError2)
    assert result.error_code == 84072
    assert result.message == "Workflow tasks were not claimed for the following task IDs: [task-1]"


def test_workflows_api_release_workflow_task_parses_xml_unexpected_status() -> None:
    from sasvi.api.workflows import WorkflowsAPI

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PUT"
        assert request.url.path == "/processes/tasks/tasks/task-1/claimReleased"
        return httpx2.Response(
            500,
            text=(
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<error errorCode="84099" httpStatusCode="500" '
                'id="sviDatahubWorkflowErrorReleaseFailed">'
                "<details><detail>"
                "path: /svi-datahub/workflows/processes/tasks/tasks/task-1/claimReleased"
                "</detail></details>"
                "<links/>"
                "<message>"
                "The task could not be released."
                "</message>"
                "<version>2</version>"
                "</error>"
            ),
        )

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    api = WorkflowsAPI(client)
    result = api.update_claim_released_workflow_task(task_id="task-1")

    assert isinstance(result, WorkflowError2)
    assert result.error_code == 84099
    assert result.message == "The task could not be released."


def test_workflows_api_delete_workflow_process_parses_xml_unexpected_status() -> None:
    from sasvi.api.workflows import WorkflowsAPI

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "DELETE"
        assert request.url.path == "/processes/processes/process-1"
        return httpx2.Response(
            500,
            text=(
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<error errorCode="84050" httpStatusCode="500" '
                'id="sviDatahubWorkflowErrorCancelFailed">'
                "<details><detail>"
                "path: /svi-datahub/workflows/processes/processes/process-1"
                "</detail></details>"
                "<links/>"
                "<message>"
                "The workflow process could not be canceled."
                "</message>"
                "<version>2</version>"
                "</error>"
            ),
        )

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    api = WorkflowsAPI(client)
    result = api.delete_workflow_process(process_id="process-1")

    assert isinstance(result, WorkflowError2)
    assert result.error_code == 84050
    assert result.message == "The workflow process could not be canceled."


def test_search_public_defaults_use_none_not_unset() -> None:
    paths_signature = inspect.signature(Search.paths_from)
    highlight_signature = inspect.signature(Search.explain_match)

    assert paths_signature.parameters["next_level"].default is None
    assert highlight_signature.parameters["child_entity_highlighting_parameters"].default is None


def test_domain_modules_export_curated_handwritten_types() -> None:
    from sasvi.admin import __all__ as admin_all
    from sasvi.reference_lists import __all__ as reference_list_all
    from sasvi.search import __all__ as search_all
    from sasvi.workflows import __all__ as workflows_all

    assert "SearchTypeRecord" in admin_all
    assert "DataStoreRecord" in admin_all
    assert "ScenarioTagRecord" in admin_all
    assert "ReferenceListItemRecord" in reference_list_all
    assert "PathResults" in search_all
    assert "WorkflowVariable" in workflows_all
    assert "WorkflowTaskAction" in workflows_all
    assert "WorkflowTaskActionVariable" in workflows_all


def test_workflows_service_returns_bound_tasks() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    task = service.tasks.get(task_id="task-1")

    assert task is not None

    task.assign("new-owner")
    task.complete(action=ActionRep(id="approve"))

    assert task.assignee == "new-owner"
    # Assign forwards a minimal WorkflowTaskRep body carrying only the assignee.
    claim_call = next(kwargs for name, kwargs in api.calls if name == "update_claim_workflow_task")
    assert claim_call["task_id"] == "task-1"
    assert isinstance(claim_call["body"], WorkflowTaskRep)
    assert claim_call["body"].assignee == "new-owner"
    # Complete forwards the task id and the action payload untouched.
    complete_call = next(
        kwargs for name, kwargs in api.calls if name == "update_complete_workflow_task"
    )
    assert complete_call["task_id"] == "task-1"
    assert isinstance(complete_call["body"], ActionRep)


def test_workflow_task_actions_are_curated_and_completable() -> None:
    api = FakeWorkflowsAPI()
    api.snapshot.actions = [
        ActionRep(
            id="taskOption1",
            name="Close Investigation",
            entity_field_variables=[
                VariableRep(
                    id="investigation_status",
                    name="investigation_status",
                    label="Investigation Status",
                    type_="REFERENCE_DATA",
                    value="COMPLETED",
                    default_value="",
                ),
                VariableRep(
                    id="manager_review_required",
                    name="manager_review_required",
                    label="Manager Review Required",
                    type_="REFERENCE_DATA",
                    value="N",
                    default_value="",
                ),
            ],
            process_variables=[
                VariableRep(
                    id="WorkflowVariable2",
                    name="WF_INVESTIGATION_STATUS",
                    label="WF_INVESTIGATION_STATUS",
                    type_="STRING",
                    value="COMPLETED",
                    default_value="",
                )
            ],
            page_prompt={"defaults": [{"name": "close-investigation-page", "id": "page-1"}]},
        )
    ]
    service = WorkflowsService(workflows_api=cast(Any, api))

    task = service.tasks.get(task_id="task-1")

    assert task is not None
    assert repr(task.actions[0]) == (
        "WorkflowTaskAction("
        "id='taskOption1', name='Close Investigation', entity_fields=2, "
        "process_variables=1, page_prompts=['close-investigation-page'])"
    )
    assert task.actions[0].entity_field_variables[0].label == "Investigation Status"
    assert task.actions[0].process_variables[0].name == "WF_INVESTIGATION_STATUS"
    assert task.actions[0].required_inputs == []

    task.complete(action=task.actions[0])

    assert "update_complete_workflow_task" in [name for name, _ in api.calls]
    complete_call = next(
        kwargs for name, kwargs in api.calls if name == "update_complete_workflow_task"
    )
    assert complete_call["body"] is task.actions[0].raw


def test_workflow_task_complete_applies_document_field_values_after_completion() -> None:
    events: list[str] = []

    class FakeDocument:
        def __init__(self) -> None:
            self.updates: list[dict[str, Any]] = []

        def update(self, mapping: dict[str, Any]) -> FakeDocument:
            events.append("document.update")
            self.updates.append(dict(mapping))
            return self

    class FakeDocuments:
        def __init__(self, document: FakeDocument) -> None:
            self.document = document
            self.calls: list[tuple[str, str]] = []

        def get(self, *, entity_type_name: str, document_id: str) -> FakeDocument | None:
            self.calls.append((entity_type_name, document_id))
            return self.document

    api = FakeWorkflowsAPI()
    original_complete = api.update_complete_workflow_task

    def tracked_complete(**kwargs: Any) -> object:
        events.append("task.complete")
        return original_complete(**kwargs)

    api.update_complete_workflow_task = tracked_complete  # type: ignore[method-assign]
    api.snapshot.entity_name = "investigation"
    api.snapshot.entity_instance_id = "4"
    api.snapshot.actions = [ActionRep(id="taskOption1632731221364", name="Manager Review Required")]
    document = FakeDocument()
    documents = FakeDocuments(document)
    service = WorkflowsService(workflows_api=cast(Any, api), documents=cast(Any, documents))

    task = service.tasks.get(task_id="task-1")

    assert task is not None

    task.complete(
        action=task.actions[0],
        document_field_values={
            "manager_review_owner": '[{"id":"sas","type":"user"}]',
            "manager_review_summary": "<p>This is a manager summary</p>",
        },
    )

    complete_call = next(
        kwargs for name, kwargs in api.calls if name == "update_complete_workflow_task"
    )
    assert complete_call["body"] is task.actions[0].raw
    assert documents.calls == [("investigation", "4")]
    assert document.updates == [
        {
            "manager_review_owner": '[{"id":"sas","type":"user"}]',
            "manager_review_summary": "<p>This is a manager summary</p>",
        }
    ]
    assert events == ["task.complete", "document.update"]


def test_document_update_serializes_user_group_field_values() -> None:
    class UserGroupDocumentsAPI(FakeAlertDocumentsAPI):
        def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
            self._record("get_stored_object_by_name", kwargs)
            return EntityType(
                name=kwargs["name"],
                type_="MANAGED",
                fields=[
                    EntityTypeField(
                        name="manager_review_owner",
                        data_type="STRING",
                        logical_data_type="USER_GROUP",
                    ),
                    EntityTypeField(
                        name="manager_review_watchers",
                        data_type="STRING",
                        logical_data_type="USER_GROUP",
                        allow_multiple_selections=True,
                    ),
                ],
            )

    api = UserGroupDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="investigation", document_id="4")

    assert document is not None

    document.update({
        "manager_review_owner": UserRef("sas"),
        "manager_review_watchers": [UserRef("analyst"), GroupRef("reviewers")],
    })

    patch_call = next(kwargs for name, kwargs in api.calls if name == "patch_document")
    operations = patch_call["body"]
    assert [operation.value for operation in operations] == [
        '[{"id":"sas","type":"user"}]',
        '[{"id":"analyst","type":"user"},{"id":"reviewers","type":"group"}]',
    ]


def test_document_update_serializes_user_group_data_type_fields() -> None:
    class UserGroupDocumentsAPI(FakeAlertDocumentsAPI):
        def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
            self._record("get_stored_object_by_name", kwargs)
            return EntityType(
                name=kwargs["name"],
                type_="MANAGED",
                fields=[
                    EntityTypeField(
                        name="assigned_to",
                        data_type="USER_GROUP",
                    ),
                    EntityTypeField(
                        name="assigned_watchers",
                        data_type="USER_GROUP",
                        allow_multiple_selections=True,
                    ),
                ],
            )

    api = UserGroupDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="task", document_id="4")

    assert document is not None

    document.update({
        "assigned_to": UserRef("sas"),
        "assigned_watchers": [UserRef("analyst"), GroupRef("reviewers")],
    })

    patch_call = next(kwargs for name, kwargs in api.calls if name == "patch_document")
    operations = patch_call["body"]
    assert [operation.value for operation in operations] == [
        '[{"id":"sas","type":"user"}]',
        '[{"id":"analyst","type":"user"},{"id":"reviewers","type":"group"}]',
    ]


def test_workflow_action_overrides_serialize_user_group_values() -> None:
    api = FakeWorkflowsAPI()
    api.snapshot.actions = [
        ActionRep(
            id="taskOption1",
            name="Assign Reviewer",
            entity_field_variables=[
                VariableRep(
                    id="manager_review_owner",
                    name="manager_review_owner",
                    label="Manager Review Owner",
                    type_="USER_GROUP",
                    value="",
                    default_value="",
                )
            ],
        )
    ]
    service = WorkflowsService(workflows_api=cast(Any, api))

    task = service.tasks.get(task_id="task-1")

    assert task is not None

    task.complete(
        action=task.actions[0],
        entity_field_values={"manager_review_owner": UserRef("sas")},
    )

    complete_call = next(
        kwargs for name, kwargs in api.calls if name == "update_complete_workflow_task"
    )
    # The body must be an ActionRep, or the generated operation sends
    # no body at all and the override is silently lost.
    assert isinstance(complete_call["body"], ActionRep)
    assert complete_call["body"].to_dict()["entityFieldVariables"][0]["value"] == (
        '[{"id":"sas","type":"user"}]'
    )


def test_workflow_task_complete_accepts_prompt_field_values_alias() -> None:
    class FakeDocument:
        def __init__(self) -> None:
            self.updates: list[dict[str, Any]] = []

        def update(self, mapping: dict[str, Any]) -> FakeDocument:
            self.updates.append(dict(mapping))
            return self

    class FakeDocuments:
        def __init__(self, document: FakeDocument) -> None:
            self.document = document

        def get(self, *, entity_type_name: str, document_id: str) -> FakeDocument | None:
            return self.document

    api = FakeWorkflowsAPI()
    api.snapshot.entity_name = "investigation"
    api.snapshot.entity_instance_id = "4"
    api.snapshot.actions = [ActionRep(id="taskOption1632731221364", name="Manager Review Required")]
    document = FakeDocument()
    service = WorkflowsService(
        workflows_api=cast(Any, api),
        documents=cast(Any, FakeDocuments(document)),
    )

    task = service.tasks.get(task_id="task-1")

    assert task is not None

    task.complete(
        action=task.actions[0],
        prompt_field_values={"manager_review_summary": "<p>legacy alias</p>"},
    )

    assert document.updates == [{"manager_review_summary": "<p>legacy alias</p>"}]


def test_workflow_task_complete_rejects_both_document_field_value_inputs() -> None:
    api = FakeWorkflowsAPI()
    task = WorkflowsService(workflows_api=cast(Any, api)).tasks.get(task_id="task-1")

    assert task is not None

    try:
        task.complete(
            action=ActionRep(id="approve"),
            document_field_values={"status": "DONE"},
            prompt_field_values={"legacy_status": "DONE"},
        )
    except WorkflowOperationError as exc:
        assert "either document_field_values or prompt_field_values" in str(exc)
    else:
        raise AssertionError("Expected conflicting document field inputs to raise")


def test_workflows_service_returns_curated_definitions() -> None:
    workflows_api = FakeWorkflowsAPI()
    config = ConfigDomain(
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        sand_api=cast(Any, FakeSandAPI()),
        alerts_api=cast(Any, FakeAlertsAPI()),
        workflows_api=cast(Any, workflows_api),
    )

    definition = config.workflows.list(limit=1)[0]

    # Snake_case attribute reads resolve against the real WorkflowRep model
    # (entity_name / entity_label / user_defined_process_variables), not a
    # camelCase-dict fallback.
    assert definition.entity_label == "Investigation"
    assert definition.entity_name == "investigation"
    assert definition.variables[0].name == "WF_OWNER"
    assert definition.to_dict()["entity_name"] == "investigation"
    assert definition.raw_dict()["entityLabel"] == "Investigation"
    assert not hasattr(definition, "snapshot")
    assert "WorkflowDefinition(" in repr(definition)
    assert workflows_api.calls == [("get_workflows", {"start": 0, "limit": 1})]


def test_workflows_service_lists_active_instances_by_default() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instance = service.list(limit=1)[0]

    assert instance.id == "process-1"
    assert instance.state == "RUNNING"
    assert instance.is_active is True
    # The active view forwards paging straight through to the generated op.
    assert api.calls[-1] == ("get_active_workflow_processes", {"start": 0, "limit": 1})


def test_workflows_service_lists_completed_instances() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instances = service.list(filter="completed", limit=5)

    # The running process-1 has history rows too; it must not be listed.
    assert [instance.id for instance in instances] == ["process-2"]
    instance = instances[0]
    assert instance.state == "COMPLETE"
    assert instance.is_completed is True
    assert instance.is_canceled is False
    # The view is the process collection filtered on state, not process history.
    assert api.calls == [
        ("get_workflow_processes", {"start": 0, "limit": 5, "filter_": "eq(state,'COMPLETE')"})
    ]
    assert instance.completed_at == datetime(2026, 3, 11, 11, 0, tzinfo=timezone.utc)


def test_workflows_service_gets_instance_by_id() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instance = service.get(instance_id="process-1")

    assert instance is not None
    assert instance.workflow_definition_id == "wf-1"
    assert api.calls == [("get_workflow_process", {"process_id": "process-1"})]


def test_workflow_instance_refresh_rehydrates_thin_start_response() -> None:
    class ThinStartAPI(FakeWorkflowsAPI):
        def start_workflow_process_by_name(self, **kwargs: Any) -> object:
            self._record("start_workflow_process_by_name", kwargs)
            return type("Collection", (), {"items": [{"id": "process-1"}]})()

    api = ThinStartAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instance = service.start(workflow_name="person_verification_workflow", body={})

    assert instance.workflow_name is None
    refreshed = instance.refresh()

    assert refreshed.workflow_name == "person_verification_workflow"
    assert refreshed.workflow_definition_id == "wf-1"
    assert [name for name, _ in api.calls] == [
        "start_workflow_process_by_name",
        "get_workflow_process",
    ]


def test_workflow_instance_cancel_calls_delete_process() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instance = service.get(instance_id="process-1")

    assert instance is not None
    instance.cancel()

    assert [name for name, _ in api.calls] == [
        "get_workflow_process",
        "delete_workflow_process",
    ]


def test_workflows_service_cancel_calls_delete_process() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    service.cancel(instance_id="process-1")

    assert api.calls == [("delete_workflow_process", {"process_id": "process-1"})]


def test_workflows_service_starts_process_by_name_with_raw_body() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instance = service.start(
        workflow_name="person_verification_workflow",
        body={"entityInstanceId": "person-1"},
    )

    assert instance.id == "process-1"
    op_name, forwarded = api.calls[-1]
    assert op_name == "start_workflow_process_by_name"
    assert forwarded["workflow_name"] == "person_verification_workflow"
    # The raw body is normalized to a list of WorkflowInstanceContextRep before
    # being forwarded to the generated op.
    context = forwarded["body"][0]
    assert isinstance(context, WorkflowInstanceContextRep)
    assert context.entity_instance_id == "person-1"


def test_workflows_service_start_accepts_document_id() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    service.start(
        workflow_name="investigation_workflow",
        document_id="person-1",
    )

    payload = api.calls[-1][1]["body"][0]
    assert isinstance(payload, WorkflowInstanceContextRep)
    assert payload.entity_instance_id == "person-1"
    assert payload.additional_properties["entityTypeName"] == "investigation"


def test_workflows_service_start_accepts_workflow_document_ref() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    service.start(
        workflow_name="investigation_workflow",
        document_ref=WorkflowDocumentRef(entity_type_name="investigation", document_id="person-1"),
    )

    payload = api.calls[-1][1]["body"][0]
    assert isinstance(payload, WorkflowInstanceContextRep)
    assert payload.entity_instance_id == "person-1"
    assert payload.additional_properties["entityTypeName"] == "investigation"


def test_workflows_service_start_merges_variables_with_document_id() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    service.start(
        workflow_name="investigation_workflow",
        document_id="person-1",
        variables={"WF_OWNER": "sas"},
    )

    payload = api.calls[-1][1]["body"][0]
    assert isinstance(payload, WorkflowInstanceContextRep)
    assert payload.variables is not None
    assert payload.variables.to_dict() == {"WF_OWNER": "sas"}


def test_workflows_service_returns_none_for_missing_task_error() -> None:
    class MissingTaskAPI(FakeWorkflowsAPI):
        def get_workflow_task(self, **kwargs: Any) -> WorkflowError2:
            self._record("get_workflow_task", kwargs)
            return WorkflowError2(http_status_code=404, version=2, message="missing")

    service = WorkflowsService(workflows_api=cast(Any, MissingTaskAPI()))

    assert service.tasks.get(task_id="missing") is None


def test_workflow_task_assign_raises_workflow_error() -> None:
    class FailingAssignAPI(FakeWorkflowsAPI):
        def update_claim_workflow_task(self, **kwargs: Any) -> WorkflowError2:
            self._record("update_claim_workflow_task", kwargs)
            return WorkflowError2(http_status_code=400, version=2, message="cannot assign")

    service = WorkflowsService(workflows_api=cast(Any, FailingAssignAPI()))
    task = service.tasks.get(task_id="task-1")

    assert task is not None

    try:
        task.assign("new-owner")
    except WorkflowOperationError as exc:
        assert "cannot assign" in str(exc)
    else:
        raise AssertionError("Expected workflow assignment failure to raise")


def test_workflow_task_claim_fetches_full_snapshot_before_update() -> None:
    class PartialTaskAPI(FakeWorkflowsAPI):
        def __init__(self) -> None:
            super().__init__()
            self.partial_snapshot = WorkflowTaskRep(id="task-1", name="Investigate party")
            self.full_snapshot = WorkflowTaskRep(
                id="task-1",
                name="Investigate party",
                assignee="sas",
                version=1,
                process_instance_id="process-1",
            )

        def get_workflow_tasks(self, **kwargs: Any) -> Any:
            self._record("get_workflow_tasks", kwargs)
            return type("Collection", (), {"items": [self.partial_snapshot]})()

        def get_workflow_task(self, **kwargs: Any) -> object:
            self._record("get_workflow_task", kwargs)
            return self.full_snapshot

        def update_claim_workflow_task(self, **kwargs: Any) -> object:
            self._record("update_claim_workflow_task", kwargs)
            body = kwargs["body"]
            assert isinstance(body, WorkflowTaskRep)
            assert body.assignee == "sas"
            assert body.actions.__class__.__name__ == "Unset"
            assert body.id.__class__.__name__ == "Unset"
            return None

    api = PartialTaskAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    task = service.tasks.list(limit=1)[0]
    claimed = task.claim()

    assert claimed.assignee == "sas"
    assert [name for name, _ in api.calls] == [
        "get_workflow_tasks",
        "get_workflow_task",
        "update_claim_workflow_task",
        "get_workflow_task",
    ]


def test_claim_workflow_task_uses_json_content_type_and_minimal_body() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "PUT"
        assert request.url.path == "/processes/tasks/tasks/task-1/claimed"
        assert request.headers["Content-Type"] == "application/json"
        assert json.loads(request.read()) == {"assignee": "sas"}
        return httpx2.Response(204, content=b"")

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = claim_workflow_task_op.sync(
        client=client,
        task_id="task-1",
        body=WorkflowTaskRep(assignee="sas"),
    )

    assert result is None


def test_start_workflow_process_by_name_accepts_context_list_on_python_314() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/processes/workflowName/investigation_workflow"
        assert request.headers["Content-Type"] == "application/json"
        assert json.loads(request.read()) == [{"entityInstanceId": "person-1"}]
        return httpx2.Response(200, json={"items": [{"id": "process-1"}]})

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = start_workflow_process_by_name_op.sync(
        client=client,
        workflow_name="investigation_workflow",
        body=[WorkflowInstanceContextRep(entity_instance_id="person-1")],
    )

    assert result is not None


def test_start_workflow_process_by_name_parses_xml_duplicate_instance_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/processes/workflowName/investigation_workflow"
        return httpx2.Response(
            400,
            text=(
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<error errorCode="84051" httpStatusCode="400" '
                'id="sviDatahubWorkflowErrorAlreadyRunning">'
                "<details><detail>"
                "path: /svi-datahub/workflows/processes/workflowName/investigation_workflow"
                "</detail></details>"
                "<links/>"
                "<message>"
                "A workflow instance for this workflow is already running on the entity."
                "</message>"
                "<version>2</version>"
                "</error>"
            ),
        )

    client = GeneratedWorkflowsClient(
        base_url="https://viya.example.test",
        raise_on_unexpected_status=True,
    ).set_httpx_client(
        httpx2.Client(
            base_url="https://viya.example.test",
            transport=httpx2.MockTransport(handler),
        )
    )

    result = start_workflow_process_by_name_op.sync(
        client=client,
        workflow_name="investigation_workflow",
        body=[WorkflowInstanceContextRep(entity_instance_id="person-1")],
    )

    assert isinstance(result, WorkflowError2)
    assert result.error_code == 84051
    assert result.message == (
        "A workflow instance for this workflow is already running on the entity."
    )


def test_workflow_task_claim_uses_current_username_fallback() -> None:
    class ClaimAPI(FakeWorkflowsAPI):
        def update_claim_workflow_task(self, **kwargs: Any) -> object:
            self._record("update_claim_workflow_task", kwargs)
            body = kwargs["body"]
            assert isinstance(body, WorkflowTaskRep)
            assert body.assignee == "sas"
            return None

    api = ClaimAPI()
    api.snapshot = WorkflowTaskRep(id="task-1", name="Investigate party")
    service = WorkflowsService(workflows_api=cast(Any, api), current_username="sas")

    task = service.tasks.get(task_id="task-1")

    assert task is not None
    claimed = task.claim()

    assert claimed.id == "task-1"
    assert [name for name, _ in api.calls] == [
        "get_workflow_task",
        "update_claim_workflow_task",
        "get_workflow_task",
    ]


def test_workflow_task_release_uses_standard_endpoint() -> None:
    api = FakeWorkflowsAPI()
    api.snapshot.assignee = "sas"
    service = WorkflowsService(workflows_api=cast(Any, api))

    task = service.tasks.get(task_id="task-1")

    assert task is not None
    released = task.release()

    assert released.assignee is None
    assert [name for name, _ in api.calls] == [
        "get_workflow_task",
        "update_claim_released_workflow_task",
        "get_workflow_task",
    ]


def test_workflow_task_release_uses_administrator_endpoint() -> None:
    api = FakeWorkflowsAPI()
    api.snapshot.assignee = "other-user"
    service = WorkflowsService(workflows_api=cast(Any, api))

    task = service.tasks.get(task_id="task-1")

    assert task is not None
    released = task.release(administrator=True)

    assert released.assignee is None
    assert [name for name, _ in api.calls] == [
        "get_workflow_task",
        "update_claim_released_by_administrator_workflow_task",
        "get_workflow_task",
    ]


def test_workflow_instance_can_list_current_tasks_and_history() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    instance = service.get(instance_id="process-1")

    assert instance is not None

    tasks = instance.current_tasks()
    workable_tasks = instance.current_tasks(include_only_workable_tasks=True)
    history = service.list(filter="completed", limit=1)[0].history()

    assert [task.id for task in tasks] == ["task-1"]
    assert workable_tasks == []
    assert history[0].process_instance_id == "process-2"
    assert history[0].task_name == "Review"


def test_document_can_list_current_workflow_tasks() -> None:
    workflows_api = FakeWorkflowsAPI()
    documents = DocumentCollection(
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        workflows_api=cast(Any, workflows_api),
        current_username="sas",
    )

    document = documents.get(entity_type_name="person", document_id="person-1")

    assert document is not None

    tasks = document.current_tasks()

    assert [task.id for task in tasks] == ["task-1"]
    assert workflows_api.calls[-1] == (
        "get_workflow_tasks",
        {
            "start": 0,
            "limit": 100,  # Pages with list_all's batch size
            "include_only_workable_tasks": False,
            "filter_": "and(eq(entityName,'person'),eq(entityInstanceId,'person-1'))",
        },
    )


def test_document_current_tasks_requires_workflows_support() -> None:
    documents = DocumentCollection(datahub_api=cast(Any, FakeAlertDocumentsAPI()))

    document = documents.get(entity_type_name="person", document_id="person-1")

    assert document is not None

    try:
        document.current_tasks()
    except DocumentRuntimeError as exc:
        assert "requires workflows support" in str(exc)
    else:
        raise AssertionError("Expected workflow-less document task lookup to fail")


def test_relationship_types_service_parses_collection_payloads() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/admin/relationships"
        assert request.url.params["type"] == "LINK"
        return httpx2.Response(
            200,
            json=[
                {"name": "owns", "label": "Owns", "type": "LINK"},
                {
                    "name": "manages",
                    "label": "Manages",
                    "type": "LINK",
                    "cardinality": "MANY_TO_ONE",
                    "fromObjectName": "person",
                    "toObjectName": "organisation",
                    "fields": [
                        {
                            "name": "role",
                            "label": "Role",
                            "dataType": "STRING",
                            "required": True,
                        }
                    ],
                },
            ],
        )

    transport = httpx2.MockTransport(handler)
    generated_client = type(
        "ClientShim",
        (),
        {
            "raise_on_unexpected_status": True,
            "get_httpx_client": lambda self: httpx2.Client(
                base_url="https://viya.example.test",
                transport=transport,
            ),
        },
    )()
    datahub_api = type("DatahubAPIShim", (), {"_client": generated_client})()

    service = RelationshipTypesService(datahub_api=datahub_api)
    relationship_types = service.list(type_="LINK")

    assert [relationship_type.name for relationship_type in relationship_types] == [
        "owns",
        "manages",
    ]
    assert repr(relationship_types[0]) == (
        "RelationshipType(name='owns', label='Owns', type='LINK', fields=0)"
    )
    assert relationship_types[1].cardinality == "MANY_TO_ONE"
    assert relationship_types[1].from_object_name == "person"
    assert relationship_types[1].to_object_name == "organisation"
    assert repr(relationship_types[1]) == (
        "RelationshipType("
        "name='manages', label='Manages', type='LINK', "
        "cardinality='MANY_TO_ONE', direction='person -> organisation', fields=1)"
    )
    assert len(relationship_types[1].fields) == 1
    assert repr(relationship_types[1].fields[0]) == (
        "RelationshipTypeField(name='role', label='Role', data_type='STRING', required=True)"
    )


def test_relationship_types_service_can_filter_for_one_entity_type() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/admin/relationships"
        return httpx2.Response(
            200,
            json=[
                {
                    "name": "manages",
                    "label": "Manages",
                    "type": "LINK",
                    "fromObjectName": "person",
                    "toObjectName": "organisation",
                },
                {
                    "name": "owns_account",
                    "label": "Owns Account",
                    "type": "LINK",
                    "fromObjectName": "customer",
                    "toObjectName": "account",
                },
                {
                    "name": "reports_to",
                    "label": "Reports To",
                    "type": "LINK",
                    "fromObjectName": "employee",
                    "toObjectName": "person",
                },
            ],
        )

    transport = httpx2.MockTransport(handler)
    generated_client = type(
        "ClientShim",
        (),
        {
            "raise_on_unexpected_status": True,
            "get_httpx_client": lambda self: httpx2.Client(
                base_url="https://viya.example.test",
                transport=transport,
            ),
        },
    )()
    datahub_api = type("DatahubAPIShim", (), {"_client": generated_client})()

    service = RelationshipTypesService(datahub_api=datahub_api)

    relationships = service.for_entity_type(entity_type_name="person")

    assert [relationship.name for relationship in relationships] == [
        "manages",
        "reports_to",
    ]


def test_relationship_types_service_can_filter_for_entity_pair() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/admin/relationships"
        return httpx2.Response(
            200,
            json=[
                {
                    "name": "manages",
                    "label": "Manages",
                    "type": "LINK",
                    "fromObjectName": "person",
                    "toObjectName": "organisation",
                },
                {
                    "name": "reports_to",
                    "label": "Reports To",
                    "type": "LINK",
                    "fromObjectName": "employee",
                    "toObjectName": "person",
                },
                {
                    "name": "mentors",
                    "label": "Mentors",
                    "type": "LINK",
                    "fromObjectName": "person",
                    "toObjectName": "person",
                },
            ],
        )

    transport = httpx2.MockTransport(handler)
    generated_client = type(
        "ClientShim",
        (),
        {
            "raise_on_unexpected_status": True,
            "get_httpx_client": lambda self: httpx2.Client(
                base_url="https://viya.example.test",
                transport=transport,
            ),
        },
    )()
    datahub_api = type("DatahubAPIShim", (), {"_client": generated_client})()

    service = RelationshipTypesService(datahub_api=datahub_api)

    relationships = service.for_entity_type(
        entity_type_name="person",
        other_entity_type_name="organisation",
    )

    assert [relationship.name for relationship in relationships] == ["manages"]
    assert relationships[0].other_entity_type_name("person") == "organisation"
    assert relationships[0].other_entity_type_label("person") is None


def test_relationship_type_record_can_report_other_entity_type() -> None:
    record = RelationshipTypeRecord(
        RelationshipType.from_dict({
            "name": "manages",
            "label": "Manages",
            "type": "LINK",
            "fromObjectName": "person",
            "fromObjectLabel": "Person",
            "toObjectName": "organisation",
            "toObjectLabel": "Organisation",
        })
    )

    assert record.other_entity_type_name("person") == "organisation"
    assert record.other_entity_type_label("person") == "Organisation"
    assert record.other_entity_type_name("organisation") == "person"
    assert record.other_entity_type_label("organisation") == "Person"
    assert record.other_entity_type_name("alert") is None


def test_relationship_type_record_repr_hides_generated_unset_noise() -> None:
    record = RelationshipTypeRecord(
        RelationshipType.from_dict({
            "id": 101201,
            "label": "Alert to Alerted Object",
            "name": "alert_alertedObject",
            "systemReserved": True,
            "historyEnabled": False,
            "reverseName": "alert_alertedObjec_rev",
            "reverseLabel": "Alerted Object to Alert",
            "fromObjectName": "alerts",
            "fromObjectLabel": "Alert",
            "required": False,
            "cardinality": "MANY_TO_ONE",
            "type": "LINK",
            "symmetric": False,
            "managed": False,
            "toObjectTypeFieldName": "actionable_entity_type_nm",
            "joinKeyFieldName": "actionable_entity_id",
        })
    )

    rendered = repr(record)

    assert rendered == (
        "RelationshipType("
        "name='alert_alertedObject', label='Alert to Alerted Object', "
        "type='LINK', cardinality='MANY_TO_ONE', "
        "direction='alerts -> dynamic(actionable_entity_type_nm)', "
        "join_key='actionable_entity_id', fields=0)"
    )
    assert "Unset" not in rendered
    assert "0x" not in rendered


def test_search_service_summary_returns_hits_and_hydrates() -> None:
    search = Search(
        sand_api=FakeSandAPI(),
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    results = search.text("alice").types("Person").summary()

    assert isinstance(results, SearchResults)
    assert [item.label for item in results] == ["Alert 1", "Alice"]
    assert results.total == 2
    assert results[0].fields == {"status": "OPEN"}
    assert results[0].hydrate() == "alerts:alert-1"
    assert results[1].hydrate() == "Person:person-1"

    refs = results.to_refs()
    assert [ref.label for ref in refs] == ["Alert 1", "Alice"]
    assert refs[0].hydrate() == "alerts:alert-1"
    assert results.hydrate_all() == ["alerts:alert-1", "Person:person-1"]


def test_search_service_table_combines_filters() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    results = (
        search
        .query(Q.ids(("Person", "person-1")))
        .filter(F.term("status", "ACTIVE", object_type="Person") & F.range("score", gte=90))
        .table()
    )

    assert [item.label for item in results] == ["Alice"]
    assert results[0].fields == {"status": "ACTIVE", "score": 99}

    search_call = sand_api.calls[0]
    body = search_call[1]["body"]
    assert body.query is not None
    assert body.query.to_dict() == {
        "type": "object",
        "objectIds": [{"type": "Person", "id": "person-1"}],
    }
    assert body.filter_ is not None
    assert body.filter_.to_dict() == {
        "type": "and",
        "filters": [
            {"type": "terms", "field": "status", "objectType": "Person", "terms": ["ACTIVE"]},
            {"type": "range", "field": "score", "gte": 90.0},
        ],
    }


def test_search_dsl_compiles_query_and_filter_discriminators() -> None:
    Search(
        sand_api=FakeSandAPI(),
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    assert Q.text("alice").to_payload() == {
        "type": "text",
        "language": "lucene",
        "text": "alice",
    }
    assert Q.ids(("Person", "person-1")).to_payload() == {
        "type": "object",
        "objectIds": [{"type": "Person", "id": "person-1"}],
    }
    assert F.term("status", "ACTIVE").to_payload() == {
        "type": "terms",
        "field": "status",
        "terms": ["ACTIVE"],
    }


def test_search_service_summary_uses_one_based_start_by_default() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    search.text("alice").summary()

    body = sand_api.calls[0][1]["body"]
    visualizations = cast(Any, body.visualizations).additional_properties
    request = next(iter(visualizations.values()))
    if hasattr(request, "start"):
        assert request.start == 1
    else:
        assert cast(dict[str, Any], request)["start"] == 1


def test_search_service_count_and_graph_family_dispatch() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    person_search = search.text("alice").types("Person")

    hits = person_search.count()
    facets = person_search.facets(facet_types="Person")
    graph = person_search.around_graph(vertex_types="Person")
    traversal = person_search.expand_graph(depth=2)
    paths = person_search.paths_from(("Person", "person-1"))
    related = person_search.connect_to(search.text("bob"), hops=2)
    highlighting = person_search.explain_match(("Person", "person-1"))

    assert hits == 3
    assert facets.mode == "filter"
    assert graph.edges == []
    assert traversal.vertices == []
    assert paths.count == 0
    assert related.count == 0
    assert highlighting.id == "person-1"

    assert [name for name, _ in sand_api.calls] == [
        "search",
        "search",
        "graph_search",
        "graph_traversal",
        "paths_search",
        "related_objects_search",
        "highlight",
    ]


def test_search_root_composes_queries_filters_and_excludes() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    search.text("alice").query(Q.compound("case-review")).filter(
        F.term("status", "ACTIVE")
    ).exclude(F.term("archived", True)).summary()

    body = sand_api.calls[0][1]["body"]
    assert body.query is not None
    assert body.query.to_dict() == {
        "type": "and",
        "queries": [
            {"type": "text", "language": "lucene", "text": "alice"},
            {"type": "compound", "compoundValues": ["case-review"]},
        ],
    }
    assert body.filter_ is not None
    assert body.filter_.to_dict() == {
        "type": "and",
        "filters": [
            {"type": "terms", "field": "status", "terms": ["ACTIVE"]},
            {"type": "not", "filter": {"type": "terms", "field": "archived", "terms": ["true"]}},
        ],
    }


def test_search_pattern_compiles_hop_bounded_paths() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    (
        search
        .pattern()
        .start("employee")
        .query(Q.text("Marilyn"))
        .within_hops(3)
        .to("invoice")
        .filter(F.range("amount", lt=500_000))
        .find_paths()
    )

    body = sand_api.calls[0][1]["body"]
    assert body.start_types == ["employee"]
    assert body.end_types == ["invoice"]
    assert body.hops == 3
    assert body.start_query is not None
    assert body.start_query.to_dict() == {
        "type": "text",
        "language": "lucene",
        "text": "Marilyn",
    }
    assert body.end_query is not None
    assert body.end_query.to_dict() == {
        "type": "text",
        "language": "lucene",
        "text": "*:*",
    }
    assert body.end_filter is not None
    assert body.end_filter.to_dict() == {"type": "range", "field": "amount", "lt": 500000.0}


def test_search_pattern_node_term_defaults_object_type() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    (
        search
        .pattern()
        .start("employee")
        .filter(F.term("employee_party_id", "abc", object_type="employee"))
        .within_hops(1)
        .to("invoice")
        .filter(F.range("amount", lt=500_000))
        .find_paths()
    )

    body = sand_api.calls[0][1]["body"]
    assert body.filter_ is not None
    assert body.filter_.to_dict() == {
        "type": "terms",
        "field": "employee_party_id",
        "terms": ["abc"],
        "objectType": "employee",
    }


def test_search_pattern_one_hop_uses_paths_endpoint() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    (
        search
        .pattern()
        .start("employee")
        .filter(F.term("employee_party_id", "abc", object_type="employee"))
        .within_hops(1)
        .to("invoice")
        .filter(F.range("currency_amount", lt=500_000))
        .find_paths()
    )

    call_name, call_kwargs = sand_api.calls[0]
    assert call_name == "paths_search"
    body = call_kwargs["body"]
    assert body.types == ["employee"]
    assert body.filter_ is not None
    assert body.filter_.to_dict() == {
        "type": "terms",
        "field": "employee_party_id",
        "terms": ["abc"],
        "objectType": "employee",
    }
    assert body.next_level is not None
    assert body.next_level.vertex_types == ["invoice"]
    assert body.next_level.vertex_filter is not None
    assert body.next_level.vertex_filter.to_dict() == {
        "type": "range",
        "field": "currency_amount",
        "lt": 500000.0,
    }


def test_path_collection_is_normalized_into_readable_wrappers() -> None:
    raw = PathCollection.from_dict({
        "count": 1,
        "items": [
            {
                "endpoints": [
                    {
                        "endpointType": "Extended",
                        "type": "invoice",
                        "id": "inv-1",
                        "label": "Invoice 1",
                    },
                    {
                        "endpointType": "Edge",
                        "type": "document_link",
                        "id": "edge-1",
                        "label": "Capture User",
                        "subtype": "invoice__invoice_to_user",
                    },
                    {
                        "endpointType": "Extended",
                        "type": "employee",
                        "id": "emp-1",
                        "label": "Marilyn Jackson",
                    },
                ]
            }
        ],
    })

    paths = _normalize_path_collection(raw)

    assert isinstance(paths, PathResults)
    assert paths.count == 1
    assert repr(paths.items[0]) == "Path(Invoice 1 -> [Capture User] -> Marilyn Jackson)"
    assert paths.items[0].tail is not None
    assert paths.items[0].tail.type == "employee"
    assert paths.items[0].head is not None
    assert paths.items[0].head.type == "invoice"


def test_search_pattern_rejects_exact_hops() -> None:
    search = Search(
        sand_api=FakeSandAPI(),
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    try:
        search.pattern().start("employee").at_hops(2)
    except NotImplementedError as exc:
        assert "Exact-hop" in str(exc)
    else:
        raise AssertionError("Expected exact-hop pattern matching to be rejected")


def test_search_spec_execute_supports_multiple_visualizations() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    response = search.text("alice").execute(
        SearchVisualization.summary(),
        SearchVisualization.facets(),
    )

    assert isinstance(response, SearchResponseSnapshot)
    assert isinstance(response.raw, SearchResponse)
    assert len(response.visualizations) == 2
    # Repr is the clean snapshot, not the raw Unset-littered dump.
    assert "Unset" not in repr(response)
    assert "additional_properties" not in repr(response)


def test_search_service_from_request_overlays_query_and_visualizations() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    raw = SearchRequest.from_dict({
        "version": 3,
        "types": ["alerts"],
        "visualizations": {
            "summary": {"type": "summary", "start": 1, "limit": 10},
        },
    })

    results = search.from_request(raw).text("alice").summary()

    assert isinstance(results, SearchResults)
    body = sand_api.calls[0][1]["body"]
    assert body.query is not None
    assert body.types == ["alerts"]


def test_selection_spec_compiles_include_and_exclude() -> None:
    selection = (
        SelectionSpec()
        .filter(F.term("status", "ACTIVE"))
        .include(ids=[("Person", "person-1")], compound_values=["compound-1"])
        .deselect(query=Q.text("archived"))
    )

    assert selection.to_payload() == {
        "filter": {"type": "terms", "field": "status", "terms": ["ACTIVE"]},
        "include": {
            "objectIds": [{"type": "Person", "id": "person-1"}],
            "compoundValues": ["compound-1"],
        },
        "exclude": {
            "query": {"type": "text", "language": "lucene", "text": "archived"},
        },
    }


def test_document_children_types_and_grouped_listing_are_metadata_driven() -> None:
    api = FakeChildDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))

    document = documents.get(entity_type_name="investigation", document_id="investigation-1")

    assert document is not None
    assert document.children.types() == ["note", "participant"]

    grouped = document.children.list_all()

    assert list(grouped) == ["note", "participant"]
    assert grouped["note"] == []
    assert len(grouped["participant"]) == 1
    assert grouped["participant"][0].fields["name"] == "Alice"


def test_document_checkout_state_uses_current_user_lock_query() -> None:
    api = FakeAlertDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))

    unlocked = documents.get(entity_type_name="investigation", document_id="investigation-1")
    assert unlocked is not None
    assert unlocked.checkout_state() == {
        "is_checked_out_by_me": False,
        "checkout_status": "not_checked_out_by_me",
    }

    api.locked_documents.add(("investigation", "investigation-1"))
    locked = documents.get(entity_type_name="investigation", document_id="investigation-1")
    assert locked is not None
    assert locked.checkout_state() == {
        "is_checked_out_by_me": True,
        "checkout_status": "checked_out_by_me",
    }
    # The lock fields moved off to_dict() onto an explicit fetch.
    payload = locked.checkout_state()
    assert payload["is_checked_out_by_me"] is True
    assert payload["checkout_status"] == "checked_out_by_me"
    assert "is_checked_out_by_me" not in locked.to_dict()

    lock_calls = [kwargs for name, kwargs in api.calls if name == "get_is_document_locked"]
    assert lock_calls
    assert lock_calls[0]["type_"] == "investigation"
    assert lock_calls[0]["id"] == "investigation-1"


def test_document_children_get_create_update_delete_round_trip() -> None:
    api = FakeChildDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="investigation", document_id="investigation-1")

    assert document is not None

    participants = document.children.of("participant")
    child = participants.get(child_id="participant-1")

    assert child is not None
    assert child.fields["role"] == "Subject"

    with pytest.raises(AttributeError, match="not autosavable on ChildDocument"):
        child.role = "Witness"
    child.set_field("role", "Witness")
    refreshed = participants.get(child_id="participant-1")

    assert refreshed is not None
    assert refreshed.fields["role"] == "Witness"

    created = participants.create(
        field_values={"name": "Bob", "role": "Observer"},
        id="participant-2",
    )

    assert created.child_id == "participant-2"
    assert created.fields["name"] == "Bob"
    assert [item.child_id for item in participants.list()] == ["participant-1", "participant-2"]

    participants.delete(child_id="participant-2")

    assert [item.child_id for item in participants.list()] == ["participant-1"]


def test_child_image_create_input_exposes_sdk_and_raw_dicts() -> None:
    image = ChildImageCreateInput(
        file=b"\x89PNG\r\n\x1a\nchild-create",
        name="Picture1.png",
        content_type="image/png",
        category="profile_photo",
        description="profile picture",
        display_order=0,
    )

    payload = image.to_dict()

    assert payload["file"] == {"kind": "bytes", "size": 20}
    assert payload["name"] == "Picture1.png"
    assert payload["content_type"] == "image/png"
    assert image.raw_dict() == {
        "type": "image/png",
        "name": "Picture1.png",
        "category": "profile_photo",
        "description": "profile picture",
        "displayOrder": 0,
    }


def test_document_children_create_with_images_uses_patch_flow_and_binds_uploaded_images() -> None:
    from tests.test_insights import FakeFilesAPI, FakeFoldersAPI

    api = FakeChildDocumentsAPI()
    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    document = documents.get(entity_type_name="investigation", document_id="investigation-1")

    assert document is not None

    created = document.children.of("participant").create(
        field_values={"name": "Bob", "role": "Observer"},
        images=[
            ChildImageCreateInput(
                file=b"\x89PNG\r\n\x1a\nchild-create",
                name="Picture1.png",
                content_type="image/png",
                category="profile_photo",
                description="profile picture",
                display_order=0,
            ),
            {
                "file": b"\x89PNG\r\n\x1a\nchild-create-2",
                "name": "Picture2.png",
                "contentType": "image/png",
                "category": "profile_photo",
                "description": "secondary picture",
                "displayOrder": 1,
            },
        ],
    )

    assert created.child_id == "participant-2"
    assert created.fields["name"] == "Bob"
    assert [item.child_id for item in document.children.of("participant").list()] == [
        "participant-1",
        "participant-2",
    ]

    patch_calls = [kwargs for name, kwargs in api.calls if name == "patch_document"]
    assert len(patch_calls) == 1
    patch_call = patch_calls[0]
    assert patch_call["if_match"] == '"investigation-etag"'
    operations = patch_call["body"]
    assert operations[0].path == "/fieldValues/participant/-"
    child_payload = operations[0].value
    assert child_payload["isNew"] is True
    assert child_payload["fieldValues"]["name"] == "Bob"
    assert child_payload["fieldValues"]["role"] == "Observer"
    assert len(child_payload["fileOperations"]) == 2
    first_body = child_payload["fileOperations"][0]["body"]
    second_body = child_payload["fileOperations"][1]["body"]
    assert first_body["type"] == "image/png"
    assert first_body["name"] == "Picture1.png"
    assert first_body["category"] == "profile_photo"
    assert first_body["description"] == "profile picture"
    assert first_body["displayOrder"] == 0
    assert isinstance(first_body["id"], str) and first_body["id"]
    assert first_body["location"] == f"/files/files/{first_body['id']}/content"
    assert second_body["name"] == "Picture2.png"
    assert second_body["displayOrder"] == 1
    assert second_body["description"] == "secondary picture"
    images = created.images.list()
    assert len(images) == 2
    uploaded = images[0]
    assert str(uploaded.id) == first_body["id"]
    assert (
        created.images.download(attachment_id=first_body["id"]) == b"\x89PNG\r\n\x1a\nchild-create"
    )


def test_document_and_child_update_fields_remain_explicit_primary_api() -> None:
    api = FakeChildDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="investigation", document_id="investigation-1")

    assert document is not None

    updated_document = document.update_fields(title="Escalated Investigation")
    child = document.children.of("participant").get(child_id="participant-1")

    assert child is not None

    updated_child = child.update_fields(role="Witness")

    assert updated_document is document
    assert document.fields["title"] == "Escalated Investigation"
    assert updated_child is child
    assert child.fields["role"] == "Witness"
    with pytest.raises(
        DocumentRuntimeError, match="Unknown field 'missing_field' for 'participant'"
    ):
        child.update_fields(missing_field="nope")
    assert [name for name, _ in api.calls].count("patch_document") == 1
    assert [name for name, _ in api.calls].count("update_internal_document") >= 1


def test_child_document_history_uses_child_specific_endpoints() -> None:
    api = FakeChildDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="investigation", document_id="investigation-1")

    assert document is not None
    child = document.children.of("participant").get(child_id="participant-1")

    assert child is not None
    versions = child.history.versions()
    field_value = child.history.field("name", version=2)

    assert [item.id for item in versions] == ["participant-1"]
    assert field_value is not None
    assert field_value.value == "historic-value"
    assert field_value.version == 2
    assert not hasattr(child.history, "summary")


def test_child_mutations_are_blocked_for_source_child_types() -> None:
    api = FakeChildDocumentsAPI(child_type_mode="SOURCE")
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="investigation", document_id="investigation-1")

    assert document is not None
    child = document.children.of("participant").get(child_id="participant-1")

    assert child is not None

    try:
        child.update_fields(role="Witness")
    except DocumentRuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("Expected DocumentRuntimeError")

    assert "SOURCE entity type" in message


# The relationship-type listing answered a 404 two ways, returned an
# empty catalogue for a 401/403/500 when raise_on_unexpected_status was off,
# dropped non-object members silently and let a bad member escape as TypeError.
def _relationship_types_service(
    response: httpx2.Response, *, raise_on_unexpected_status: bool = True
) -> RelationshipTypesService:
    transport = httpx2.MockTransport(lambda _request: response)
    generated_client = type(
        "ClientShim",
        (),
        {
            "raise_on_unexpected_status": raise_on_unexpected_status,
            "get_httpx_client": lambda self: httpx2.Client(
                base_url="https://viya.example.test", transport=transport
            ),
        },
    )()
    return RelationshipTypesService(
        datahub_api=type("DatahubAPIShim", (), {"_client": generated_client})()
    )


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(404),
        httpx2.Response(404, text="<html>gone</html>"),
        httpx2.Response(404, json={"httpStatusCode": 404, "message": "no such"}),
    ],
    ids=["empty", "html", "sas-error"],
)
@pytest.mark.parametrize("raise_on_unexpected_status", [True, False])
def test_relationship_types_list_treats_every_404_the_same(
    response: httpx2.Response, raise_on_unexpected_status: bool
) -> None:
    service = _relationship_types_service(
        response, raise_on_unexpected_status=raise_on_unexpected_status
    )
    with pytest.raises(AdminNotFoundError) as raised:
        service.list(type_="LINK")
    assert raised.value.status_code == 404


@pytest.mark.parametrize("status", [401, 403, 500])
def test_relationship_types_list_logs_the_empty_catalogue_when_not_raising(
    status: int, caplog: pytest.LogCaptureFixture
) -> None:
    service = _relationship_types_service(
        httpx2.Response(status, json={"message": "nope"}), raise_on_unexpected_status=False
    )
    with caplog.at_level(logging.WARNING, logger="sasvi._relationship_types"):
        assert service.list(type_="LINK") == []
    assert any(f"HTTP {status}" in record.message for record in caplog.records)


def test_relationship_types_list_logs_dropped_members_and_types_bad_ones(
    caplog: pytest.LogCaptureFixture,
) -> None:
    service = _relationship_types_service(
        httpx2.Response(200, json=[{"name": "a_b"}, 5, "junk", {"name": "c_d"}])
    )
    with caplog.at_level(logging.WARNING, logger="sasvi._relationship_types"):
        assert [record.name for record in service.list(type_="LINK")] == ["a_b", "c_d"]
    assert any("dropped 2 member" in record.message for record in caplog.records)

    bad = _relationship_types_service(httpx2.Response(200, json=[{"name": "x", "fields": 5}]))
    with pytest.raises(MalformedResponseError) as raised:
        bad.list(type_="LINK")
    assert raised.value.status_code == 200

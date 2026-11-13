# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.alert_rep import AlertRep
    from ..models.disposition_request_document_fields import DispositionRequestDocumentFields
    from ..models.disposition_request_document_labels_ids import DispositionRequestDocumentLabelsIds
    from ..models.disposition_request_relationships_labels_name import (
        DispositionRequestRelationshipsLabelsName,
    )
    from ..models.disposition_request_rest_fields import DispositionRequestRestFields
    from ..models.extended_scenario_fired_event_rep import ExtendedScenarioFiredEventRep
    from ..models.queue_rep import QueueRep
    from ..models.scenario_fired_event_disposition_rep import ScenarioFiredEventDispositionRep


T = TypeVar("T", bound="DispositionRequest")


@_attrs_define
class DispositionRequest:
    """A disposition request representation.

    Attributes:
        version (int | Unset):
        alerts (list[AlertRep] | Unset):
        disposition_id (str | Unset):
        batch_id (str | Unset):
        prompt_for_queue (bool | Unset):
        queues (list[QueueRep] | Unset):
        queue_id (str | Unset):
        default_suppress_time (str | Unset):
        prompt_for_activation_time (bool | Unset):
        activation_time (str | Unset):
        prompt_for_document (bool | Unset):
        document_type_name (str | Unset):
        document_type_label (str | Unset):
        document_template_name (str | Unset):
        document_labels_ids (DispositionRequestDocumentLabelsIds | Unset):
        new_document (bool | Unset):
        document_id (str | Unset):
        document_fields (DispositionRequestDocumentFields | Unset):
        prompt_for_relationship (bool | Unset):
        relationships_labels_name (DispositionRequestRelationshipsLabelsName | Unset):
        relationship_names (list[str] | Unset):
        prompt_for_scenario_fired (bool | Unset):
        scenario_fired_events (list[ExtendedScenarioFiredEventRep] | Unset):
        scenario_fired_event_dispositions (list[ScenarioFiredEventDispositionRep] | Unset):
        prompt_for_sfe_reason_flag (bool | Unset):
        prompt_for_rest (bool | Unset):
        rest_template_name (str | Unset):
        rest_fields (DispositionRequestRestFields | Unset):
        modified_override (bool | Unset):
        user (str | Unset):
        prompt_for_note_flag (bool | Unset):
        disposition_note (str | Unset):
        prompt_for_reason_flag (bool | Unset):
        disposition_reason_code (str | Unset):
        disposition_reason_reference_table_name (str | Unset):
        workspaces_and_insights_to_copy (list[float] | Unset):
    """

    version: int | Unset = UNSET
    alerts: list[AlertRep] | Unset = UNSET
    disposition_id: str | Unset = UNSET
    batch_id: str | Unset = UNSET
    prompt_for_queue: bool | Unset = UNSET
    queues: list[QueueRep] | Unset = UNSET
    queue_id: str | Unset = UNSET
    default_suppress_time: str | Unset = UNSET
    prompt_for_activation_time: bool | Unset = UNSET
    activation_time: str | Unset = UNSET
    prompt_for_document: bool | Unset = UNSET
    document_type_name: str | Unset = UNSET
    document_type_label: str | Unset = UNSET
    document_template_name: str | Unset = UNSET
    document_labels_ids: DispositionRequestDocumentLabelsIds | Unset = UNSET
    new_document: bool | Unset = UNSET
    document_id: str | Unset = UNSET
    document_fields: DispositionRequestDocumentFields | Unset = UNSET
    prompt_for_relationship: bool | Unset = UNSET
    relationships_labels_name: DispositionRequestRelationshipsLabelsName | Unset = UNSET
    relationship_names: list[str] | Unset = UNSET
    prompt_for_scenario_fired: bool | Unset = UNSET
    scenario_fired_events: list[ExtendedScenarioFiredEventRep] | Unset = UNSET
    scenario_fired_event_dispositions: list[ScenarioFiredEventDispositionRep] | Unset = UNSET
    prompt_for_sfe_reason_flag: bool | Unset = UNSET
    prompt_for_rest: bool | Unset = UNSET
    rest_template_name: str | Unset = UNSET
    rest_fields: DispositionRequestRestFields | Unset = UNSET
    modified_override: bool | Unset = UNSET
    user: str | Unset = UNSET
    prompt_for_note_flag: bool | Unset = UNSET
    disposition_note: str | Unset = UNSET
    prompt_for_reason_flag: bool | Unset = UNSET
    disposition_reason_code: str | Unset = UNSET
    disposition_reason_reference_table_name: str | Unset = UNSET
    workspaces_and_insights_to_copy: list[float] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        alerts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.alerts, Unset):
            alerts = []
            for alerts_item_data in self.alerts:
                alerts_item = alerts_item_data.to_dict()
                alerts.append(alerts_item)

        disposition_id = self.disposition_id

        batch_id = self.batch_id

        prompt_for_queue = self.prompt_for_queue

        queues: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.queues, Unset):
            queues = []
            for queues_item_data in self.queues:
                queues_item = queues_item_data.to_dict()
                queues.append(queues_item)

        queue_id = self.queue_id

        default_suppress_time = self.default_suppress_time

        prompt_for_activation_time = self.prompt_for_activation_time

        activation_time = self.activation_time

        prompt_for_document = self.prompt_for_document

        document_type_name = self.document_type_name

        document_type_label = self.document_type_label

        document_template_name = self.document_template_name

        document_labels_ids: dict[str, Any] | Unset = UNSET
        if not isinstance(self.document_labels_ids, Unset):
            document_labels_ids = self.document_labels_ids.to_dict()

        new_document = self.new_document

        document_id = self.document_id

        document_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.document_fields, Unset):
            document_fields = self.document_fields.to_dict()

        prompt_for_relationship = self.prompt_for_relationship

        relationships_labels_name: dict[str, Any] | Unset = UNSET
        if not isinstance(self.relationships_labels_name, Unset):
            relationships_labels_name = self.relationships_labels_name.to_dict()

        relationship_names: list[str] | Unset = UNSET
        if not isinstance(self.relationship_names, Unset):
            relationship_names = self.relationship_names

        prompt_for_scenario_fired = self.prompt_for_scenario_fired

        scenario_fired_events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scenario_fired_events, Unset):
            scenario_fired_events = []
            for scenario_fired_events_item_data in self.scenario_fired_events:
                scenario_fired_events_item = scenario_fired_events_item_data.to_dict()
                scenario_fired_events.append(scenario_fired_events_item)

        scenario_fired_event_dispositions: list[dict[str, Any] | Any] | Unset = UNSET
        if not isinstance(self.scenario_fired_event_dispositions, Unset):
            scenario_fired_event_dispositions = []
            for (
                scenario_fired_event_dispositions_item_data
            ) in self.scenario_fired_event_dispositions:
                if hasattr(scenario_fired_event_dispositions_item_data, "to_dict"):
                    scenario_fired_event_dispositions_item = (
                        scenario_fired_event_dispositions_item_data.to_dict()
                    )
                elif isinstance(scenario_fired_event_dispositions_item_data, Mapping):
                    scenario_fired_event_dispositions_item = dict(
                        scenario_fired_event_dispositions_item_data
                    )
                else:
                    scenario_fired_event_dispositions_item = (
                        scenario_fired_event_dispositions_item_data
                    )
                scenario_fired_event_dispositions.append(
                    scenario_fired_event_dispositions_item
                )

        prompt_for_sfe_reason_flag = self.prompt_for_sfe_reason_flag

        prompt_for_rest = self.prompt_for_rest

        rest_template_name = self.rest_template_name

        rest_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.rest_fields, Unset):
            rest_fields = self.rest_fields.to_dict()

        modified_override = self.modified_override

        user = self.user

        prompt_for_note_flag = self.prompt_for_note_flag

        disposition_note = self.disposition_note

        prompt_for_reason_flag = self.prompt_for_reason_flag

        disposition_reason_code = self.disposition_reason_code

        disposition_reason_reference_table_name = self.disposition_reason_reference_table_name

        workspaces_and_insights_to_copy: list[float] | Unset = UNSET
        if not isinstance(self.workspaces_and_insights_to_copy, Unset):
            workspaces_and_insights_to_copy = self.workspaces_and_insights_to_copy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if alerts is not UNSET:
            field_dict["alerts"] = alerts
        if disposition_id is not UNSET:
            field_dict["dispositionId"] = disposition_id
        if batch_id is not UNSET:
            field_dict["batchId"] = batch_id
        if prompt_for_queue is not UNSET:
            field_dict["promptForQueue"] = prompt_for_queue
        if queues is not UNSET:
            field_dict["queues"] = queues
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if default_suppress_time is not UNSET:
            field_dict["defaultSuppressTime"] = default_suppress_time
        if prompt_for_activation_time is not UNSET:
            field_dict["promptForActivationTime"] = prompt_for_activation_time
        if activation_time is not UNSET:
            field_dict["activationTime"] = activation_time
        if prompt_for_document is not UNSET:
            field_dict["promptForDocument"] = prompt_for_document
        if document_type_name is not UNSET:
            field_dict["documentTypeName"] = document_type_name
        if document_type_label is not UNSET:
            field_dict["documentTypeLabel"] = document_type_label
        if document_template_name is not UNSET:
            field_dict["documentTemplateName"] = document_template_name
        if document_labels_ids is not UNSET:
            field_dict["documentLabelsIds"] = document_labels_ids
        if new_document is not UNSET:
            field_dict["newDocument"] = new_document
        if document_id is not UNSET:
            field_dict["documentId"] = document_id
        if document_fields is not UNSET:
            field_dict["documentFields"] = document_fields
        if prompt_for_relationship is not UNSET:
            field_dict["promptForRelationship"] = prompt_for_relationship
        if relationships_labels_name is not UNSET:
            field_dict["relationshipsLabelsName"] = relationships_labels_name
        if relationship_names is not UNSET:
            field_dict["relationshipNames"] = relationship_names
        if prompt_for_scenario_fired is not UNSET:
            field_dict["promptForScenarioFired"] = prompt_for_scenario_fired
        if scenario_fired_events is not UNSET:
            field_dict["scenarioFiredEvents"] = scenario_fired_events
        if scenario_fired_event_dispositions is not UNSET:
            field_dict["scenarioFiredEventDispositions"] = scenario_fired_event_dispositions
        if prompt_for_sfe_reason_flag is not UNSET:
            field_dict["promptForSFEReasonFlag"] = prompt_for_sfe_reason_flag
        if prompt_for_rest is not UNSET:
            field_dict["promptForRest"] = prompt_for_rest
        if rest_template_name is not UNSET:
            field_dict["restTemplateName"] = rest_template_name
        if rest_fields is not UNSET:
            field_dict["restFields"] = rest_fields
        if modified_override is not UNSET:
            field_dict["modifiedOverride"] = modified_override
        if user is not UNSET:
            field_dict["user"] = user
        if prompt_for_note_flag is not UNSET:
            field_dict["promptForNoteFlag"] = prompt_for_note_flag
        if disposition_note is not UNSET:
            field_dict["dispositionNote"] = disposition_note
        if prompt_for_reason_flag is not UNSET:
            field_dict["promptForReasonFlag"] = prompt_for_reason_flag
        if disposition_reason_code is not UNSET:
            field_dict["dispositionReasonCode"] = disposition_reason_code
        if disposition_reason_reference_table_name is not UNSET:
            field_dict["dispositionReasonReferenceTableName"] = (
                disposition_reason_reference_table_name
            )
        if workspaces_and_insights_to_copy is not UNSET:
            field_dict["workspacesAndInsightsToCopy"] = workspaces_and_insights_to_copy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alert_rep import AlertRep  # noqa: PLC0415
        from ..models.disposition_request_document_fields import (
            DispositionRequestDocumentFields,  # noqa: PLC0415
        )
        from ..models.disposition_request_document_labels_ids import (
            DispositionRequestDocumentLabelsIds,  # noqa: PLC0415
        )
        from ..models.disposition_request_relationships_labels_name import (
            DispositionRequestRelationshipsLabelsName,  # noqa: PLC0415
        )
        from ..models.disposition_request_rest_fields import (
            DispositionRequestRestFields,  # noqa: PLC0415
        )
        from ..models.extended_scenario_fired_event_rep import (
            ExtendedScenarioFiredEventRep,  # noqa: PLC0415
        )
        from ..models.queue_rep import QueueRep  # noqa: PLC0415
        from ..models.scenario_fired_event_disposition_rep import (
            ScenarioFiredEventDispositionRep,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _alerts = d.pop("alerts", UNSET)
        if _alerts is None:
            _alerts = null_as_unset(cls.__name__, "alerts")
        alerts: list[AlertRep] | Unset = UNSET
        if _alerts is not UNSET:
            alerts = []
            for alerts_item_data in _alerts:
                alerts_item = AlertRep.from_dict(alerts_item_data)

                alerts.append(alerts_item)

        disposition_id = d.pop("dispositionId", UNSET)

        batch_id = d.pop("batchId", UNSET)

        prompt_for_queue = d.pop("promptForQueue", UNSET)

        _queues = d.pop("queues", UNSET)
        if _queues is None:
            _queues = null_as_unset(cls.__name__, "queues")
        queues: list[QueueRep] | Unset = UNSET
        if _queues is not UNSET:
            queues = []
            for queues_item_data in _queues:
                queues_item = QueueRep.from_dict(queues_item_data)

                queues.append(queues_item)

        queue_id = d.pop("queueId", UNSET)

        default_suppress_time = d.pop("defaultSuppressTime", UNSET)

        prompt_for_activation_time = d.pop("promptForActivationTime", UNSET)

        activation_time = d.pop("activationTime", UNSET)

        prompt_for_document = d.pop("promptForDocument", UNSET)

        document_type_name = d.pop("documentTypeName", UNSET)

        document_type_label = d.pop("documentTypeLabel", UNSET)

        document_template_name = d.pop("documentTemplateName", UNSET)

        _document_labels_ids = d.pop("documentLabelsIds", UNSET)
        if _document_labels_ids is None:
            _document_labels_ids = null_as_unset(cls.__name__, "documentLabelsIds")
        document_labels_ids: DispositionRequestDocumentLabelsIds | Unset
        if isinstance(_document_labels_ids, Unset):
            document_labels_ids = UNSET
        else:
            document_labels_ids = DispositionRequestDocumentLabelsIds.from_dict(
                _document_labels_ids
            )

        new_document = d.pop("newDocument", UNSET)

        document_id = d.pop("documentId", UNSET)

        _document_fields = d.pop("documentFields", UNSET)
        if _document_fields is None:
            _document_fields = null_as_unset(cls.__name__, "documentFields")
        document_fields: DispositionRequestDocumentFields | Unset
        if isinstance(_document_fields, Unset):
            document_fields = UNSET
        else:
            document_fields = DispositionRequestDocumentFields.from_dict(_document_fields)

        prompt_for_relationship = d.pop("promptForRelationship", UNSET)

        _relationships_labels_name = d.pop("relationshipsLabelsName", UNSET)
        if _relationships_labels_name is None:
            _relationships_labels_name = null_as_unset(cls.__name__, "relationshipsLabelsName")
        relationships_labels_name: DispositionRequestRelationshipsLabelsName | Unset
        if isinstance(_relationships_labels_name, Unset):
            relationships_labels_name = UNSET
        else:
            relationships_labels_name = DispositionRequestRelationshipsLabelsName.from_dict(
                _relationships_labels_name
            )

        relationship_names = cast(list[str], d.pop("relationshipNames", UNSET))

        prompt_for_scenario_fired = d.pop("promptForScenarioFired", UNSET)

        _scenario_fired_events = d.pop("scenarioFiredEvents", UNSET)
        if _scenario_fired_events is None:
            _scenario_fired_events = null_as_unset(cls.__name__, "scenarioFiredEvents")
        scenario_fired_events: list[ExtendedScenarioFiredEventRep] | Unset = UNSET
        if _scenario_fired_events is not UNSET:
            scenario_fired_events = []
            for scenario_fired_events_item_data in _scenario_fired_events:
                scenario_fired_events_item = ExtendedScenarioFiredEventRep.from_dict(
                    scenario_fired_events_item_data
                )

                scenario_fired_events.append(scenario_fired_events_item)

        _scenario_fired_event_dispositions = d.pop("scenarioFiredEventDispositions", UNSET)
        if _scenario_fired_event_dispositions is None:
            _scenario_fired_event_dispositions = null_as_unset(cls.__name__, "scenarioFiredEventDispositions")
        scenario_fired_event_dispositions: list[ScenarioFiredEventDispositionRep] | Unset = UNSET
        if _scenario_fired_event_dispositions is not UNSET:
            scenario_fired_event_dispositions = []
            for scenario_fired_event_dispositions_item_data in _scenario_fired_event_dispositions:
                scenario_fired_event_dispositions_item = ScenarioFiredEventDispositionRep.from_dict(
                    scenario_fired_event_dispositions_item_data
                )

                scenario_fired_event_dispositions.append(scenario_fired_event_dispositions_item)

        prompt_for_sfe_reason_flag = d.pop("promptForSFEReasonFlag", UNSET)

        prompt_for_rest = d.pop("promptForRest", UNSET)

        rest_template_name = d.pop("restTemplateName", UNSET)

        _rest_fields = d.pop("restFields", UNSET)
        if _rest_fields is None:
            _rest_fields = null_as_unset(cls.__name__, "restFields")
        rest_fields: DispositionRequestRestFields | Unset
        if isinstance(_rest_fields, Unset):
            rest_fields = UNSET
        else:
            rest_fields = DispositionRequestRestFields.from_dict(_rest_fields)

        modified_override = d.pop("modifiedOverride", UNSET)

        user = d.pop("user", UNSET)

        prompt_for_note_flag = d.pop("promptForNoteFlag", UNSET)

        disposition_note = d.pop("dispositionNote", UNSET)

        prompt_for_reason_flag = d.pop("promptForReasonFlag", UNSET)

        disposition_reason_code = d.pop("dispositionReasonCode", UNSET)

        disposition_reason_reference_table_name = d.pop(
            "dispositionReasonReferenceTableName", UNSET
        )

        workspaces_and_insights_to_copy = cast(
            list[float], d.pop("workspacesAndInsightsToCopy", UNSET)
        )

        disposition_request = cls(
            version=version,
            alerts=alerts,
            disposition_id=disposition_id,
            batch_id=batch_id,
            prompt_for_queue=prompt_for_queue,
            queues=queues,
            queue_id=queue_id,
            default_suppress_time=default_suppress_time,
            prompt_for_activation_time=prompt_for_activation_time,
            activation_time=activation_time,
            prompt_for_document=prompt_for_document,
            document_type_name=document_type_name,
            document_type_label=document_type_label,
            document_template_name=document_template_name,
            document_labels_ids=document_labels_ids,
            new_document=new_document,
            document_id=document_id,
            document_fields=document_fields,
            prompt_for_relationship=prompt_for_relationship,
            relationships_labels_name=relationships_labels_name,
            relationship_names=relationship_names,
            prompt_for_scenario_fired=prompt_for_scenario_fired,
            scenario_fired_events=scenario_fired_events,
            scenario_fired_event_dispositions=scenario_fired_event_dispositions,
            prompt_for_sfe_reason_flag=prompt_for_sfe_reason_flag,
            prompt_for_rest=prompt_for_rest,
            rest_template_name=rest_template_name,
            rest_fields=rest_fields,
            modified_override=modified_override,
            user=user,
            prompt_for_note_flag=prompt_for_note_flag,
            disposition_note=disposition_note,
            prompt_for_reason_flag=prompt_for_reason_flag,
            disposition_reason_code=disposition_reason_code,
            disposition_reason_reference_table_name=disposition_reason_reference_table_name,
            workspaces_and_insights_to_copy=workspaces_and_insights_to_copy,
        )

        disposition_request.additional_properties = d
        return disposition_request

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

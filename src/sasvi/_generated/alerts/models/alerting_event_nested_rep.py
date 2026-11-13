# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.alerting_event_nested_rep_enrichment import AlertingEventNestedRepEnrichment
    from ..models.contributing_object_rep import ContributingObjectRep
    from ..models.extended_scenario_fired_event_rep import ExtendedScenarioFiredEventRep
    from ..models.link import Link
    from ..models.scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
    from ..models.scenario_fired_event_rep import ScenarioFiredEventRep
    from ..models.workspace_nested_rep import WorkspaceNestedRep


T = TypeVar("T", bound="AlertingEventNestedRep")


@_attrs_define
class AlertingEventNestedRep:
    """An alerting event representation in the nested format.

    Attributes:
        scenario_fired_events (list[ExtendedScenarioFiredEventRep | ScenarioFiredEventFlatRep | ScenarioFiredEventRep] |
            Unset):
        contributing_objects (list[ContributingObjectRep] | Unset):
        workspaces (list[WorkspaceNestedRep] | Unset):
        domain_id (str | Unset):
        alerting_event_id (str | Unset):
        actionable_entity_type (str | Unset):
        actionable_entity_id (str | Unset):
        actionable_entity_label (str | Unset):
        score (int | Unset):
        alert_origin_code (str | Unset):
        alert_type_code (str | Unset):
        alert_trigger_text (str | Unset):
        model_name (str | Unset):
        recommended_queue_id (str | Unset):
        alert_id (str | Unset):
        alert_version_number (int | Unset):
        enrichment (AlertingEventNestedRepEnrichment | Unset):
        received_score (int | Unset):
        received_domain_id (str | Unset):
        received_recommended_queue_id (str | Unset):
        rolling_calculation_time_stamp (str | Unset):
        score_aggregation_policy (str | Unset):
        score_description (str | Unset):
        job_id (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    scenario_fired_events: (
        list[ExtendedScenarioFiredEventRep | ScenarioFiredEventFlatRep | ScenarioFiredEventRep]
        | Unset
    ) = UNSET
    contributing_objects: list[ContributingObjectRep] | Unset = UNSET
    workspaces: list[WorkspaceNestedRep] | Unset = UNSET
    domain_id: str | Unset = UNSET
    alerting_event_id: str | Unset = UNSET
    actionable_entity_type: str | Unset = UNSET
    actionable_entity_id: str | Unset = UNSET
    actionable_entity_label: str | Unset = UNSET
    score: int | Unset = UNSET
    alert_origin_code: str | Unset = UNSET
    alert_type_code: str | Unset = UNSET
    alert_trigger_text: str | Unset = UNSET
    model_name: str | Unset = UNSET
    recommended_queue_id: str | Unset = UNSET
    alert_id: str | Unset = UNSET
    alert_version_number: int | Unset = UNSET
    enrichment: AlertingEventNestedRepEnrichment | Unset = UNSET
    received_score: int | Unset = UNSET
    received_domain_id: str | Unset = UNSET
    received_recommended_queue_id: str | Unset = UNSET
    rolling_calculation_time_stamp: str | Unset = UNSET
    score_aggregation_policy: str | Unset = UNSET
    score_description: str | Unset = UNSET
    job_id: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.extended_scenario_fired_event_rep import (
            ExtendedScenarioFiredEventRep,  # noqa: PLC0415
        )
        from ..models.scenario_fired_event_rep import ScenarioFiredEventRep  # noqa: PLC0415

        scenario_fired_events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scenario_fired_events, Unset):
            scenario_fired_events = []
            for scenario_fired_events_item_data in self.scenario_fired_events:
                scenario_fired_events_item: dict[str, Any]
                if isinstance(scenario_fired_events_item_data, ScenarioFiredEventRep):
                    scenario_fired_events_item = scenario_fired_events_item_data.to_dict()
                elif isinstance(scenario_fired_events_item_data, ExtendedScenarioFiredEventRep):
                    scenario_fired_events_item = scenario_fired_events_item_data.to_dict()
                else:
                    scenario_fired_events_item = scenario_fired_events_item_data.to_dict()

                scenario_fired_events.append(scenario_fired_events_item)

        contributing_objects: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.contributing_objects, Unset):
            contributing_objects = []
            for contributing_objects_item_data in self.contributing_objects:
                contributing_objects_item = contributing_objects_item_data.to_dict()
                contributing_objects.append(contributing_objects_item)

        workspaces: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.workspaces, Unset):
            workspaces = []
            for workspaces_item_data in self.workspaces:
                workspaces_item = workspaces_item_data.to_dict()
                workspaces.append(workspaces_item)

        domain_id = self.domain_id

        alerting_event_id = self.alerting_event_id

        actionable_entity_type = self.actionable_entity_type

        actionable_entity_id = self.actionable_entity_id

        actionable_entity_label = self.actionable_entity_label

        score = self.score

        alert_origin_code = self.alert_origin_code

        alert_type_code = self.alert_type_code

        alert_trigger_text = self.alert_trigger_text

        model_name = self.model_name

        recommended_queue_id = self.recommended_queue_id

        alert_id = self.alert_id

        alert_version_number = self.alert_version_number

        enrichment: dict[str, Any] | Unset = UNSET
        if not isinstance(self.enrichment, Unset):
            enrichment = self.enrichment.to_dict()

        received_score = self.received_score

        received_domain_id = self.received_domain_id

        received_recommended_queue_id = self.received_recommended_queue_id

        rolling_calculation_time_stamp = self.rolling_calculation_time_stamp

        score_aggregation_policy = self.score_aggregation_policy

        score_description = self.score_description

        job_id = self.job_id

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scenario_fired_events is not UNSET:
            field_dict["scenarioFiredEvents"] = scenario_fired_events
        if contributing_objects is not UNSET:
            field_dict["contributingObjects"] = contributing_objects
        if workspaces is not UNSET:
            field_dict["workspaces"] = workspaces
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if alerting_event_id is not UNSET:
            field_dict["alertingEventId"] = alerting_event_id
        if actionable_entity_type is not UNSET:
            field_dict["actionableEntityType"] = actionable_entity_type
        if actionable_entity_id is not UNSET:
            field_dict["actionableEntityId"] = actionable_entity_id
        if actionable_entity_label is not UNSET:
            field_dict["actionableEntityLabel"] = actionable_entity_label
        if score is not UNSET:
            field_dict["score"] = score
        if alert_origin_code is not UNSET:
            field_dict["alertOriginCode"] = alert_origin_code
        if alert_type_code is not UNSET:
            field_dict["alertTypeCode"] = alert_type_code
        if alert_trigger_text is not UNSET:
            field_dict["alertTriggerText"] = alert_trigger_text
        if model_name is not UNSET:
            field_dict["modelName"] = model_name
        if recommended_queue_id is not UNSET:
            field_dict["recommendedQueueId"] = recommended_queue_id
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if alert_version_number is not UNSET:
            field_dict["alertVersionNumber"] = alert_version_number
        if enrichment is not UNSET:
            field_dict["enrichment"] = enrichment
        if received_score is not UNSET:
            field_dict["receivedScore"] = received_score
        if received_domain_id is not UNSET:
            field_dict["receivedDomainId"] = received_domain_id
        if received_recommended_queue_id is not UNSET:
            field_dict["receivedRecommendedQueueId"] = received_recommended_queue_id
        if rolling_calculation_time_stamp is not UNSET:
            field_dict["rollingCalculationTimeStamp"] = rolling_calculation_time_stamp
        if score_aggregation_policy is not UNSET:
            field_dict["scoreAggregationPolicy"] = score_aggregation_policy
        if score_description is not UNSET:
            field_dict["scoreDescription"] = score_description
        if job_id is not UNSET:
            field_dict["jobId"] = job_id
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alerting_event_nested_rep_enrichment import (
            AlertingEventNestedRepEnrichment,  # noqa: PLC0415
        )
        from ..models.contributing_object_rep import ContributingObjectRep  # noqa: PLC0415
        from ..models.extended_scenario_fired_event_rep import (
            ExtendedScenarioFiredEventRep,  # noqa: PLC0415
        )
        from ..models.link import Link  # noqa: PLC0415
        from ..models.scenario_fired_event_flat_rep import (
            ScenarioFiredEventFlatRep,  # noqa: PLC0415
        )
        from ..models.scenario_fired_event_rep import ScenarioFiredEventRep  # noqa: PLC0415
        from ..models.workspace_nested_rep import WorkspaceNestedRep  # noqa: PLC0415

        d = dict(src_dict)
        _scenario_fired_events = d.pop("scenarioFiredEvents", UNSET)
        if _scenario_fired_events is None:
            _scenario_fired_events = null_as_unset(cls.__name__, "scenarioFiredEvents")
        scenario_fired_events: (
            list[ExtendedScenarioFiredEventRep | ScenarioFiredEventFlatRep | ScenarioFiredEventRep]
            | Unset
        ) = UNSET
        if _scenario_fired_events is not UNSET:
            scenario_fired_events = []
            for scenario_fired_events_item_data in _scenario_fired_events:

                def _parse_scenario_fired_events_item(
                    data: object,
                ) -> (
                    ExtendedScenarioFiredEventRep
                    | ScenarioFiredEventFlatRep
                    | ScenarioFiredEventRep
                ):
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        scenario_fired_events_item_type_0 = ScenarioFiredEventRep.from_dict(data)

                        return scenario_fired_events_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        scenario_fired_events_item_type_1 = ExtendedScenarioFiredEventRep.from_dict(
                            data
                        )

                        return scenario_fired_events_item_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    scenario_fired_events_item_type_2 = ScenarioFiredEventFlatRep.from_dict(data)

                    return scenario_fired_events_item_type_2

                scenario_fired_events_item = _parse_scenario_fired_events_item(
                    scenario_fired_events_item_data
                )

                scenario_fired_events.append(scenario_fired_events_item)

        _contributing_objects = d.pop("contributingObjects", UNSET)
        if _contributing_objects is None:
            _contributing_objects = null_as_unset(cls.__name__, "contributingObjects")
        contributing_objects: list[ContributingObjectRep] | Unset = UNSET
        if _contributing_objects is not UNSET:
            contributing_objects = []
            for contributing_objects_item_data in _contributing_objects:
                contributing_objects_item = ContributingObjectRep.from_dict(
                    contributing_objects_item_data
                )

                contributing_objects.append(contributing_objects_item)

        _workspaces = d.pop("workspaces", UNSET)
        if _workspaces is None:
            _workspaces = null_as_unset(cls.__name__, "workspaces")
        workspaces: list[WorkspaceNestedRep] | Unset = UNSET
        if _workspaces is not UNSET:
            workspaces = []
            for workspaces_item_data in _workspaces:
                workspaces_item = WorkspaceNestedRep.from_dict(workspaces_item_data)

                workspaces.append(workspaces_item)

        domain_id = d.pop("domainId", UNSET)

        alerting_event_id = d.pop("alertingEventId", UNSET)

        actionable_entity_type = d.pop("actionableEntityType", UNSET)

        actionable_entity_id = d.pop("actionableEntityId", UNSET)

        actionable_entity_label = d.pop("actionableEntityLabel", UNSET)

        score = d.pop("score", UNSET)

        alert_origin_code = d.pop("alertOriginCode", UNSET)

        alert_type_code = d.pop("alertTypeCode", UNSET)

        alert_trigger_text = d.pop("alertTriggerText", UNSET)

        model_name = d.pop("modelName", UNSET)

        recommended_queue_id = d.pop("recommendedQueueId", UNSET)

        alert_id = d.pop("alertId", UNSET)

        alert_version_number = d.pop("alertVersionNumber", UNSET)

        _enrichment = d.pop("enrichment", UNSET)
        if _enrichment is None:
            _enrichment = null_as_unset(cls.__name__, "enrichment")
        enrichment: AlertingEventNestedRepEnrichment | Unset
        if isinstance(_enrichment, Unset):
            enrichment = UNSET
        else:
            enrichment = AlertingEventNestedRepEnrichment.from_dict(_enrichment)

        received_score = d.pop("receivedScore", UNSET)

        received_domain_id = d.pop("receivedDomainId", UNSET)

        received_recommended_queue_id = d.pop("receivedRecommendedQueueId", UNSET)

        rolling_calculation_time_stamp = d.pop("rollingCalculationTimeStamp", UNSET)

        score_aggregation_policy = d.pop("scoreAggregationPolicy", UNSET)

        score_description = d.pop("scoreDescription", UNSET)

        job_id = d.pop("jobId", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        alerting_event_nested_rep = cls(
            scenario_fired_events=scenario_fired_events,
            contributing_objects=contributing_objects,
            workspaces=workspaces,
            domain_id=domain_id,
            alerting_event_id=alerting_event_id,
            actionable_entity_type=actionable_entity_type,
            actionable_entity_id=actionable_entity_id,
            actionable_entity_label=actionable_entity_label,
            score=score,
            alert_origin_code=alert_origin_code,
            alert_type_code=alert_type_code,
            alert_trigger_text=alert_trigger_text,
            model_name=model_name,
            recommended_queue_id=recommended_queue_id,
            alert_id=alert_id,
            alert_version_number=alert_version_number,
            enrichment=enrichment,
            received_score=received_score,
            received_domain_id=received_domain_id,
            received_recommended_queue_id=received_recommended_queue_id,
            rolling_calculation_time_stamp=rolling_calculation_time_stamp,
            score_aggregation_policy=score_aggregation_policy,
            score_description=score_description,
            job_id=job_id,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        alerting_event_nested_rep.additional_properties = d
        return alerting_event_nested_rep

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

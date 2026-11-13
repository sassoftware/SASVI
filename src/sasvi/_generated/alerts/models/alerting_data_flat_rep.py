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
    from ..models.alerting_data_flat_rep_enrichment_item import AlertingDataFlatRepEnrichmentItem
    from ..models.alerting_event_in_flat_alerting_data_rep import AlertingEventInFlatAlertingDataRep
    from ..models.contributing_object_flat_rep import ContributingObjectFlatRep
    from ..models.scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
    from ..models.workspace_flat_rep import WorkspaceFlatRep
    from ..models.workspace_member_flat_rep import WorkspaceMemberFlatRep


T = TypeVar("T", bound="AlertingDataFlatRep")


@_attrs_define
class AlertingDataFlatRep:
    """An alerting data representation in the flat format.

    Attributes:
        json_layout (str | Unset):  Default: 'flat'.
        scenario_fired_events (list[ScenarioFiredEventFlatRep] | Unset):
        enrichment (list[AlertingDataFlatRepEnrichmentItem] | Unset):
        contributing_objects (list[ContributingObjectFlatRep] | Unset):
        workspaces (list[WorkspaceFlatRep] | Unset):
        workspace_members (list[WorkspaceMemberFlatRep] | Unset):
        alerting_events (list[AlertingEventInFlatAlertingDataRep] | Unset):
    """

    json_layout: str | Unset = "flat"
    scenario_fired_events: list[ScenarioFiredEventFlatRep] | Unset = UNSET
    enrichment: list[AlertingDataFlatRepEnrichmentItem] | Unset = UNSET
    contributing_objects: list[ContributingObjectFlatRep] | Unset = UNSET
    workspaces: list[WorkspaceFlatRep] | Unset = UNSET
    workspace_members: list[WorkspaceMemberFlatRep] | Unset = UNSET
    alerting_events: list[AlertingEventInFlatAlertingDataRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        json_layout = self.json_layout

        scenario_fired_events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scenario_fired_events, Unset):
            scenario_fired_events = []
            for scenario_fired_events_item_data in self.scenario_fired_events:
                scenario_fired_events_item = scenario_fired_events_item_data.to_dict()
                scenario_fired_events.append(scenario_fired_events_item)

        enrichment: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.enrichment, Unset):
            enrichment = []
            for enrichment_item_data in self.enrichment:
                enrichment_item = enrichment_item_data.to_dict()
                enrichment.append(enrichment_item)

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

        workspace_members: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.workspace_members, Unset):
            workspace_members = []
            for workspace_members_item_data in self.workspace_members:
                workspace_members_item = workspace_members_item_data.to_dict()
                workspace_members.append(workspace_members_item)

        alerting_events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.alerting_events, Unset):
            alerting_events = []
            for alerting_events_item_data in self.alerting_events:
                alerting_events_item = alerting_events_item_data.to_dict()
                alerting_events.append(alerting_events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if json_layout is not UNSET:
            field_dict["jsonLayout"] = json_layout
        if scenario_fired_events is not UNSET:
            field_dict["scenarioFiredEvents"] = scenario_fired_events
        if enrichment is not UNSET:
            field_dict["enrichment"] = enrichment
        if contributing_objects is not UNSET:
            field_dict["contributingObjects"] = contributing_objects
        if workspaces is not UNSET:
            field_dict["workspaces"] = workspaces
        if workspace_members is not UNSET:
            field_dict["workspaceMembers"] = workspace_members
        if alerting_events is not UNSET:
            field_dict["alertingEvents"] = alerting_events

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alerting_data_flat_rep_enrichment_item import (
            AlertingDataFlatRepEnrichmentItem,  # noqa: PLC0415
        )
        from ..models.alerting_event_in_flat_alerting_data_rep import (
            AlertingEventInFlatAlertingDataRep,  # noqa: PLC0415
        )
        from ..models.contributing_object_flat_rep import ContributingObjectFlatRep  # noqa: PLC0415
        from ..models.scenario_fired_event_flat_rep import (
            ScenarioFiredEventFlatRep,  # noqa: PLC0415
        )
        from ..models.workspace_flat_rep import WorkspaceFlatRep  # noqa: PLC0415
        from ..models.workspace_member_flat_rep import WorkspaceMemberFlatRep  # noqa: PLC0415

        d = dict(src_dict)
        json_layout = d.pop("jsonLayout", UNSET)

        _scenario_fired_events = d.pop("scenarioFiredEvents", UNSET)
        if _scenario_fired_events is None:
            _scenario_fired_events = null_as_unset(cls.__name__, "scenarioFiredEvents")
        scenario_fired_events: list[ScenarioFiredEventFlatRep] | Unset = UNSET
        if _scenario_fired_events is not UNSET:
            scenario_fired_events = []
            for scenario_fired_events_item_data in _scenario_fired_events:
                scenario_fired_events_item = ScenarioFiredEventFlatRep.from_dict(
                    scenario_fired_events_item_data
                )

                scenario_fired_events.append(scenario_fired_events_item)

        _enrichment = d.pop("enrichment", UNSET)
        if _enrichment is None:
            _enrichment = null_as_unset(cls.__name__, "enrichment")
        enrichment: list[AlertingDataFlatRepEnrichmentItem] | Unset = UNSET
        if _enrichment is not UNSET:
            enrichment = []
            for enrichment_item_data in _enrichment:
                enrichment_item = AlertingDataFlatRepEnrichmentItem.from_dict(enrichment_item_data)

                enrichment.append(enrichment_item)

        _contributing_objects = d.pop("contributingObjects", UNSET)
        if _contributing_objects is None:
            _contributing_objects = null_as_unset(cls.__name__, "contributingObjects")
        contributing_objects: list[ContributingObjectFlatRep] | Unset = UNSET
        if _contributing_objects is not UNSET:
            contributing_objects = []
            for contributing_objects_item_data in _contributing_objects:
                contributing_objects_item = ContributingObjectFlatRep.from_dict(
                    contributing_objects_item_data
                )

                contributing_objects.append(contributing_objects_item)

        _workspaces = d.pop("workspaces", UNSET)
        if _workspaces is None:
            _workspaces = null_as_unset(cls.__name__, "workspaces")
        workspaces: list[WorkspaceFlatRep] | Unset = UNSET
        if _workspaces is not UNSET:
            workspaces = []
            for workspaces_item_data in _workspaces:
                workspaces_item = WorkspaceFlatRep.from_dict(workspaces_item_data)

                workspaces.append(workspaces_item)

        _workspace_members = d.pop("workspaceMembers", UNSET)
        if _workspace_members is None:
            _workspace_members = null_as_unset(cls.__name__, "workspaceMembers")
        workspace_members: list[WorkspaceMemberFlatRep] | Unset = UNSET
        if _workspace_members is not UNSET:
            workspace_members = []
            for workspace_members_item_data in _workspace_members:
                workspace_members_item = WorkspaceMemberFlatRep.from_dict(
                    workspace_members_item_data
                )

                workspace_members.append(workspace_members_item)

        _alerting_events = d.pop("alertingEvents", UNSET)
        if _alerting_events is None:
            _alerting_events = null_as_unset(cls.__name__, "alertingEvents")
        alerting_events: list[AlertingEventInFlatAlertingDataRep] | Unset = UNSET
        if _alerting_events is not UNSET:
            alerting_events = []
            for alerting_events_item_data in _alerting_events:
                alerting_events_item = AlertingEventInFlatAlertingDataRep.from_dict(
                    alerting_events_item_data
                )

                alerting_events.append(alerting_events_item)

        alerting_data_flat_rep = cls(
            json_layout=json_layout,
            scenario_fired_events=scenario_fired_events,
            enrichment=enrichment,
            contributing_objects=contributing_objects,
            workspaces=workspaces,
            workspace_members=workspace_members,
            alerting_events=alerting_events,
        )

        alerting_data_flat_rep.additional_properties = d
        return alerting_data_flat_rep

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

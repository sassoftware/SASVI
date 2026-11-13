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
    from ..models.link import Link


T = TypeVar("T", bound="ContributingObjectFlatRep")


@_attrs_define
class ContributingObjectFlatRep:
    """A contributing object flag representation in the flat format.

    Attributes:
        alerting_event_id (str | Unset):
        scenario_fired_event_id (str | Unset):
        contributing_object_type (str | Unset):
        contributing_object_id (str | Unset):
        workspace_flag (bool | Unset):
        triggering_flag (bool | Unset):
        links (list[Link] | Unset):
    """

    alerting_event_id: str | Unset = UNSET
    scenario_fired_event_id: str | Unset = UNSET
    contributing_object_type: str | Unset = UNSET
    contributing_object_id: str | Unset = UNSET
    workspace_flag: bool | Unset = UNSET
    triggering_flag: bool | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alerting_event_id = self.alerting_event_id

        scenario_fired_event_id = self.scenario_fired_event_id

        contributing_object_type = self.contributing_object_type

        contributing_object_id = self.contributing_object_id

        workspace_flag = self.workspace_flag

        triggering_flag = self.triggering_flag

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if alerting_event_id is not UNSET:
            field_dict["alertingEventId"] = alerting_event_id
        if scenario_fired_event_id is not UNSET:
            field_dict["scenarioFiredEventId"] = scenario_fired_event_id
        if contributing_object_type is not UNSET:
            field_dict["contributingObjectType"] = contributing_object_type
        if contributing_object_id is not UNSET:
            field_dict["contributingObjectId"] = contributing_object_id
        if workspace_flag is not UNSET:
            field_dict["workspaceFlag"] = workspace_flag
        if triggering_flag is not UNSET:
            field_dict["triggeringFlag"] = triggering_flag
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        alerting_event_id = d.pop("alertingEventId", UNSET)

        scenario_fired_event_id = d.pop("scenarioFiredEventId", UNSET)

        contributing_object_type = d.pop("contributingObjectType", UNSET)

        contributing_object_id = d.pop("contributingObjectId", UNSET)

        workspace_flag = d.pop("workspaceFlag", UNSET)

        triggering_flag = d.pop("triggeringFlag", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        contributing_object_flat_rep = cls(
            alerting_event_id=alerting_event_id,
            scenario_fired_event_id=scenario_fired_event_id,
            contributing_object_type=contributing_object_type,
            contributing_object_id=contributing_object_id,
            workspace_flag=workspace_flag,
            triggering_flag=triggering_flag,
            links=links,
        )

        contributing_object_flat_rep.additional_properties = d
        return contributing_object_flat_rep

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

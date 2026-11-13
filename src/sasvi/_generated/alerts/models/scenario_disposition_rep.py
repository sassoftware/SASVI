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


T = TypeVar("T", bound="ScenarioDispositionRep")


@_attrs_define
class ScenarioDispositionRep:
    """A scenario disposition representation.

    Attributes:
        version (int | Unset):
        scenario_id (str | Unset):
        scenario_name (str | Unset):
        disposition_id (str | Unset):
        scenario_fired_event_id (str | Unset):
        disposition_definition_id (str | Unset):
        disposition_resolution (str | Unset):
        alert_id (str | Unset):
        alert_version (int | Unset):
        display_order (int | Unset):
        recency_rank (int | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    version: int | Unset = UNSET
    scenario_id: str | Unset = UNSET
    scenario_name: str | Unset = UNSET
    disposition_id: str | Unset = UNSET
    scenario_fired_event_id: str | Unset = UNSET
    disposition_definition_id: str | Unset = UNSET
    disposition_resolution: str | Unset = UNSET
    alert_id: str | Unset = UNSET
    alert_version: int | Unset = UNSET
    display_order: int | Unset = UNSET
    recency_rank: int | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        scenario_id = self.scenario_id

        scenario_name = self.scenario_name

        disposition_id = self.disposition_id

        scenario_fired_event_id = self.scenario_fired_event_id

        disposition_definition_id = self.disposition_definition_id

        disposition_resolution = self.disposition_resolution

        alert_id = self.alert_id

        alert_version = self.alert_version

        display_order = self.display_order

        recency_rank = self.recency_rank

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
        if version is not UNSET:
            field_dict["version"] = version
        if scenario_id is not UNSET:
            field_dict["scenarioId"] = scenario_id
        if scenario_name is not UNSET:
            field_dict["scenarioName"] = scenario_name
        if disposition_id is not UNSET:
            field_dict["dispositionId"] = disposition_id
        if scenario_fired_event_id is not UNSET:
            field_dict["scenarioFiredEventId"] = scenario_fired_event_id
        if disposition_definition_id is not UNSET:
            field_dict["dispositionDefinitionId"] = disposition_definition_id
        if disposition_resolution is not UNSET:
            field_dict["dispositionResolution"] = disposition_resolution
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if alert_version is not UNSET:
            field_dict["alertVersion"] = alert_version
        if display_order is not UNSET:
            field_dict["displayOrder"] = display_order
        if recency_rank is not UNSET:
            field_dict["recencyRank"] = recency_rank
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
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        scenario_id = d.pop("scenarioId", UNSET)

        scenario_name = d.pop("scenarioName", UNSET)

        disposition_id = d.pop("dispositionId", UNSET)

        scenario_fired_event_id = d.pop("scenarioFiredEventId", UNSET)

        disposition_definition_id = d.pop("dispositionDefinitionId", UNSET)

        disposition_resolution = d.pop("dispositionResolution", UNSET)

        alert_id = d.pop("alertId", UNSET)

        alert_version = d.pop("alertVersion", UNSET)

        display_order = d.pop("displayOrder", UNSET)

        recency_rank = d.pop("recencyRank", UNSET)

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

        scenario_disposition_rep = cls(
            version=version,
            scenario_id=scenario_id,
            scenario_name=scenario_name,
            disposition_id=disposition_id,
            scenario_fired_event_id=scenario_fired_event_id,
            disposition_definition_id=disposition_definition_id,
            disposition_resolution=disposition_resolution,
            alert_id=alert_id,
            alert_version=alert_version,
            display_order=display_order,
            recency_rank=recency_rank,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        scenario_disposition_rep.additional_properties = d
        return scenario_disposition_rep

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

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


T = TypeVar("T", bound="ScenarioRep")


@_attrs_define
class ScenarioRep:
    """A scenario representation.

    Attributes:
        links (list[Link] | Unset):
        version (int | Unset):
        scenario_id (str | Unset):
        scenario_name (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        scenario_description (str | Unset):
        strategy_id (str | Unset):
    """

    links: list[Link] | Unset = UNSET
    version: int | Unset = UNSET
    scenario_id: str | Unset = UNSET
    scenario_name: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    scenario_description: str | Unset = UNSET
    strategy_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        version = self.version

        scenario_id = self.scenario_id

        scenario_name = self.scenario_name

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        scenario_description = self.scenario_description

        strategy_id = self.strategy_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if links is not UNSET:
            field_dict["links"] = links
        if version is not UNSET:
            field_dict["version"] = version
        if scenario_id is not UNSET:
            field_dict["scenarioId"] = scenario_id
        if scenario_name is not UNSET:
            field_dict["scenarioName"] = scenario_name
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if scenario_description is not UNSET:
            field_dict["scenarioDescription"] = scenario_description
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        version = d.pop("version", UNSET)

        scenario_id = d.pop("scenarioId", UNSET)

        scenario_name = d.pop("scenarioName", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        scenario_description = d.pop("scenarioDescription", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        scenario_rep = cls(
            links=links,
            version=version,
            scenario_id=scenario_id,
            scenario_name=scenario_name,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            scenario_description=scenario_description,
            strategy_id=strategy_id,
        )

        scenario_rep.additional_properties = d
        return scenario_rep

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

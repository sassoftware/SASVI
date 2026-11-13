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


T = TypeVar("T", bound="ScenarioDispositionSummaryRep")


@_attrs_define
class ScenarioDispositionSummaryRep:
    """A scenario disposition summary representation.

    Attributes:
        version (int | Unset):
        scenario_id (str | Unset):
        number_productive (int | Unset):
        number_non_productive (int | Unset):
        number_indeterminate (int | Unset):
        effectiveness_ratio (float | Unset):
        start_date_time (str | Unset):
        end_date_time (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    version: int | Unset = UNSET
    scenario_id: str | Unset = UNSET
    number_productive: int | Unset = UNSET
    number_non_productive: int | Unset = UNSET
    number_indeterminate: int | Unset = UNSET
    effectiveness_ratio: float | Unset = UNSET
    start_date_time: str | Unset = UNSET
    end_date_time: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        scenario_id = self.scenario_id

        number_productive = self.number_productive

        number_non_productive = self.number_non_productive

        number_indeterminate = self.number_indeterminate

        effectiveness_ratio = self.effectiveness_ratio

        start_date_time = self.start_date_time

        end_date_time = self.end_date_time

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
        if number_productive is not UNSET:
            field_dict["numberProductive"] = number_productive
        if number_non_productive is not UNSET:
            field_dict["numberNonProductive"] = number_non_productive
        if number_indeterminate is not UNSET:
            field_dict["numberIndeterminate"] = number_indeterminate
        if effectiveness_ratio is not UNSET:
            field_dict["effectivenessRatio"] = effectiveness_ratio
        if start_date_time is not UNSET:
            field_dict["startDateTime"] = start_date_time
        if end_date_time is not UNSET:
            field_dict["endDateTime"] = end_date_time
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

        number_productive = d.pop("numberProductive", UNSET)

        number_non_productive = d.pop("numberNonProductive", UNSET)

        number_indeterminate = d.pop("numberIndeterminate", UNSET)

        effectiveness_ratio = d.pop("effectivenessRatio", UNSET)

        start_date_time = d.pop("startDateTime", UNSET)

        end_date_time = d.pop("endDateTime", UNSET)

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

        scenario_disposition_summary_rep = cls(
            version=version,
            scenario_id=scenario_id,
            number_productive=number_productive,
            number_non_productive=number_non_productive,
            number_indeterminate=number_indeterminate,
            effectiveness_ratio=effectiveness_ratio,
            start_date_time=start_date_time,
            end_date_time=end_date_time,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        scenario_disposition_summary_rep.additional_properties = d
        return scenario_disposition_summary_rep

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

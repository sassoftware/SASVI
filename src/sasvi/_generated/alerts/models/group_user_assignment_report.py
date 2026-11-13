# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GroupUserAssignmentReport")


@_attrs_define
class GroupUserAssignmentReport:
    """A group user assignment report representation.

    Attributes:
        version (int | Unset):
        user_id (str | Unset):
        user_name (str | Unset):
        group_id (str | Unset):
        group_name (str | Unset):
        group_aggregate (bool | Unset):
        active (float | Unset):
        suppressed (float | Unset):
        assigned (float | Unset):
        unassigned (float | Unset):
        median_time_assigned (float | Unset):
        sfe_count (float | Unset):
    """

    version: int | Unset = UNSET
    user_id: str | Unset = UNSET
    user_name: str | Unset = UNSET
    group_id: str | Unset = UNSET
    group_name: str | Unset = UNSET
    group_aggregate: bool | Unset = UNSET
    active: float | Unset = UNSET
    suppressed: float | Unset = UNSET
    assigned: float | Unset = UNSET
    unassigned: float | Unset = UNSET
    median_time_assigned: float | Unset = UNSET
    sfe_count: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        user_id = self.user_id

        user_name = self.user_name

        group_id = self.group_id

        group_name = self.group_name

        group_aggregate = self.group_aggregate

        active = self.active

        suppressed = self.suppressed

        assigned = self.assigned

        unassigned = self.unassigned

        median_time_assigned = self.median_time_assigned

        sfe_count = self.sfe_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if user_id is not UNSET:
            field_dict["userId"] = user_id
        if user_name is not UNSET:
            field_dict["userName"] = user_name
        if group_id is not UNSET:
            field_dict["groupId"] = group_id
        if group_name is not UNSET:
            field_dict["groupName"] = group_name
        if group_aggregate is not UNSET:
            field_dict["groupAggregate"] = group_aggregate
        if active is not UNSET:
            field_dict["active"] = active
        if suppressed is not UNSET:
            field_dict["suppressed"] = suppressed
        if assigned is not UNSET:
            field_dict["assigned"] = assigned
        if unassigned is not UNSET:
            field_dict["unassigned"] = unassigned
        if median_time_assigned is not UNSET:
            field_dict["medianTimeAssigned"] = median_time_assigned
        if sfe_count is not UNSET:
            field_dict["sfeCount"] = sfe_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        user_id = d.pop("userId", UNSET)

        user_name = d.pop("userName", UNSET)

        group_id = d.pop("groupId", UNSET)

        group_name = d.pop("groupName", UNSET)

        group_aggregate = d.pop("groupAggregate", UNSET)

        active = d.pop("active", UNSET)

        suppressed = d.pop("suppressed", UNSET)

        assigned = d.pop("assigned", UNSET)

        unassigned = d.pop("unassigned", UNSET)

        median_time_assigned = d.pop("medianTimeAssigned", UNSET)

        sfe_count = d.pop("sfeCount", UNSET)

        group_user_assignment_report = cls(
            version=version,
            user_id=user_id,
            user_name=user_name,
            group_id=group_id,
            group_name=group_name,
            group_aggregate=group_aggregate,
            active=active,
            suppressed=suppressed,
            assigned=assigned,
            unassigned=unassigned,
            median_time_assigned=median_time_assigned,
            sfe_count=sfe_count,
        )

        group_user_assignment_report.additional_properties = d
        return group_user_assignment_report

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

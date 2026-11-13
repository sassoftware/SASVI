# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GroupUserReport")


@_attrs_define
class GroupUserReport:
    """A group user report representation.

    Attributes:
        version (int | Unset):
        user_id (str | Unset):
        user_name (str | Unset):
        group_id (str | Unset):
        group_name (str | Unset):
        group_aggregate (bool | Unset):
        productive (float | Unset):
        un_productive (float | Unset):
        indeterminate (float | Unset):
        total (float | Unset):
        accept_rate (float | Unset):
        time_spent (float | Unset):
        productive_bulk (float | Unset):
        un_productive_bulk (float | Unset):
        indeterminate_bulk (float | Unset):
        total_bulk (float | Unset):
    """

    version: int | Unset = UNSET
    user_id: str | Unset = UNSET
    user_name: str | Unset = UNSET
    group_id: str | Unset = UNSET
    group_name: str | Unset = UNSET
    group_aggregate: bool | Unset = UNSET
    productive: float | Unset = UNSET
    un_productive: float | Unset = UNSET
    indeterminate: float | Unset = UNSET
    total: float | Unset = UNSET
    accept_rate: float | Unset = UNSET
    time_spent: float | Unset = UNSET
    productive_bulk: float | Unset = UNSET
    un_productive_bulk: float | Unset = UNSET
    indeterminate_bulk: float | Unset = UNSET
    total_bulk: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        user_id = self.user_id

        user_name = self.user_name

        group_id = self.group_id

        group_name = self.group_name

        group_aggregate = self.group_aggregate

        productive = self.productive

        un_productive = self.un_productive

        indeterminate = self.indeterminate

        total = self.total

        accept_rate = self.accept_rate

        time_spent = self.time_spent

        productive_bulk = self.productive_bulk

        un_productive_bulk = self.un_productive_bulk

        indeterminate_bulk = self.indeterminate_bulk

        total_bulk = self.total_bulk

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
        if productive is not UNSET:
            field_dict["productive"] = productive
        if un_productive is not UNSET:
            field_dict["unProductive"] = un_productive
        if indeterminate is not UNSET:
            field_dict["indeterminate"] = indeterminate
        if total is not UNSET:
            field_dict["total"] = total
        if accept_rate is not UNSET:
            field_dict["acceptRate"] = accept_rate
        if time_spent is not UNSET:
            field_dict["timeSpent"] = time_spent
        if productive_bulk is not UNSET:
            field_dict["productiveBulk"] = productive_bulk
        if un_productive_bulk is not UNSET:
            field_dict["unProductiveBulk"] = un_productive_bulk
        if indeterminate_bulk is not UNSET:
            field_dict["indeterminateBulk"] = indeterminate_bulk
        if total_bulk is not UNSET:
            field_dict["totalBulk"] = total_bulk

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

        productive = d.pop("productive", UNSET)

        un_productive = d.pop("unProductive", UNSET)

        indeterminate = d.pop("indeterminate", UNSET)

        total = d.pop("total", UNSET)

        accept_rate = d.pop("acceptRate", UNSET)

        time_spent = d.pop("timeSpent", UNSET)

        productive_bulk = d.pop("productiveBulk", UNSET)

        un_productive_bulk = d.pop("unProductiveBulk", UNSET)

        indeterminate_bulk = d.pop("indeterminateBulk", UNSET)

        total_bulk = d.pop("totalBulk", UNSET)

        group_user_report = cls(
            version=version,
            user_id=user_id,
            user_name=user_name,
            group_id=group_id,
            group_name=group_name,
            group_aggregate=group_aggregate,
            productive=productive,
            un_productive=un_productive,
            indeterminate=indeterminate,
            total=total,
            accept_rate=accept_rate,
            time_spent=time_spent,
            productive_bulk=productive_bulk,
            un_productive_bulk=un_productive_bulk,
            indeterminate_bulk=indeterminate_bulk,
            total_bulk=total_bulk,
        )

        group_user_report.additional_properties = d
        return group_user_report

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StyleCommonProperties")


@_attrs_define
class StyleCommonProperties:
    """The shared style icon properties for a condition. When the condition is true, the style is applied.

    Attributes:
        id (str | Unset): A unique ID value for the style properties.
        condition_id (str | Unset): The ID of the condition with which the style is associated.
        evaluation_order (int | Unset): The order in which the condition should be evaluated.
    """

    id: str | Unset = UNSET
    condition_id: str | Unset = UNSET
    evaluation_order: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        condition_id = self.condition_id

        evaluation_order = self.evaluation_order

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if condition_id is not UNSET:
            field_dict["conditionId"] = condition_id
        if evaluation_order is not UNSET:
            field_dict["evaluationOrder"] = evaluation_order

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        condition_id = d.pop("conditionId", UNSET)

        evaluation_order = d.pop("evaluationOrder", UNSET)

        style_common_properties = cls(
            id=id,
            condition_id=condition_id,
            evaluation_order=evaluation_order,
        )

        style_common_properties.additional_properties = d
        return style_common_properties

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

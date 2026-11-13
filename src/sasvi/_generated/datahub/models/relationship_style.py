# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.relationship_style_dash_type import (
    RelationshipStyleDashType,
    check_relationship_style_dash_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="RelationshipStyle")


@_attrs_define
class RelationshipStyle:
    """The properties for styling of links for a relationship type.

    Attributes:
        id (str | Unset): A unique ID value for the style properties.
        condition_id (str | Unset): The ID of the condition with which the style is associated.
        evaluation_order (int | Unset): The order in which the condition should be evaluated.
        color (str | Unset): The color of links that are displayed in network view for this relationship type.
        width (float | Unset): The width of links that are displayed in network view for this relationship type. Specify
            a whole number.
        dash_type (RelationshipStyleDashType | Unset): The type of line that is displayed when viewing a relationship
            link.
    """

    id: str | Unset = UNSET
    condition_id: str | Unset = UNSET
    evaluation_order: int | Unset = UNSET
    color: str | Unset = UNSET
    width: float | Unset = UNSET
    dash_type: RelationshipStyleDashType | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        condition_id = self.condition_id

        evaluation_order = self.evaluation_order

        color = self.color

        width = self.width

        dash_type: str | Unset = UNSET
        if not isinstance(self.dash_type, Unset):
            dash_type = self.dash_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if condition_id is not UNSET:
            field_dict["conditionId"] = condition_id
        if evaluation_order is not UNSET:
            field_dict["evaluationOrder"] = evaluation_order
        if color is not UNSET:
            field_dict["color"] = color
        if width is not UNSET:
            field_dict["width"] = width
        if dash_type is not UNSET:
            field_dict["dashType"] = dash_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        condition_id = d.pop("conditionId", UNSET)

        evaluation_order = d.pop("evaluationOrder", UNSET)

        color = d.pop("color", UNSET)

        width = d.pop("width", UNSET)

        _dash_type = d.pop("dashType", UNSET)
        if _dash_type is None:
            _dash_type = null_as_unset(cls.__name__, "dashType")
        dash_type: RelationshipStyleDashType | Unset
        if isinstance(_dash_type, Unset):
            dash_type = UNSET
        else:
            dash_type = check_relationship_style_dash_type(_dash_type)

        relationship_style = cls(
            id=id,
            condition_id=condition_id,
            evaluation_order=evaluation_order,
            color=color,
            width=width,
            dash_type=dash_type,
        )

        relationship_style.additional_properties = d
        return relationship_style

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

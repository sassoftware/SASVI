# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EntityStyle")


@_attrs_define
class EntityStyle:
    """The properties for styling an icon, nodes, and map pins for an entity type. The style is tied to a condition. When
    the condition is true, the style is applied.

        Attributes:
            id (str | Unset): A unique ID value for the style properties.
            condition_id (str | Unset): The ID of the condition with which the style is associated.
            evaluation_order (int | Unset): The order in which the condition should be evaluated.
            icon_name (str | Unset): The name of the icon properties.
            marker_code (str | Unset): A hexadecimal color value for the background color to use for map pins.
            node_color (str | Unset): A hexadecimal color value to use when an object is represented as a node.
            border_color (str | Unset): A hexadecimal color value to use for the node border.
            border_width (float | Unset): The width of the node border.
    """

    id: str | Unset = UNSET
    condition_id: str | Unset = UNSET
    evaluation_order: int | Unset = UNSET
    icon_name: str | Unset = UNSET
    marker_code: str | Unset = UNSET
    node_color: str | Unset = UNSET
    border_color: str | Unset = UNSET
    border_width: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        condition_id = self.condition_id

        evaluation_order = self.evaluation_order

        icon_name = self.icon_name

        marker_code = self.marker_code

        node_color = self.node_color

        border_color = self.border_color

        border_width = self.border_width

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if condition_id is not UNSET:
            field_dict["conditionId"] = condition_id
        if evaluation_order is not UNSET:
            field_dict["evaluationOrder"] = evaluation_order
        if icon_name is not UNSET:
            field_dict["iconName"] = icon_name
        if marker_code is not UNSET:
            field_dict["markerCode"] = marker_code
        if node_color is not UNSET:
            field_dict["nodeColor"] = node_color
        if border_color is not UNSET:
            field_dict["borderColor"] = border_color
        if border_width is not UNSET:
            field_dict["borderWidth"] = border_width

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        condition_id = d.pop("conditionId", UNSET)

        evaluation_order = d.pop("evaluationOrder", UNSET)

        icon_name = d.pop("iconName", UNSET)

        marker_code = d.pop("markerCode", UNSET)

        node_color = d.pop("nodeColor", UNSET)

        border_color = d.pop("borderColor", UNSET)

        border_width = d.pop("borderWidth", UNSET)

        entity_style = cls(
            id=id,
            condition_id=condition_id,
            evaluation_order=evaluation_order,
            icon_name=icon_name,
            marker_code=marker_code,
            node_color=node_color,
            border_color=border_color,
            border_width=border_width,
        )

        entity_style.additional_properties = d
        return entity_style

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

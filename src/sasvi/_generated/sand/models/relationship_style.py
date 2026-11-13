# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RelationshipStyle")


@_attrs_define
class RelationshipStyle:
    """A collection of properties that determine the style for a relationship.

    Attributes:
        color (str | Unset): The line color.
        width (int | Unset): The width of the line in pixels.
        dash_type (str | Unset): The type of dashes to use for the line.
    """

    color: str | Unset = UNSET
    width: int | Unset = UNSET
    dash_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        color = self.color

        width = self.width

        dash_type = self.dash_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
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
        color = d.pop("color", UNSET)

        width = d.pop("width", UNSET)

        dash_type = d.pop("dashType", UNSET)

        relationship_style = cls(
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

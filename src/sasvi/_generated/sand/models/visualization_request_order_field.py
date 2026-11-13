# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_order_field_direction import (
    VisualizationRequestOrderFieldDirection,
    check_visualization_request_order_field_direction,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationRequestOrderField")


@_attrs_define
class VisualizationRequestOrderField:
    """The configuration for ordering by the values in a single field.

    Attributes:
        name (str | Unset): The name of the field.
        entity_type (str | Unset): The name of the object type containing the field.
        direction (VisualizationRequestOrderFieldDirection | Unset): The order direction.
    """

    name: str | Unset = UNSET
    entity_type: str | Unset = UNSET
    direction: VisualizationRequestOrderFieldDirection | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        entity_type = self.entity_type

        direction: str | Unset = UNSET
        if not isinstance(self.direction, Unset):
            direction = self.direction

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if entity_type is not UNSET:
            field_dict["entityType"] = entity_type
        if direction is not UNSET:
            field_dict["direction"] = direction

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        entity_type = d.pop("entityType", UNSET)

        _direction = d.pop("direction", UNSET)
        if _direction is None:
            _direction = null_as_unset(cls.__name__, "direction")
        direction: VisualizationRequestOrderFieldDirection | Unset
        if isinstance(_direction, Unset):
            direction = UNSET
        else:
            direction = check_visualization_request_order_field_direction(_direction)

        visualization_request_order_field = cls(
            name=name,
            entity_type=entity_type,
            direction=direction,
        )

        visualization_request_order_field.additional_properties = d
        return visualization_request_order_field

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

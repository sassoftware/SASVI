# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_order_direction import (
    VisualizationRequestOrderDirection,
    check_visualization_request_order_direction,
)
from ..models.visualization_request_order_type import (
    VisualizationRequestOrderType,
    check_visualization_request_order_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visualization_request_order_field import VisualizationRequestOrderField


T = TypeVar("T", bound="VisualizationRequestOrder")


@_attrs_define
class VisualizationRequestOrder:
    """The means by which the search results are to be ordered.

    Attributes:
        type_ (VisualizationRequestOrderType | Unset): The type of order. Accepted values are doc (provides a consistent
            order), field (orders by field values), and score (orders by relevance in relation to the query).
        direction (VisualizationRequestOrderDirection | Unset): The order direction if the type is doc or score. The
            default value for doc is ascending while the default for score is descending.
        fields (list[VisualizationRequestOrderField] | Unset): The fields to base the ordering on if the type is field.
    """

    type_: VisualizationRequestOrderType | Unset = UNSET
    direction: VisualizationRequestOrderDirection | Unset = UNSET
    fields: list[VisualizationRequestOrderField] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        direction: str | Unset = UNSET
        if not isinstance(self.direction, Unset):
            direction = self.direction

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if direction is not UNSET:
            field_dict["direction"] = direction
        if fields is not UNSET:
            field_dict["fields"] = fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_request_order_field import (
            VisualizationRequestOrderField,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationRequestOrderType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_request_order_type(_type_)

        _direction = d.pop("direction", UNSET)
        if _direction is None:
            _direction = null_as_unset(cls.__name__, "direction")
        direction: VisualizationRequestOrderDirection | Unset
        if isinstance(_direction, Unset):
            direction = UNSET
        else:
            direction = check_visualization_request_order_direction(_direction)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[VisualizationRequestOrderField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = VisualizationRequestOrderField.from_dict(fields_item_data)

                fields.append(fields_item)

        visualization_request_order = cls(
            type_=type_,
            direction=direction,
            fields=fields,
        )

        visualization_request_order.additional_properties = d
        return visualization_request_order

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

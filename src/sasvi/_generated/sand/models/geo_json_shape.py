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
    from ..models.geo_json_shape_shape import GeoJsonShapeShape


T = TypeVar("T", bound="GeoJsonShape")


@_attrs_define
class GeoJsonShape:
    """A GeoJSON shape for use in the shape filter.

    Attributes:
        id (str | Unset): The unique identifier of the GeoJSON shape.
        solution (str | Unset): The name of the solution. Default: 'default'.
        name (str | Unset): The optional name of the GeoJSON shape.
        group (str | Unset): The optional group of the GeoJSON shape.
        shape (GeoJsonShapeShape | Unset): The GeoJSON representation of the shape. The shape can be any GeoJSON
            geometry or a GeoJSON geometry collection.
    """

    id: str | Unset = UNSET
    solution: str | Unset = "default"
    name: str | Unset = UNSET
    group: str | Unset = UNSET
    shape: GeoJsonShapeShape | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        solution = self.solution

        name = self.name

        group = self.group

        shape: dict[str, Any] | Unset = UNSET
        if not isinstance(self.shape, Unset):
            shape = self.shape.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if solution is not UNSET:
            field_dict["solution"] = solution
        if name is not UNSET:
            field_dict["name"] = name
        if group is not UNSET:
            field_dict["group"] = group
        if shape is not UNSET:
            field_dict["shape"] = shape

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_json_shape_shape import GeoJsonShapeShape  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        solution = d.pop("solution", UNSET)

        name = d.pop("name", UNSET)

        group = d.pop("group", UNSET)

        _shape = d.pop("shape", UNSET)
        if _shape is None:
            _shape = null_as_unset(cls.__name__, "shape")
        shape: GeoJsonShapeShape | Unset
        if isinstance(_shape, Unset):
            shape = UNSET
        else:
            shape = GeoJsonShapeShape.from_dict(_shape)

        geo_json_shape = cls(
            id=id,
            solution=solution,
            name=name,
            group=group,
            shape=shape,
        )

        geo_json_shape.additional_properties = d
        return geo_json_shape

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

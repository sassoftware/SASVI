# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.filter_type_shape_relation import (
    FilterTypeShapeRelation,
    check_filter_type_shape_relation,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.filter_type_shape_shape import FilterTypeShapeShape


T = TypeVar("T", bound="FilterTypeShape")


@_attrs_define
class FilterTypeShape:
    """Filters objects based on geo data in the form of events. Objects containing a geo event whose location relates to
    the specified GeoJSON shape are included in the search results.

        Attributes:
            relation (FilterTypeShapeRelation | Unset): The spatial relation operator to use.
            shape (FilterTypeShapeShape | Unset): The GeoJSON representation of the shape.
            id (str | Unset): The identifier of a pre-configured GeoJSON shape to be used instead of an explicit shape.
    """

    relation: FilterTypeShapeRelation | Unset = UNSET
    shape: FilterTypeShapeShape | Unset = UNSET
    id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        relation: str | Unset = UNSET
        if not isinstance(self.relation, Unset):
            relation = self.relation

        shape: dict[str, Any] | Unset = UNSET
        if not isinstance(self.shape, Unset):
            shape = self.shape.to_dict()

        id = self.id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if relation is not UNSET:
            field_dict["relation"] = relation
        if shape is not UNSET:
            field_dict["shape"] = shape
        if id is not UNSET:
            field_dict["id"] = id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.filter_type_shape_shape import FilterTypeShapeShape  # noqa: PLC0415

        d = dict(src_dict)
        _relation = d.pop("relation", UNSET)
        if _relation is None:
            _relation = null_as_unset(cls.__name__, "relation")
        relation: FilterTypeShapeRelation | Unset
        if isinstance(_relation, Unset):
            relation = UNSET
        else:
            relation = check_filter_type_shape_relation(_relation)

        _shape = d.pop("shape", UNSET)
        if _shape is None:
            _shape = null_as_unset(cls.__name__, "shape")
        shape: FilterTypeShapeShape | Unset
        if isinstance(_shape, Unset):
            shape = UNSET
        else:
            shape = FilterTypeShapeShape.from_dict(_shape)

        id = d.pop("id", UNSET)

        filter_type_shape = cls(
            relation=relation,
            shape=shape,
            id=id,
        )

        filter_type_shape.additional_properties = d
        return filter_type_shape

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

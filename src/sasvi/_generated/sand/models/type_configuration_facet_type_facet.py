# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.type_configuration_facet_type import (
    TypeConfigurationFacetType,
    check_type_configuration_facet_type,
)
from ..models.type_configuration_facet_type_facet_order_by import (
    TypeConfigurationFacetTypeFacetOrderBy,
    check_type_configuration_facet_type_facet_order_by,
)
from ..models.type_configuration_facet_type_facet_order_direction import (
    TypeConfigurationFacetTypeFacetOrderDirection,
    check_type_configuration_facet_type_facet_order_direction,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="TypeConfigurationFacetTypeFacet")


@_attrs_define
class TypeConfigurationFacetTypeFacet:
    """The type facet produces a set of hit counts categorized by object type.

    Attributes:
        version (int | Unset): The representation version (1).
        type_ (TypeConfigurationFacetType | Unset): The type of this facet object. The value of this property determines
            which other properties are expected.
        limit (int | Unset): The maximum number of buckets to include in the result. The default value is 0, or no
            limit.
        display_limit (int | Unset): The maximum number of buckets to display in a UI. This is intended to be used when
            screen space is limited.
        min_doc_count (int | Unset): The minimum hit count each bucket must have to be included in the result. Accepted
            values are 0 (no restriction) and 1 (buckets must have a hit count greater than or equal to one to be included).
        order_by (TypeConfigurationFacetTypeFacetOrderBy | Unset): Specifies how the buckets are to be ordered. Accepted
            values are count (to order the buckets by hit count) and alpha (to order the buckets by type name in this case).
        order_direction (TypeConfigurationFacetTypeFacetOrderDirection | Unset): Specifies the direction in which the
            buckets are to be ordered. Accepted values are asc (for ascending) and desc (for descending).
    """

    version: int | Unset = UNSET
    type_: TypeConfigurationFacetType | Unset = UNSET
    limit: int | Unset = UNSET
    display_limit: int | Unset = UNSET
    min_doc_count: int | Unset = UNSET
    order_by: TypeConfigurationFacetTypeFacetOrderBy | Unset = UNSET
    order_direction: TypeConfigurationFacetTypeFacetOrderDirection | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        limit = self.limit

        display_limit = self.display_limit

        min_doc_count = self.min_doc_count

        order_by: str | Unset = UNSET
        if not isinstance(self.order_by, Unset):
            order_by = self.order_by

        order_direction: str | Unset = UNSET
        if not isinstance(self.order_direction, Unset):
            order_direction = self.order_direction

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if type_ is not UNSET:
            field_dict["type"] = type_
        if limit is not UNSET:
            field_dict["limit"] = limit
        if display_limit is not UNSET:
            field_dict["displayLimit"] = display_limit
        if min_doc_count is not UNSET:
            field_dict["minDocCount"] = min_doc_count
        if order_by is not UNSET:
            field_dict["orderBy"] = order_by
        if order_direction is not UNSET:
            field_dict["orderDirection"] = order_direction

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: TypeConfigurationFacetType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_type_configuration_facet_type(_type_)

        limit = d.pop("limit", UNSET)

        display_limit = d.pop("displayLimit", UNSET)

        min_doc_count = d.pop("minDocCount", UNSET)

        _order_by = d.pop("orderBy", UNSET)
        if _order_by is None:
            _order_by = null_as_unset(cls.__name__, "orderBy")
        order_by: TypeConfigurationFacetTypeFacetOrderBy | Unset
        if isinstance(_order_by, Unset):
            order_by = UNSET
        else:
            order_by = check_type_configuration_facet_type_facet_order_by(_order_by)

        _order_direction = d.pop("orderDirection", UNSET)
        if _order_direction is None:
            _order_direction = null_as_unset(cls.__name__, "orderDirection")
        order_direction: TypeConfigurationFacetTypeFacetOrderDirection | Unset
        if isinstance(_order_direction, Unset):
            order_direction = UNSET
        else:
            order_direction = check_type_configuration_facet_type_facet_order_direction(
                _order_direction
            )

        type_configuration_facet_type_facet = cls(
            version=version,
            type_=type_,
            limit=limit,
            display_limit=display_limit,
            min_doc_count=min_doc_count,
            order_by=order_by,
            order_direction=order_direction,
        )

        type_configuration_facet_type_facet.additional_properties = d
        return type_configuration_facet_type_facet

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

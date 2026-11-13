# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.type_configuration_facet_range_filter_from_type import (
    TypeConfigurationFacetRangeFilterFromType,
    check_type_configuration_facet_range_filter_from_type,
)
from ..models.type_configuration_facet_range_filter_to_type import (
    TypeConfigurationFacetRangeFilterToType,
    check_type_configuration_facet_range_filter_to_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="TypeConfigurationFacetRangeFilter")


@_attrs_define
class TypeConfigurationFacetRangeFilter:
    """The filter options intended as a guide for user entered filters on this field. The administrator is responsible for
    defining these appropriate to the client and customer deployment should they want to allow users to enter their own
    filters

        Attributes:
            allow_exact (bool | Unset): If true, clients should allow users to define their own filter on exact numerical
                values.
            allow_range (bool | Unset): If true, clients should allow users to define their own range filter (rather than
                using one of the configured ranges).
            from_type (TypeConfigurationFacetRangeFilterFromType | Unset): One of gt or gte indicating what the from range
                parameter should be.
            to_type (TypeConfigurationFacetRangeFilterToType | Unset): One of lt or lte indicating what the to range
                parameter should be.
            display_format (str | Unset): An optional regular expression or other format string that can be used to validate
                user input.
    """

    allow_exact: bool | Unset = UNSET
    allow_range: bool | Unset = UNSET
    from_type: TypeConfigurationFacetRangeFilterFromType | Unset = UNSET
    to_type: TypeConfigurationFacetRangeFilterToType | Unset = UNSET
    display_format: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allow_exact = self.allow_exact

        allow_range = self.allow_range

        from_type: str | Unset = UNSET
        if not isinstance(self.from_type, Unset):
            from_type = self.from_type

        to_type: str | Unset = UNSET
        if not isinstance(self.to_type, Unset):
            to_type = self.to_type

        display_format = self.display_format

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if allow_exact is not UNSET:
            field_dict["allowExact"] = allow_exact
        if allow_range is not UNSET:
            field_dict["allowRange"] = allow_range
        if from_type is not UNSET:
            field_dict["fromType"] = from_type
        if to_type is not UNSET:
            field_dict["toType"] = to_type
        if display_format is not UNSET:
            field_dict["displayFormat"] = display_format

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allow_exact = d.pop("allowExact", UNSET)

        allow_range = d.pop("allowRange", UNSET)

        _from_type = d.pop("fromType", UNSET)
        if _from_type is None:
            _from_type = null_as_unset(cls.__name__, "fromType")
        from_type: TypeConfigurationFacetRangeFilterFromType | Unset
        if isinstance(_from_type, Unset):
            from_type = UNSET
        else:
            from_type = check_type_configuration_facet_range_filter_from_type(_from_type)

        _to_type = d.pop("toType", UNSET)
        if _to_type is None:
            _to_type = null_as_unset(cls.__name__, "toType")
        to_type: TypeConfigurationFacetRangeFilterToType | Unset
        if isinstance(_to_type, Unset):
            to_type = UNSET
        else:
            to_type = check_type_configuration_facet_range_filter_to_type(_to_type)

        display_format = d.pop("displayFormat", UNSET)

        type_configuration_facet_range_filter = cls(
            allow_exact=allow_exact,
            allow_range=allow_range,
            from_type=from_type,
            to_type=to_type,
            display_format=display_format,
        )

        type_configuration_facet_range_filter.additional_properties = d
        return type_configuration_facet_range_filter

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

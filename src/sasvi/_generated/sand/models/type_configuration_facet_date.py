# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.type_configuration_facet_date_accuracy import (
    TypeConfigurationFacetDateAccuracy,
    check_type_configuration_facet_date_accuracy,
)
from ..models.type_configuration_facet_type import (
    TypeConfigurationFacetType,
    check_type_configuration_facet_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.type_configuration_facet_date_range import TypeConfigurationFacetDateRange
    from ..models.type_configuration_facet_range_filter import TypeConfigurationFacetRangeFilter


T = TypeVar("T", bound="TypeConfigurationFacetDate")


@_attrs_define
class TypeConfigurationFacetDate:
    """The dateRange facet produces a set of hit counts for configured ranges of values for a date field as well as
    supplementary information about which filters a user should be allowed to apply

        Attributes:
            version (int | Unset): The representation version (1).
            type_ (TypeConfigurationFacetType | Unset): The type of this facet object. The value of this property determines
                which other properties are expected.
            field (str | Unset): The name of the field.
            accuracy (TypeConfigurationFacetDateAccuracy | Unset): The accuracy of the filter or range parameters. Date
                values are adjusted to this accuracy level prior to being used in filters.
            filter_ (TypeConfigurationFacetRangeFilter | Unset): The filter options intended as a guide for user entered
                filters on this field. The administrator is responsible for defining these appropriate to the client and
                customer deployment should they want to allow users to enter their own filters
            ranges (list[TypeConfigurationFacetDateRange] | Unset): The administrator is responsible for configuring these
                ranges appropriate to the data in the customer deployment should they want to provide hints as to which range
                filters might be useful to apply when drilling into search results. Whilst the various range parameters are
                optional, at least one must be specified and only one of gt and gte can be specified and similarly for lt and
                lte.
    """

    version: int | Unset = UNSET
    type_: TypeConfigurationFacetType | Unset = UNSET
    field: str | Unset = UNSET
    accuracy: TypeConfigurationFacetDateAccuracy | Unset = UNSET
    filter_: TypeConfigurationFacetRangeFilter | Unset = UNSET
    ranges: list[TypeConfigurationFacetDateRange] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        field = self.field

        accuracy: str | Unset = UNSET
        if not isinstance(self.accuracy, Unset):
            accuracy = self.accuracy

        filter_: dict[str, Any] | Unset = UNSET
        if not isinstance(self.filter_, Unset):
            filter_ = self.filter_.to_dict()

        ranges: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.ranges, Unset):
            ranges = []
            for ranges_item_data in self.ranges:
                ranges_item = ranges_item_data.to_dict()
                ranges.append(ranges_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if type_ is not UNSET:
            field_dict["type"] = type_
        if field is not UNSET:
            field_dict["field"] = field
        if accuracy is not UNSET:
            field_dict["accuracy"] = accuracy
        if filter_ is not UNSET:
            field_dict["filter"] = filter_
        if ranges is not UNSET:
            field_dict["ranges"] = ranges

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.type_configuration_facet_date_range import (
            TypeConfigurationFacetDateRange,  # noqa: PLC0415
        )
        from ..models.type_configuration_facet_range_filter import (
            TypeConfigurationFacetRangeFilter,  # noqa: PLC0415
        )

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

        field = d.pop("field", UNSET)

        _accuracy = d.pop("accuracy", UNSET)
        if _accuracy is None:
            _accuracy = null_as_unset(cls.__name__, "accuracy")
        accuracy: TypeConfigurationFacetDateAccuracy | Unset
        if isinstance(_accuracy, Unset):
            accuracy = UNSET
        else:
            accuracy = check_type_configuration_facet_date_accuracy(_accuracy)

        _filter_ = d.pop("filter", UNSET)
        if _filter_ is None:
            _filter_ = null_as_unset(cls.__name__, "filter")
        filter_: TypeConfigurationFacetRangeFilter | Unset
        if isinstance(_filter_, Unset):
            filter_ = UNSET
        else:
            filter_ = TypeConfigurationFacetRangeFilter.from_dict(_filter_)

        _ranges = d.pop("ranges", UNSET)
        if _ranges is None:
            _ranges = null_as_unset(cls.__name__, "ranges")
        ranges: list[TypeConfigurationFacetDateRange] | Unset = UNSET
        if _ranges is not UNSET:
            ranges = []
            for ranges_item_data in _ranges:
                ranges_item = TypeConfigurationFacetDateRange.from_dict(ranges_item_data)

                ranges.append(ranges_item)

        type_configuration_facet_date = cls(
            version=version,
            type_=type_,
            field=field,
            accuracy=accuracy,
            filter_=filter_,
            ranges=ranges,
        )

        type_configuration_facet_date.additional_properties = d
        return type_configuration_facet_date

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

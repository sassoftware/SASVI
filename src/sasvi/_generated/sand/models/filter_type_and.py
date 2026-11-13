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
    from ..models.filter_type_box import FilterTypeBox
    from ..models.filter_type_date_range import FilterTypeDateRange
    from ..models.filter_type_not import FilterTypeNot
    from ..models.filter_type_or import FilterTypeOr
    from ..models.filter_type_polygon import FilterTypePolygon
    from ..models.filter_type_query import FilterTypeQuery
    from ..models.filter_type_radius import FilterTypeRadius
    from ..models.filter_type_range import FilterTypeRange
    from ..models.filter_type_shape import FilterTypeShape
    from ..models.filter_type_terms import FilterTypeTerms
    from ..models.filter_type_type import FilterTypeType


T = TypeVar("T", bound="FilterTypeAnd")


@_attrs_define
class FilterTypeAnd:
    """This filter combines two or more filter objects using a Boolean AND operation thereby creating the intersection of
    their individual search results

        Attributes:
            filters (list[FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr |
                FilterTypePolygon | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms |
                FilterTypeType] | Unset): The filter objects to combine.
    """

    filters: (
        list[
            FilterTypeAnd
            | FilterTypeBox
            | FilterTypeDateRange
            | FilterTypeNot
            | FilterTypeOr
            | FilterTypePolygon
            | FilterTypeQuery
            | FilterTypeRadius
            | FilterTypeRange
            | FilterTypeShape
            | FilterTypeTerms
            | FilterTypeType
        ]
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.filter_type_box import FilterTypeBox  # noqa: PLC0415
        from ..models.filter_type_date_range import FilterTypeDateRange  # noqa: PLC0415
        from ..models.filter_type_not import FilterTypeNot  # noqa: PLC0415
        from ..models.filter_type_or import FilterTypeOr  # noqa: PLC0415
        from ..models.filter_type_polygon import FilterTypePolygon  # noqa: PLC0415
        from ..models.filter_type_query import FilterTypeQuery  # noqa: PLC0415
        from ..models.filter_type_radius import FilterTypeRadius  # noqa: PLC0415
        from ..models.filter_type_range import FilterTypeRange  # noqa: PLC0415
        from ..models.filter_type_terms import FilterTypeTerms  # noqa: PLC0415
        from ..models.filter_type_type import FilterTypeType  # noqa: PLC0415

        filters: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.filters, Unset):
            filters = []
            for filters_item_data in self.filters:
                filters_item: dict[str, Any]
                if isinstance(filters_item_data, FilterTypeAnd):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeBox):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeDateRange):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeNot):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeOr):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypePolygon):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeQuery):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeRadius):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeRange):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeTerms):
                    filters_item = filters_item_data.to_dict()
                elif isinstance(filters_item_data, FilterTypeType):
                    filters_item = filters_item_data.to_dict()
                else:
                    filters_item = filters_item_data.to_dict()

                filters.append(filters_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if filters is not UNSET:
            field_dict["filters"] = filters

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.filter_type_box import FilterTypeBox  # noqa: PLC0415
        from ..models.filter_type_date_range import FilterTypeDateRange  # noqa: PLC0415
        from ..models.filter_type_not import FilterTypeNot  # noqa: PLC0415
        from ..models.filter_type_or import FilterTypeOr  # noqa: PLC0415
        from ..models.filter_type_polygon import FilterTypePolygon  # noqa: PLC0415
        from ..models.filter_type_query import FilterTypeQuery  # noqa: PLC0415
        from ..models.filter_type_radius import FilterTypeRadius  # noqa: PLC0415
        from ..models.filter_type_range import FilterTypeRange  # noqa: PLC0415
        from ..models.filter_type_shape import FilterTypeShape  # noqa: PLC0415
        from ..models.filter_type_terms import FilterTypeTerms  # noqa: PLC0415
        from ..models.filter_type_type import FilterTypeType  # noqa: PLC0415

        d = dict(src_dict)
        _filters = d.pop("filters", UNSET)
        if _filters is None:
            _filters = null_as_unset(cls.__name__, "filters")
        filters: (
            list[
                FilterTypeAnd
                | FilterTypeBox
                | FilterTypeDateRange
                | FilterTypeNot
                | FilterTypeOr
                | FilterTypePolygon
                | FilterTypeQuery
                | FilterTypeRadius
                | FilterTypeRange
                | FilterTypeShape
                | FilterTypeTerms
                | FilterTypeType
            ]
            | Unset
        ) = UNSET
        if _filters is not UNSET:
            filters = []
            for filters_item_data in _filters:

                def _parse_filters_item(
                    data: object,
                ) -> (
                    FilterTypeAnd
                    | FilterTypeBox
                    | FilterTypeDateRange
                    | FilterTypeNot
                    | FilterTypeOr
                    | FilterTypePolygon
                    | FilterTypeQuery
                    | FilterTypeRadius
                    | FilterTypeRange
                    | FilterTypeShape
                    | FilterTypeTerms
                    | FilterTypeType
                ):
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_0 = FilterTypeAnd.from_dict(data)

                        return componentsschemasfilter_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_1 = FilterTypeBox.from_dict(data)

                        return componentsschemasfilter_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_2 = FilterTypeDateRange.from_dict(data)

                        return componentsschemasfilter_type_2
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_3 = FilterTypeNot.from_dict(data)

                        return componentsschemasfilter_type_3
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_4 = FilterTypeOr.from_dict(data)

                        return componentsschemasfilter_type_4
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_5 = FilterTypePolygon.from_dict(data)

                        return componentsschemasfilter_type_5
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_6 = FilterTypeQuery.from_dict(data)

                        return componentsschemasfilter_type_6
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_7 = FilterTypeRadius.from_dict(data)

                        return componentsschemasfilter_type_7
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_8 = FilterTypeRange.from_dict(data)

                        return componentsschemasfilter_type_8
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_9 = FilterTypeTerms.from_dict(data)

                        return componentsschemasfilter_type_9
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_10 = FilterTypeType.from_dict(data)

                        return componentsschemasfilter_type_10
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemasfilter_type_11 = FilterTypeShape.from_dict(data)

                    return componentsschemasfilter_type_11

                filters_item = _parse_filters_item(filters_item_data)

                filters.append(filters_item)

        filter_type_and = cls(
            filters=filters,
        )

        filter_type_and.additional_properties = d
        return filter_type_and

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.filter_type_and import FilterTypeAnd
    from ..models.filter_type_box import FilterTypeBox
    from ..models.filter_type_date_range import FilterTypeDateRange
    from ..models.filter_type_or import FilterTypeOr
    from ..models.filter_type_polygon import FilterTypePolygon
    from ..models.filter_type_query import FilterTypeQuery
    from ..models.filter_type_radius import FilterTypeRadius
    from ..models.filter_type_range import FilterTypeRange
    from ..models.filter_type_shape import FilterTypeShape
    from ..models.filter_type_terms import FilterTypeTerms
    from ..models.filter_type_type import FilterTypeType


T = TypeVar("T", bound="FilterTypeNot")


@_attrs_define
class FilterTypeNot:
    """This filter applies the Boolean NOT operation to another filter thereby producing the opposite search results of the
    contained filter.

        Attributes:
            filter_ (FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr | FilterTypePolygon
                | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms | FilterTypeType |
                Unset): The different filter types that can be applied to narrow or drill down into the search results. See
                specific filter definitions for more details.
    """

    filter_: (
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
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.filter_type_and import FilterTypeAnd  # noqa: PLC0415
        from ..models.filter_type_box import FilterTypeBox  # noqa: PLC0415
        from ..models.filter_type_date_range import FilterTypeDateRange  # noqa: PLC0415
        from ..models.filter_type_or import FilterTypeOr  # noqa: PLC0415
        from ..models.filter_type_polygon import FilterTypePolygon  # noqa: PLC0415
        from ..models.filter_type_query import FilterTypeQuery  # noqa: PLC0415
        from ..models.filter_type_radius import FilterTypeRadius  # noqa: PLC0415
        from ..models.filter_type_range import FilterTypeRange  # noqa: PLC0415
        from ..models.filter_type_terms import FilterTypeTerms  # noqa: PLC0415
        from ..models.filter_type_type import FilterTypeType  # noqa: PLC0415

        filter_: dict[str, Any] | Unset
        if isinstance(self.filter_, Unset):
            filter_ = UNSET
        elif isinstance(self.filter_, FilterTypeAnd):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeBox):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeDateRange):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeNot):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeOr):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypePolygon):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeQuery):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeRadius):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeRange):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeTerms):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeType):
            filter_ = self.filter_.to_dict()
        else:
            filter_ = self.filter_.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if filter_ is not UNSET:
            field_dict["filter"] = filter_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.filter_type_and import FilterTypeAnd  # noqa: PLC0415
        from ..models.filter_type_box import FilterTypeBox  # noqa: PLC0415
        from ..models.filter_type_date_range import FilterTypeDateRange  # noqa: PLC0415
        from ..models.filter_type_or import FilterTypeOr  # noqa: PLC0415
        from ..models.filter_type_polygon import FilterTypePolygon  # noqa: PLC0415
        from ..models.filter_type_query import FilterTypeQuery  # noqa: PLC0415
        from ..models.filter_type_radius import FilterTypeRadius  # noqa: PLC0415
        from ..models.filter_type_range import FilterTypeRange  # noqa: PLC0415
        from ..models.filter_type_shape import FilterTypeShape  # noqa: PLC0415
        from ..models.filter_type_terms import FilterTypeTerms  # noqa: PLC0415
        from ..models.filter_type_type import FilterTypeType  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_filter_(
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
            | Unset
        ):
            if isinstance(data, Unset):
                return data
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

        filter_ = _parse_filter_(d.pop("filter", UNSET))

        filter_type_not = cls(
            filter_=filter_,
        )

        filter_type_not.additional_properties = d
        return filter_type_not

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

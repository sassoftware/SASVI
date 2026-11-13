# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.filter_type_and import FilterTypeAnd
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
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="RelatedObjectsRequest")


@_attrs_define
class RelatedObjectsRequest:
    """The request to /relatedObjects when searching for paths between start and end objects.

    Attributes:
        version (int | Unset): The representation version (1).
        start_types (list[str] | Unset): The optional list of type names for the start objects. If missing, all types
            are searched.
        start_query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The
            different query types that can be used to search for objects. See specific query definitions for more details.
        start_filter (FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr |
            FilterTypePolygon | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms |
            FilterTypeType | Unset): The different filter types that can be applied to narrow or drill down into the search
            results. See specific filter definitions for more details.
        end_types (list[str] | Unset): The optional list of type names for the end objects. If missing, all types are
            searched.
        end_query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The
            different query types that can be used to search for objects. See specific query definitions for more details.
        end_filter (FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr |
            FilterTypePolygon | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms |
            FilterTypeType | Unset): The different filter types that can be applied to narrow or drill down into the search
            results. See specific filter definitions for more details.
        hops (int | Unset): The maximum number of hops, that is, relationships to be included in each path. The minimum
            and default value is 1. The maximum value is 4.
    """

    version: int | Unset = UNSET
    start_types: list[str] | Unset = UNSET
    start_query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    start_filter: (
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
    end_types: list[str] | Unset = UNSET
    end_query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    end_filter: (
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
    hops: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.filter_type_and import FilterTypeAnd  # noqa: PLC0415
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
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415

        version = self.version

        start_types: list[str] | Unset = UNSET
        if not isinstance(self.start_types, Unset):
            start_types = self.start_types

        start_query: dict[str, Any] | Unset
        if isinstance(self.start_query, Unset):
            start_query = UNSET
        elif isinstance(self.start_query, QueryTypeAnd):
            start_query = self.start_query.to_dict()
        elif isinstance(self.start_query, QueryTypeCompound):
            start_query = self.start_query.to_dict()
        elif isinstance(self.start_query, QueryTypeObject):
            start_query = self.start_query.to_dict()
        elif isinstance(self.start_query, QueryTypeOr):
            start_query = self.start_query.to_dict()
        else:
            start_query = self.start_query.to_dict()

        start_filter: dict[str, Any] | Unset
        if isinstance(self.start_filter, Unset):
            start_filter = UNSET
        elif isinstance(self.start_filter, FilterTypeAnd):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeBox):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeDateRange):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeNot):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeOr):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypePolygon):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeQuery):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeRadius):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeRange):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeTerms):
            start_filter = self.start_filter.to_dict()
        elif isinstance(self.start_filter, FilterTypeType):
            start_filter = self.start_filter.to_dict()
        else:
            start_filter = self.start_filter.to_dict()

        end_types: list[str] | Unset = UNSET
        if not isinstance(self.end_types, Unset):
            end_types = self.end_types

        end_query: dict[str, Any] | Unset
        if isinstance(self.end_query, Unset):
            end_query = UNSET
        elif isinstance(self.end_query, QueryTypeAnd):
            end_query = self.end_query.to_dict()
        elif isinstance(self.end_query, QueryTypeCompound):
            end_query = self.end_query.to_dict()
        elif isinstance(self.end_query, QueryTypeObject):
            end_query = self.end_query.to_dict()
        elif isinstance(self.end_query, QueryTypeOr):
            end_query = self.end_query.to_dict()
        else:
            end_query = self.end_query.to_dict()

        end_filter: dict[str, Any] | Unset
        if isinstance(self.end_filter, Unset):
            end_filter = UNSET
        elif isinstance(self.end_filter, FilterTypeAnd):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeBox):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeDateRange):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeNot):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeOr):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypePolygon):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeQuery):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeRadius):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeRange):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeTerms):
            end_filter = self.end_filter.to_dict()
        elif isinstance(self.end_filter, FilterTypeType):
            end_filter = self.end_filter.to_dict()
        else:
            end_filter = self.end_filter.to_dict()

        hops = self.hops

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if start_types is not UNSET:
            field_dict["startTypes"] = start_types
        if start_query is not UNSET:
            field_dict["startQuery"] = start_query
        if start_filter is not UNSET:
            field_dict["startFilter"] = start_filter
        if end_types is not UNSET:
            field_dict["endTypes"] = end_types
        if end_query is not UNSET:
            field_dict["endQuery"] = end_query
        if end_filter is not UNSET:
            field_dict["endFilter"] = end_filter
        if hops is not UNSET:
            field_dict["hops"] = hops

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.filter_type_and import FilterTypeAnd  # noqa: PLC0415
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
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        start_types = cast(list[str], d.pop("startTypes", UNSET))

        def _parse_start_query(
            data: object,
        ) -> (
            QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_0 = QueryTypeAnd.from_dict(data)

                return componentsschemasquery_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_1 = QueryTypeCompound.from_dict(data)

                return componentsschemasquery_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_2 = QueryTypeObject.from_dict(data)

                return componentsschemasquery_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_3 = QueryTypeOr.from_dict(data)

                return componentsschemasquery_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemasquery_type_4 = QueryTypeText.from_dict(data)

            return componentsschemasquery_type_4

        start_query = _parse_start_query(d.pop("startQuery", UNSET))

        def _parse_start_filter(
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

        start_filter = _parse_start_filter(d.pop("startFilter", UNSET))

        end_types = cast(list[str], d.pop("endTypes", UNSET))

        def _parse_end_query(
            data: object,
        ) -> (
            QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_0 = QueryTypeAnd.from_dict(data)

                return componentsschemasquery_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_1 = QueryTypeCompound.from_dict(data)

                return componentsschemasquery_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_2 = QueryTypeObject.from_dict(data)

                return componentsschemasquery_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_3 = QueryTypeOr.from_dict(data)

                return componentsschemasquery_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemasquery_type_4 = QueryTypeText.from_dict(data)

            return componentsschemasquery_type_4

        end_query = _parse_end_query(d.pop("endQuery", UNSET))

        def _parse_end_filter(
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

        end_filter = _parse_end_filter(d.pop("endFilter", UNSET))

        hops = d.pop("hops", UNSET)

        related_objects_request = cls(
            version=version,
            start_types=start_types,
            start_query=start_query,
            start_filter=start_filter,
            end_types=end_types,
            end_query=end_query,
            end_filter=end_filter,
            hops=hops,
        )

        related_objects_request.additional_properties = d
        return related_objects_request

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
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


T = TypeVar("T", bound="PathsRequestNextLevel")


@_attrs_define
class PathsRequestNextLevel:
    """The criteria for the next level of the path search.

    Attributes:
        vertex_types (list[str] | Unset): The optional list of object type names for restricting the search to
            particular types. If missing, all types are included in the search.
        vertex_filter (FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr |
            FilterTypePolygon | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms |
            FilterTypeType | Unset): The different filter types that can be applied to narrow or drill down into the search
            results. See specific filter definitions for more details.
        edge_types (list[str] | Unset): The optional list of relationship type names for restricting the search to
            particular types. If missing, all types are included in the search.
        edge_filter (FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr |
            FilterTypePolygon | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms |
            FilterTypeType | Unset): The different filter types that can be applied to narrow or drill down into the search
            results. See specific filter definitions for more details.
        next_level (PathsRequestNextLevel | Unset): The criteria for the next level of the path search.
        next_levels (list[PathsRequestNextLevel] | Unset): The criteria for each branch at the next level of the path
            search.
    """

    vertex_types: list[str] | Unset = UNSET
    vertex_filter: (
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
    edge_types: list[str] | Unset = UNSET
    edge_filter: (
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
    next_level: PathsRequestNextLevel | Unset = UNSET
    next_levels: list[PathsRequestNextLevel] | Unset = UNSET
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

        vertex_types: list[str] | Unset = UNSET
        if not isinstance(self.vertex_types, Unset):
            vertex_types = self.vertex_types

        vertex_filter: dict[str, Any] | Unset
        if isinstance(self.vertex_filter, Unset):
            vertex_filter = UNSET
        elif isinstance(self.vertex_filter, FilterTypeAnd):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeBox):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeDateRange):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeNot):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeOr):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypePolygon):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeQuery):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeRadius):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeRange):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeTerms):
            vertex_filter = self.vertex_filter.to_dict()
        elif isinstance(self.vertex_filter, FilterTypeType):
            vertex_filter = self.vertex_filter.to_dict()
        else:
            vertex_filter = self.vertex_filter.to_dict()

        edge_types: list[str] | Unset = UNSET
        if not isinstance(self.edge_types, Unset):
            edge_types = self.edge_types

        edge_filter: dict[str, Any] | Unset
        if isinstance(self.edge_filter, Unset):
            edge_filter = UNSET
        elif isinstance(self.edge_filter, FilterTypeAnd):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeBox):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeDateRange):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeNot):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeOr):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypePolygon):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeQuery):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeRadius):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeRange):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeTerms):
            edge_filter = self.edge_filter.to_dict()
        elif isinstance(self.edge_filter, FilterTypeType):
            edge_filter = self.edge_filter.to_dict()
        else:
            edge_filter = self.edge_filter.to_dict()

        next_level: dict[str, Any] | Unset = UNSET
        if not isinstance(self.next_level, Unset):
            next_level = self.next_level.to_dict()

        next_levels: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.next_levels, Unset):
            next_levels = []
            for next_levels_item_data in self.next_levels:
                next_levels_item = next_levels_item_data.to_dict()
                next_levels.append(next_levels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if vertex_types is not UNSET:
            field_dict["vertexTypes"] = vertex_types
        if vertex_filter is not UNSET:
            field_dict["vertexFilter"] = vertex_filter
        if edge_types is not UNSET:
            field_dict["edgeTypes"] = edge_types
        if edge_filter is not UNSET:
            field_dict["edgeFilter"] = edge_filter
        if next_level is not UNSET:
            field_dict["nextLevel"] = next_level
        if next_levels is not UNSET:
            field_dict["nextLevels"] = next_levels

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

        d = dict(src_dict)
        vertex_types = cast(list[str], d.pop("vertexTypes", UNSET))

        def _parse_vertex_filter(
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

        vertex_filter = _parse_vertex_filter(d.pop("vertexFilter", UNSET))

        edge_types = cast(list[str], d.pop("edgeTypes", UNSET))

        def _parse_edge_filter(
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

        edge_filter = _parse_edge_filter(d.pop("edgeFilter", UNSET))

        _next_level = d.pop("nextLevel", UNSET)
        if _next_level is None:
            _next_level = null_as_unset(cls.__name__, "nextLevel")
        next_level: PathsRequestNextLevel | Unset
        if isinstance(_next_level, Unset):
            next_level = UNSET
        else:
            next_level = PathsRequestNextLevel.from_dict(_next_level)

        _next_levels = d.pop("nextLevels", UNSET)
        if _next_levels is None:
            _next_levels = null_as_unset(cls.__name__, "nextLevels")
        next_levels: list[PathsRequestNextLevel] | Unset = UNSET
        if _next_levels is not UNSET:
            next_levels = []
            for next_levels_item_data in _next_levels:
                next_levels_item = PathsRequestNextLevel.from_dict(next_levels_item_data)

                next_levels.append(next_levels_item)

        paths_request_next_level = cls(
            vertex_types=vertex_types,
            vertex_filter=vertex_filter,
            edge_types=edge_types,
            edge_filter=edge_filter,
            next_level=next_level,
            next_levels=next_levels,
        )

        paths_request_next_level.additional_properties = d
        return paths_request_next_level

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

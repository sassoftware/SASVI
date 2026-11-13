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
    from ..models.object_identifier import ObjectIdentifier
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="TraversalRequest")


@_attrs_define
class TraversalRequest:
    """The request to /traversals for performing a breadth first graph search in the Network visualization

    Attributes:
        version (int | Unset): The representation version (3).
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
        query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The different
            query types that can be used to search for objects. See specific query definitions for more details.
        depth (int | Unset): The number of levels the traversal should explore. The minimum (and default) value is 1;
            the maximum value is 3.
        extended_format (bool | Unset): Defaults to false but if set to true, edges will be returned as well as vertex
            degree and adjacent counts.
        graph_object_ids (list[ObjectIdentifier] | Unset): The identifiers for additional vertices that should be
            included in the graph but are not already included in the search criteria.
        graph_compound_values (list[str] | Unset): The compound values for additional resolved vertices that should be
            included in the graph but are not already included in the search criteria.
    """

    version: int | Unset = UNSET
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
    query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    depth: int | Unset = UNSET
    extended_format: bool | Unset = UNSET
    graph_object_ids: list[ObjectIdentifier] | Unset = UNSET
    graph_compound_values: list[str] | Unset = UNSET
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

        query: dict[str, Any] | Unset
        if isinstance(self.query, Unset):
            query = UNSET
        elif isinstance(self.query, QueryTypeAnd):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeCompound):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeObject):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeOr):
            query = self.query.to_dict()
        else:
            query = self.query.to_dict()

        depth = self.depth

        extended_format = self.extended_format

        graph_object_ids: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.graph_object_ids, Unset):
            graph_object_ids = []
            for graph_object_ids_item_data in self.graph_object_ids:
                graph_object_ids_item = graph_object_ids_item_data.to_dict()
                graph_object_ids.append(graph_object_ids_item)

        graph_compound_values: list[str] | Unset = UNSET
        if not isinstance(self.graph_compound_values, Unset):
            graph_compound_values = self.graph_compound_values

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if vertex_types is not UNSET:
            field_dict["vertexTypes"] = vertex_types
        if vertex_filter is not UNSET:
            field_dict["vertexFilter"] = vertex_filter
        if edge_types is not UNSET:
            field_dict["edgeTypes"] = edge_types
        if edge_filter is not UNSET:
            field_dict["edgeFilter"] = edge_filter
        if query is not UNSET:
            field_dict["query"] = query
        if depth is not UNSET:
            field_dict["depth"] = depth
        if extended_format is not UNSET:
            field_dict["extendedFormat"] = extended_format
        if graph_object_ids is not UNSET:
            field_dict["graphObjectIds"] = graph_object_ids
        if graph_compound_values is not UNSET:
            field_dict["graphCompoundValues"] = graph_compound_values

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
        from ..models.object_identifier import ObjectIdentifier  # noqa: PLC0415
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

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

        def _parse_query(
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

        query = _parse_query(d.pop("query", UNSET))

        depth = d.pop("depth", UNSET)

        extended_format = d.pop("extendedFormat", UNSET)

        _graph_object_ids = d.pop("graphObjectIds", UNSET)
        if _graph_object_ids is None:
            _graph_object_ids = null_as_unset(cls.__name__, "graphObjectIds")
        graph_object_ids: list[ObjectIdentifier] | Unset = UNSET
        if _graph_object_ids is not UNSET:
            graph_object_ids = []
            for graph_object_ids_item_data in _graph_object_ids:
                graph_object_ids_item = ObjectIdentifier.from_dict(graph_object_ids_item_data)

                graph_object_ids.append(graph_object_ids_item)

        graph_compound_values = cast(list[str], d.pop("graphCompoundValues", UNSET))

        traversal_request = cls(
            version=version,
            vertex_types=vertex_types,
            vertex_filter=vertex_filter,
            edge_types=edge_types,
            edge_filter=edge_filter,
            query=query,
            depth=depth,
            extended_format=extended_format,
            graph_object_ids=graph_object_ids,
            graph_compound_values=graph_compound_values,
        )

        traversal_request.additional_properties = d
        return traversal_request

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

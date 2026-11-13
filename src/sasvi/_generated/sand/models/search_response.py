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
    from ..models.error_2 import Error2
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText
    from ..models.visualization_response_type_facets import VisualizationResponseTypeFacets
    from ..models.visualization_response_type_facets_group_facet_date import (
        VisualizationResponseTypeFacetsGroupFacetDate,
    )
    from ..models.visualization_response_type_facets_group_facet_numerical import (
        VisualizationResponseTypeFacetsGroupFacetNumerical,
    )
    from ..models.visualization_response_type_facets_group_facet_terms import (
        VisualizationResponseTypeFacetsGroupFacetTerms,
    )
    from ..models.visualization_response_type_facets_group_facet_type_results import (
        VisualizationResponseTypeFacetsGroupFacetTypeResults,
    )
    from ..models.visualization_response_type_hits import VisualizationResponseTypeHits
    from ..models.visualization_response_type_map import VisualizationResponseTypeMap
    from ..models.visualization_response_type_map_feature import VisualizationResponseTypeMapFeature
    from ..models.visualization_response_type_summary import VisualizationResponseTypeSummary
    from ..models.visualization_response_type_table import VisualizationResponseTypeTable
    from ..models.visualization_response_type_timebar import VisualizationResponseTypeTimebar
    from ..models.visualization_response_type_timeline import VisualizationResponseTypeTimeline


T = TypeVar("T", bound="SearchResponse")


@_attrs_define
class SearchResponse:
    """The response from /searches when performing a search including the various visualizations that can be returned.

    Attributes:
        version (int | Unset): The representation version (3).
        types (list[str] | Unset): The list of object type names from the search request.
        query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The different
            query types that can be used to search for objects. See specific query definitions for more details.
        visualizations (list[VisualizationResponseTypeFacets | VisualizationResponseTypeFacetsGroupFacetDate |
            VisualizationResponseTypeFacetsGroupFacetNumerical | VisualizationResponseTypeFacetsGroupFacetTerms |
            VisualizationResponseTypeFacetsGroupFacetTypeResults | VisualizationResponseTypeHits |
            VisualizationResponseTypeMap | VisualizationResponseTypeMapFeature | VisualizationResponseTypeSummary |
            VisualizationResponseTypeTable | VisualizationResponseTypeTimebar | VisualizationResponseTypeTimeline] | Unset):
            The requested search visualizations keyed by the identifiers specified in the search request. See the
            visualization response definitions for details.
        errors (list[Error2] | Unset): Any errors relating to the search.
    """

    version: int | Unset = UNSET
    types: list[str] | Unset = UNSET
    query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    visualizations: (
        list[
            VisualizationResponseTypeFacets
            | VisualizationResponseTypeFacetsGroupFacetDate
            | VisualizationResponseTypeFacetsGroupFacetNumerical
            | VisualizationResponseTypeFacetsGroupFacetTerms
            | VisualizationResponseTypeFacetsGroupFacetTypeResults
            | VisualizationResponseTypeHits
            | VisualizationResponseTypeMap
            | VisualizationResponseTypeMapFeature
            | VisualizationResponseTypeSummary
            | VisualizationResponseTypeTable
            | VisualizationResponseTypeTimebar
            | VisualizationResponseTypeTimeline
        ]
        | Unset
    ) = UNSET
    errors: list[Error2] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.visualization_response_type_facets import (
            VisualizationResponseTypeFacets,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_date import (
            VisualizationResponseTypeFacetsGroupFacetDate,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_numerical import (
            VisualizationResponseTypeFacetsGroupFacetNumerical,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_terms import (
            VisualizationResponseTypeFacetsGroupFacetTerms,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_type_results import (
            VisualizationResponseTypeFacetsGroupFacetTypeResults,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_hits import (
            VisualizationResponseTypeHits,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_map import (
            VisualizationResponseTypeMap,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_map_feature import (
            VisualizationResponseTypeMapFeature,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_summary import (
            VisualizationResponseTypeSummary,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_table import (
            VisualizationResponseTypeTable,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_timebar import (
            VisualizationResponseTypeTimebar,  # noqa: PLC0415
        )

        version = self.version

        types: list[str] | Unset = UNSET
        if not isinstance(self.types, Unset):
            types = self.types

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

        visualizations: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.visualizations, Unset):
            visualizations = []
            for visualizations_item_data in self.visualizations:
                visualizations_item: dict[str, Any]
                if isinstance(visualizations_item_data, VisualizationResponseTypeFacets):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(
                    visualizations_item_data, VisualizationResponseTypeFacetsGroupFacetDate
                ):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(
                    visualizations_item_data, VisualizationResponseTypeFacetsGroupFacetNumerical
                ):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(
                    visualizations_item_data, VisualizationResponseTypeFacetsGroupFacetTerms
                ):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(
                    visualizations_item_data, VisualizationResponseTypeFacetsGroupFacetTypeResults
                ):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(visualizations_item_data, VisualizationResponseTypeHits):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(visualizations_item_data, VisualizationResponseTypeMap):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(visualizations_item_data, VisualizationResponseTypeMapFeature):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(visualizations_item_data, VisualizationResponseTypeSummary):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(visualizations_item_data, VisualizationResponseTypeTable):
                    visualizations_item = visualizations_item_data.to_dict()
                elif isinstance(visualizations_item_data, VisualizationResponseTypeTimebar):
                    visualizations_item = visualizations_item_data.to_dict()
                else:
                    visualizations_item = visualizations_item_data.to_dict()

                visualizations.append(visualizations_item)

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if types is not UNSET:
            field_dict["types"] = types
        if query is not UNSET:
            field_dict["query"] = query
        if visualizations is not UNSET:
            field_dict["visualizations"] = visualizations
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.error_2 import Error2  # noqa: PLC0415
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415
        from ..models.visualization_response_type_facets import (
            VisualizationResponseTypeFacets,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_date import (
            VisualizationResponseTypeFacetsGroupFacetDate,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_numerical import (
            VisualizationResponseTypeFacetsGroupFacetNumerical,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_terms import (
            VisualizationResponseTypeFacetsGroupFacetTerms,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_facets_group_facet_type_results import (
            VisualizationResponseTypeFacetsGroupFacetTypeResults,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_hits import (
            VisualizationResponseTypeHits,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_map import (
            VisualizationResponseTypeMap,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_map_feature import (
            VisualizationResponseTypeMapFeature,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_summary import (
            VisualizationResponseTypeSummary,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_table import (
            VisualizationResponseTypeTable,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_timebar import (
            VisualizationResponseTypeTimebar,  # noqa: PLC0415
        )
        from ..models.visualization_response_type_timeline import (
            VisualizationResponseTypeTimeline,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        types = cast(list[str], d.pop("types", UNSET))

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

        _visualizations = d.pop("visualizations", UNSET)
        if _visualizations is None:
            _visualizations = null_as_unset(cls.__name__, "visualizations")
        visualizations: (
            list[
                VisualizationResponseTypeFacets
                | VisualizationResponseTypeFacetsGroupFacetDate
                | VisualizationResponseTypeFacetsGroupFacetNumerical
                | VisualizationResponseTypeFacetsGroupFacetTerms
                | VisualizationResponseTypeFacetsGroupFacetTypeResults
                | VisualizationResponseTypeHits
                | VisualizationResponseTypeMap
                | VisualizationResponseTypeMapFeature
                | VisualizationResponseTypeSummary
                | VisualizationResponseTypeTable
                | VisualizationResponseTypeTimebar
                | VisualizationResponseTypeTimeline
            ]
            | Unset
        ) = UNSET
        if _visualizations is not UNSET:
            visualizations = []
            visualizations_iterable = (
                _visualizations.values()
                if isinstance(_visualizations, Mapping)
                else _visualizations
            )
            for visualizations_item_data in visualizations_iterable:

                def _parse_visualizations_item(
                    data: object,
                ) -> (
                    VisualizationResponseTypeFacets
                    | VisualizationResponseTypeFacetsGroupFacetDate
                    | VisualizationResponseTypeFacetsGroupFacetNumerical
                    | VisualizationResponseTypeFacetsGroupFacetTerms
                    | VisualizationResponseTypeFacetsGroupFacetTypeResults
                    | VisualizationResponseTypeHits
                    | VisualizationResponseTypeMap
                    | VisualizationResponseTypeMapFeature
                    | VisualizationResponseTypeSummary
                    | VisualizationResponseTypeTable
                    | VisualizationResponseTypeTimebar
                    | VisualizationResponseTypeTimeline
                ):
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_0 = VisualizationResponseTypeFacets.from_dict(data)

                        return visualizations_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_1 = (
                            VisualizationResponseTypeFacetsGroupFacetDate.from_dict(data)
                        )

                        return visualizations_item_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_2 = (
                            VisualizationResponseTypeFacetsGroupFacetNumerical.from_dict(data)
                        )

                        return visualizations_item_type_2
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_4 = (
                            VisualizationResponseTypeFacetsGroupFacetTerms.from_dict(data)
                        )

                        return visualizations_item_type_4
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_5 = (
                            VisualizationResponseTypeFacetsGroupFacetTypeResults.from_dict(data)
                        )

                        return visualizations_item_type_5
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_6 = VisualizationResponseTypeHits.from_dict(data)

                        return visualizations_item_type_6
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_7 = VisualizationResponseTypeMap.from_dict(data)

                        return visualizations_item_type_7
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_8 = VisualizationResponseTypeMapFeature.from_dict(
                            data
                        )

                        return visualizations_item_type_8
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_9 = VisualizationResponseTypeSummary.from_dict(
                            data
                        )

                        return visualizations_item_type_9
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_10 = VisualizationResponseTypeTable.from_dict(data)

                        return visualizations_item_type_10
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        visualizations_item_type_11 = VisualizationResponseTypeTimebar.from_dict(
                            data
                        )

                        return visualizations_item_type_11
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    visualizations_item_type_12 = VisualizationResponseTypeTimeline.from_dict(data)

                    return visualizations_item_type_12

                visualizations_item = _parse_visualizations_item(visualizations_item_data)

                visualizations.append(visualizations_item)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        search_response = cls(
            version=version,
            types=types,
            query=query,
            visualizations=visualizations,
            errors=errors,
        )

        search_response.additional_properties = d
        return search_response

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .analytics_categories import AnalyticsCategories
    from .analytics_categories_categories_item import AnalyticsCategoriesCategoriesItem
    from .analytics_excludes_map import AnalyticsExcludesMap
    from .analytics_exploration_level import AnalyticsExplorationLevel
    from .analytics_exploration_level_category import AnalyticsExplorationLevelCategory
    from .analytics_explore import AnalyticsExplore
    from .analytics_identities import AnalyticsIdentities
    from .analytics_identities_map import AnalyticsIdentitiesMap
    from .analytics_identity import AnalyticsIdentity
    from .analytics_identity_alias import AnalyticsIdentityAlias
    from .analytics_job import AnalyticsJob
    from .analytics_job_categories_item import AnalyticsJobCategoriesItem
    from .analytics_job_state import AnalyticsJobState
    from .analytics_locale import AnalyticsLocale
    from .analytics_locale_collection import AnalyticsLocaleCollection
    from .analytics_request import AnalyticsRequest
    from .analytics_request_categories_item import AnalyticsRequestCategoriesItem
    from .analytics_result import AnalyticsResult
    from .analytics_results import AnalyticsResults
    from .analytics_sankey_diagram import AnalyticsSankeyDiagram
    from .analytics_sankey_diagram_from_category import AnalyticsSankeyDiagramFromCategory
    from .analytics_sankey_diagram_request import AnalyticsSankeyDiagramRequest
    from .analytics_sankey_diagram_request_from_category import AnalyticsSankeyDiagramRequestFromCategory
    from .analytics_sankey_diagram_request_to_category import AnalyticsSankeyDiagramRequestToCategory
    from .analytics_sankey_diagram_to_category import AnalyticsSankeyDiagramToCategory
    from .analytics_sankey_link import AnalyticsSankeyLink
    from .analytics_sankey_node import AnalyticsSankeyNode
    from .analytics_sankey_node_category import AnalyticsSankeyNodeCategory
    from .analyzer import Analyzer
    from .analyzer_collection import AnalyzerCollection
    from .api import Api
    from .assisted_search_request import AssistedSearchRequest
    from .assisted_search_request_visualization_type import AssistedSearchRequestVisualizationType
    from .assisted_search_response import AssistedSearchResponse
    from .assisted_search_response_visualization_type import AssistedSearchResponseVisualizationType
    from .assisted_search_visualization_type_request import AssistedSearchVisualizationTypeRequest
    from .assisted_search_visualization_type_response import AssistedSearchVisualizationTypeResponse
    from .assisted_search_visualization_type_response_visualization_type import AssistedSearchVisualizationTypeResponseVisualizationType
    from .base_collection_2 import BaseCollection2
    from .centrality_edge import CentralityEdge
    from .centrality_metrics import CentralityMetrics
    from .centrality_metrics_collection import CentralityMetricsCollection
    from .centrality_network import CentralityNetwork
    from .child_object_highlighting import ChildObjectHighlighting
    from .child_object_highlighting_highlighting import ChildObjectHighlightingHighlighting
    from .child_object_highlighting_masked_fields import ChildObjectHighlightingMaskedFields
    from .child_object_type_highlighting import ChildObjectTypeHighlighting
    from .child_object_type_highlighting_parameters import ChildObjectTypeHighlightingParameters
    from .configuration import Configuration
    from .configuration_types import ConfigurationTypes
    from .edge import Edge
    from .edge_collection import EdgeCollection
    from .endpoint import Endpoint
    from .error_2 import Error2
    from .event import Event
    from .filter_type_and import FilterTypeAnd
    from .filter_type_box import FilterTypeBox
    from .filter_type_date_range import FilterTypeDateRange
    from .filter_type_date_range_accuracy import FilterTypeDateRangeAccuracy
    from .filter_type_not import FilterTypeNot
    from .filter_type_or import FilterTypeOr
    from .filter_type_polygon import FilterTypePolygon
    from .filter_type_query import FilterTypeQuery
    from .filter_type_radius import FilterTypeRadius
    from .filter_type_range import FilterTypeRange
    from .filter_type_shape import FilterTypeShape
    from .filter_type_shape_relation import FilterTypeShapeRelation
    from .filter_type_shape_shape import FilterTypeShapeShape
    from .filter_type_terms import FilterTypeTerms
    from .filter_type_type import FilterTypeType
    from .geo_json_feature import GeoJsonFeature
    from .geo_json_feature_collection import GeoJsonFeatureCollection
    from .geo_json_feature_geometry import GeoJsonFeatureGeometry
    from .geo_json_feature_properties import GeoJsonFeatureProperties
    from .geo_json_shape import GeoJsonShape
    from .geo_json_shape_collection import GeoJsonShapeCollection
    from .geo_json_shape_shape import GeoJsonShapeShape
    from .graph import Graph
    from .graph_counts import GraphCounts
    from .graph_request import GraphRequest
    from .highlighting import Highlighting
    from .highlighting_child_entity_highlighting import HighlightingChildEntityHighlighting
    from .highlighting_field_highlighting import HighlightingFieldHighlighting
    from .highlighting_masked_fields import HighlightingMaskedFields
    from .highlighting_request import HighlightingRequest
    from .highlighting_request_child_entity_highlighting_parameters import HighlightingRequestChildEntityHighlightingParameters
    from .index import Index
    from .index_collection import IndexCollection
    from .index_format_upgrade_response import IndexFormatUpgradeResponse
    from .indicator_icon import IndicatorIcon
    from .link import Link
    from .masked_field_configuration import MaskedFieldConfiguration
    from .masked_field_configuration_type import MaskedFieldConfigurationType
    from .object_identifier import ObjectIdentifier
    from .object_type_fields import ObjectTypeFields
    from .object_type_style import ObjectTypeStyle
    from .operation_request import OperationRequest
    from .operation_request_operation import OperationRequestOperation
    from .operation_request_parameters_for_make_index_searchable import OperationRequestParametersForMakeIndexSearchable
    from .operation_request_parameters_for_refresh_configuration import OperationRequestParametersForRefreshConfiguration
    from .operation_response import OperationResponse
    from .path import Path
    from .path_collection import PathCollection
    from .paths_request import PathsRequest
    from .paths_request_next_level import PathsRequestNextLevel
    from .query_request import QueryRequest
    from .query_type_and import QueryTypeAnd
    from .query_type_compound import QueryTypeCompound
    from .query_type_object import QueryTypeObject
    from .query_type_or import QueryTypeOr
    from .query_type_text import QueryTypeText
    from .related_objects_request import RelatedObjectsRequest
    from .relationship_style import RelationshipStyle
    from .search_request import SearchRequest
    from .search_request_visualizations import SearchRequestVisualizations
    from .search_response import SearchResponse
    from .selection import Selection
    from .selection_query_and_object_references import SelectionQueryAndObjectReferences
    from .setting import Setting
    from .setting_collection import SettingCollection
    from .setting_value import SettingValue
    from .summary_field import SummaryField
    from .summary_field_type import SummaryFieldType
    from .synonym import Synonym
    from .synonym_collection import SynonymCollection
    from .traversal_request import TraversalRequest
    from .type_ import Type
    from .type_category import TypeCategory
    from .type_collection import TypeCollection
    from .type_configuration import TypeConfiguration
    from .type_configuration_event import TypeConfigurationEvent
    from .type_configuration_event_fields import TypeConfigurationEventFields
    from .type_configuration_facet import TypeConfigurationFacet
    from .type_configuration_facet_date import TypeConfigurationFacetDate
    from .type_configuration_facet_date_accuracy import TypeConfigurationFacetDateAccuracy
    from .type_configuration_facet_date_range import TypeConfigurationFacetDateRange
    from .type_configuration_facet_numerical import TypeConfigurationFacetNumerical
    from .type_configuration_facet_numerical_range import TypeConfigurationFacetNumericalRange
    from .type_configuration_facet_range_filter import TypeConfigurationFacetRangeFilter
    from .type_configuration_facet_range_filter_from_type import TypeConfigurationFacetRangeFilterFromType
    from .type_configuration_facet_range_filter_to_type import TypeConfigurationFacetRangeFilterToType
    from .type_configuration_facet_terms import TypeConfigurationFacetTerms
    from .type_configuration_facet_terms_order_by import TypeConfigurationFacetTermsOrderBy
    from .type_configuration_facet_terms_order_direction import TypeConfigurationFacetTermsOrderDirection
    from .type_configuration_facet_type import TypeConfigurationFacetType
    from .type_configuration_facet_type_facet import TypeConfigurationFacetTypeFacet
    from .type_configuration_facet_type_facet_order_by import TypeConfigurationFacetTypeFacetOrderBy
    from .type_configuration_facet_type_facet_order_direction import TypeConfigurationFacetTypeFacetOrderDirection
    from .type_configuration_graph import TypeConfigurationGraph
    from .type_configuration_label import TypeConfigurationLabel
    from .type_configuration_summary import TypeConfigurationSummary
    from .type_configuration_summary_highlighting import TypeConfigurationSummaryHighlighting
    from .type_configuration_summary_highlighting_highlighter import TypeConfigurationSummaryHighlightingHighlighter
    from .type_configuration_table import TypeConfigurationTable
    from .type_configuration_text_analytics import TypeConfigurationTextAnalytics
    from .type_field import TypeField
    from .type_field_inner_fields import TypeFieldInnerFields
    from .type_field_options import TypeFieldOptions
    from .type_field_type import TypeFieldType
    from .type_fields import TypeFields
    from .type_options import TypeOptions
    from .type_status import TypeStatus
    from .vertex import Vertex
    from .vertex_adjacent_by_type import VertexAdjacentByType
    from .vertex_degree_by_type import VertexDegreeByType
    from .visualization_request import VisualizationRequest
    from .visualization_request_order import VisualizationRequestOrder
    from .visualization_request_order_direction import VisualizationRequestOrderDirection
    from .visualization_request_order_field import VisualizationRequestOrderField
    from .visualization_request_order_field_direction import VisualizationRequestOrderFieldDirection
    from .visualization_request_order_type import VisualizationRequestOrderType
    from .visualization_request_type import VisualizationRequestType
    from .visualization_request_type_facets import VisualizationRequestTypeFacets
    from .visualization_request_type_facets_mode import VisualizationRequestTypeFacetsMode
    from .visualization_request_type_map import VisualizationRequestTypeMap
    from .visualization_request_type_map_feature import VisualizationRequestTypeMapFeature
    from .visualization_request_type_summary import VisualizationRequestTypeSummary
    from .visualization_request_type_table import VisualizationRequestTypeTable
    from .visualization_request_type_timebar import VisualizationRequestTypeTimebar
    from .visualization_request_type_timeline import VisualizationRequestTypeTimeline
    from .visualization_response import VisualizationResponse
    from .visualization_response_type import VisualizationResponseType
    from .visualization_response_type_facets import VisualizationResponseTypeFacets
    from .visualization_response_type_facets_group import VisualizationResponseTypeFacetsGroup
    from .visualization_response_type_facets_group_facet import VisualizationResponseTypeFacetsGroupFacet
    from .visualization_response_type_facets_group_facet_date import VisualizationResponseTypeFacetsGroupFacetDate
    from .visualization_response_type_facets_group_facet_date_accuracy import VisualizationResponseTypeFacetsGroupFacetDateAccuracy
    from .visualization_response_type_facets_group_facet_date_range import VisualizationResponseTypeFacetsGroupFacetDateRange
    from .visualization_response_type_facets_group_facet_numerical import VisualizationResponseTypeFacetsGroupFacetNumerical
    from .visualization_response_type_facets_group_facet_numerical_range import VisualizationResponseTypeFacetsGroupFacetNumericalRange
    from .visualization_response_type_facets_group_facet_terms import VisualizationResponseTypeFacetsGroupFacetTerms
    from .visualization_response_type_facets_group_facet_terms_bucket import VisualizationResponseTypeFacetsGroupFacetTermsBucket
    from .visualization_response_type_facets_group_facet_terms_bucket_term import VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm
    from .visualization_response_type_facets_group_facet_type import VisualizationResponseTypeFacetsGroupFacetType
    from .visualization_response_type_facets_group_facet_type_bucket import VisualizationResponseTypeFacetsGroupFacetTypeBucket
    from .visualization_response_type_facets_group_facet_type_results import VisualizationResponseTypeFacetsGroupFacetTypeResults
    from .visualization_response_type_hits import VisualizationResponseTypeHits
    from .visualization_response_type_hits_count import VisualizationResponseTypeHitsCount
    from .visualization_response_type_map import VisualizationResponseTypeMap
    from .visualization_response_type_map_cluster import VisualizationResponseTypeMapCluster
    from .visualization_response_type_map_feature import VisualizationResponseTypeMapFeature
    from .visualization_response_type_summary import VisualizationResponseTypeSummary
    from .visualization_response_type_summary_result import VisualizationResponseTypeSummaryResult
    from .visualization_response_type_summary_result_highlighting import VisualizationResponseTypeSummaryResultHighlighting
    from .visualization_response_type_table import VisualizationResponseTypeTable
    from .visualization_response_type_table_column import VisualizationResponseTypeTableColumn
    from .visualization_response_type_table_column_type import VisualizationResponseTypeTableColumnType
    from .visualization_response_type_timebar import VisualizationResponseTypeTimebar
    from .visualization_response_type_timebar_bucket import VisualizationResponseTypeTimebarBucket
    from .visualization_response_type_timebar_interval import VisualizationResponseTypeTimebarInterval
    from .visualization_response_type_timeline import VisualizationResponseTypeTimeline
    from .visualization_response_type_timeline_interval import VisualizationResponseTypeTimelineInterval
    from .visualization_response_type_timeline_swim_lane import VisualizationResponseTypeTimelineSwimLane

_LAZY: dict[str, str] = {
    "AnalyticsCategories": "analytics_categories",
    "AnalyticsCategoriesCategoriesItem": "analytics_categories_categories_item",
    "AnalyticsExcludesMap": "analytics_excludes_map",
    "AnalyticsExplorationLevel": "analytics_exploration_level",
    "AnalyticsExplorationLevelCategory": "analytics_exploration_level_category",
    "AnalyticsExplore": "analytics_explore",
    "AnalyticsIdentities": "analytics_identities",
    "AnalyticsIdentitiesMap": "analytics_identities_map",
    "AnalyticsIdentity": "analytics_identity",
    "AnalyticsIdentityAlias": "analytics_identity_alias",
    "AnalyticsJob": "analytics_job",
    "AnalyticsJobCategoriesItem": "analytics_job_categories_item",
    "AnalyticsJobState": "analytics_job_state",
    "AnalyticsLocale": "analytics_locale",
    "AnalyticsLocaleCollection": "analytics_locale_collection",
    "AnalyticsRequest": "analytics_request",
    "AnalyticsRequestCategoriesItem": "analytics_request_categories_item",
    "AnalyticsResult": "analytics_result",
    "AnalyticsResults": "analytics_results",
    "AnalyticsSankeyDiagram": "analytics_sankey_diagram",
    "AnalyticsSankeyDiagramFromCategory": "analytics_sankey_diagram_from_category",
    "AnalyticsSankeyDiagramRequest": "analytics_sankey_diagram_request",
    "AnalyticsSankeyDiagramRequestFromCategory": "analytics_sankey_diagram_request_from_category",
    "AnalyticsSankeyDiagramRequestToCategory": "analytics_sankey_diagram_request_to_category",
    "AnalyticsSankeyDiagramToCategory": "analytics_sankey_diagram_to_category",
    "AnalyticsSankeyLink": "analytics_sankey_link",
    "AnalyticsSankeyNode": "analytics_sankey_node",
    "AnalyticsSankeyNodeCategory": "analytics_sankey_node_category",
    "Analyzer": "analyzer",
    "AnalyzerCollection": "analyzer_collection",
    "Api": "api",
    "AssistedSearchRequest": "assisted_search_request",
    "AssistedSearchRequestVisualizationType": "assisted_search_request_visualization_type",
    "AssistedSearchResponse": "assisted_search_response",
    "AssistedSearchResponseVisualizationType": "assisted_search_response_visualization_type",
    "AssistedSearchVisualizationTypeRequest": "assisted_search_visualization_type_request",
    "AssistedSearchVisualizationTypeResponse": "assisted_search_visualization_type_response",
    "AssistedSearchVisualizationTypeResponseVisualizationType": "assisted_search_visualization_type_response_visualization_type",
    "BaseCollection2": "base_collection_2",
    "CentralityEdge": "centrality_edge",
    "CentralityMetrics": "centrality_metrics",
    "CentralityMetricsCollection": "centrality_metrics_collection",
    "CentralityNetwork": "centrality_network",
    "ChildObjectHighlighting": "child_object_highlighting",
    "ChildObjectHighlightingHighlighting": "child_object_highlighting_highlighting",
    "ChildObjectHighlightingMaskedFields": "child_object_highlighting_masked_fields",
    "ChildObjectTypeHighlighting": "child_object_type_highlighting",
    "ChildObjectTypeHighlightingParameters": "child_object_type_highlighting_parameters",
    "Configuration": "configuration",
    "ConfigurationTypes": "configuration_types",
    "Edge": "edge",
    "EdgeCollection": "edge_collection",
    "Endpoint": "endpoint",
    "Error2": "error_2",
    "Event": "event",
    "FilterTypeAnd": "filter_type_and",
    "FilterTypeBox": "filter_type_box",
    "FilterTypeDateRange": "filter_type_date_range",
    "FilterTypeDateRangeAccuracy": "filter_type_date_range_accuracy",
    "FilterTypeNot": "filter_type_not",
    "FilterTypeOr": "filter_type_or",
    "FilterTypePolygon": "filter_type_polygon",
    "FilterTypeQuery": "filter_type_query",
    "FilterTypeRadius": "filter_type_radius",
    "FilterTypeRange": "filter_type_range",
    "FilterTypeShape": "filter_type_shape",
    "FilterTypeShapeRelation": "filter_type_shape_relation",
    "FilterTypeShapeShape": "filter_type_shape_shape",
    "FilterTypeTerms": "filter_type_terms",
    "FilterTypeType": "filter_type_type",
    "GeoJsonFeature": "geo_json_feature",
    "GeoJsonFeatureCollection": "geo_json_feature_collection",
    "GeoJsonFeatureGeometry": "geo_json_feature_geometry",
    "GeoJsonFeatureProperties": "geo_json_feature_properties",
    "GeoJsonShape": "geo_json_shape",
    "GeoJsonShapeCollection": "geo_json_shape_collection",
    "GeoJsonShapeShape": "geo_json_shape_shape",
    "Graph": "graph",
    "GraphCounts": "graph_counts",
    "GraphRequest": "graph_request",
    "Highlighting": "highlighting",
    "HighlightingChildEntityHighlighting": "highlighting_child_entity_highlighting",
    "HighlightingFieldHighlighting": "highlighting_field_highlighting",
    "HighlightingMaskedFields": "highlighting_masked_fields",
    "HighlightingRequest": "highlighting_request",
    "HighlightingRequestChildEntityHighlightingParameters": "highlighting_request_child_entity_highlighting_parameters",
    "Index": "index",
    "IndexCollection": "index_collection",
    "IndexFormatUpgradeResponse": "index_format_upgrade_response",
    "IndicatorIcon": "indicator_icon",
    "Link": "link",
    "MaskedFieldConfiguration": "masked_field_configuration",
    "MaskedFieldConfigurationType": "masked_field_configuration_type",
    "ObjectIdentifier": "object_identifier",
    "ObjectTypeFields": "object_type_fields",
    "ObjectTypeStyle": "object_type_style",
    "OperationRequest": "operation_request",
    "OperationRequestOperation": "operation_request_operation",
    "OperationRequestParametersForMakeIndexSearchable": "operation_request_parameters_for_make_index_searchable",
    "OperationRequestParametersForRefreshConfiguration": "operation_request_parameters_for_refresh_configuration",
    "OperationResponse": "operation_response",
    "Path": "path",
    "PathCollection": "path_collection",
    "PathsRequest": "paths_request",
    "PathsRequestNextLevel": "paths_request_next_level",
    "QueryRequest": "query_request",
    "QueryTypeAnd": "query_type_and",
    "QueryTypeCompound": "query_type_compound",
    "QueryTypeObject": "query_type_object",
    "QueryTypeOr": "query_type_or",
    "QueryTypeText": "query_type_text",
    "RelatedObjectsRequest": "related_objects_request",
    "RelationshipStyle": "relationship_style",
    "SearchRequest": "search_request",
    "SearchRequestVisualizations": "search_request_visualizations",
    "SearchResponse": "search_response",
    "Selection": "selection",
    "SelectionQueryAndObjectReferences": "selection_query_and_object_references",
    "Setting": "setting",
    "SettingCollection": "setting_collection",
    "SettingValue": "setting_value",
    "SummaryField": "summary_field",
    "SummaryFieldType": "summary_field_type",
    "Synonym": "synonym",
    "SynonymCollection": "synonym_collection",
    "TraversalRequest": "traversal_request",
    "Type": "type_",
    "TypeCategory": "type_category",
    "TypeCollection": "type_collection",
    "TypeConfiguration": "type_configuration",
    "TypeConfigurationEvent": "type_configuration_event",
    "TypeConfigurationEventFields": "type_configuration_event_fields",
    "TypeConfigurationFacet": "type_configuration_facet",
    "TypeConfigurationFacetDate": "type_configuration_facet_date",
    "TypeConfigurationFacetDateAccuracy": "type_configuration_facet_date_accuracy",
    "TypeConfigurationFacetDateRange": "type_configuration_facet_date_range",
    "TypeConfigurationFacetNumerical": "type_configuration_facet_numerical",
    "TypeConfigurationFacetNumericalRange": "type_configuration_facet_numerical_range",
    "TypeConfigurationFacetRangeFilter": "type_configuration_facet_range_filter",
    "TypeConfigurationFacetRangeFilterFromType": "type_configuration_facet_range_filter_from_type",
    "TypeConfigurationFacetRangeFilterToType": "type_configuration_facet_range_filter_to_type",
    "TypeConfigurationFacetTerms": "type_configuration_facet_terms",
    "TypeConfigurationFacetTermsOrderBy": "type_configuration_facet_terms_order_by",
    "TypeConfigurationFacetTermsOrderDirection": "type_configuration_facet_terms_order_direction",
    "TypeConfigurationFacetType": "type_configuration_facet_type",
    "TypeConfigurationFacetTypeFacet": "type_configuration_facet_type_facet",
    "TypeConfigurationFacetTypeFacetOrderBy": "type_configuration_facet_type_facet_order_by",
    "TypeConfigurationFacetTypeFacetOrderDirection": "type_configuration_facet_type_facet_order_direction",
    "TypeConfigurationGraph": "type_configuration_graph",
    "TypeConfigurationLabel": "type_configuration_label",
    "TypeConfigurationSummary": "type_configuration_summary",
    "TypeConfigurationSummaryHighlighting": "type_configuration_summary_highlighting",
    "TypeConfigurationSummaryHighlightingHighlighter": "type_configuration_summary_highlighting_highlighter",
    "TypeConfigurationTable": "type_configuration_table",
    "TypeConfigurationTextAnalytics": "type_configuration_text_analytics",
    "TypeField": "type_field",
    "TypeFieldInnerFields": "type_field_inner_fields",
    "TypeFieldOptions": "type_field_options",
    "TypeFieldType": "type_field_type",
    "TypeFields": "type_fields",
    "TypeOptions": "type_options",
    "TypeStatus": "type_status",
    "Vertex": "vertex",
    "VertexAdjacentByType": "vertex_adjacent_by_type",
    "VertexDegreeByType": "vertex_degree_by_type",
    "VisualizationRequest": "visualization_request",
    "VisualizationRequestOrder": "visualization_request_order",
    "VisualizationRequestOrderDirection": "visualization_request_order_direction",
    "VisualizationRequestOrderField": "visualization_request_order_field",
    "VisualizationRequestOrderFieldDirection": "visualization_request_order_field_direction",
    "VisualizationRequestOrderType": "visualization_request_order_type",
    "VisualizationRequestType": "visualization_request_type",
    "VisualizationRequestTypeFacets": "visualization_request_type_facets",
    "VisualizationRequestTypeFacetsMode": "visualization_request_type_facets_mode",
    "VisualizationRequestTypeMap": "visualization_request_type_map",
    "VisualizationRequestTypeMapFeature": "visualization_request_type_map_feature",
    "VisualizationRequestTypeSummary": "visualization_request_type_summary",
    "VisualizationRequestTypeTable": "visualization_request_type_table",
    "VisualizationRequestTypeTimebar": "visualization_request_type_timebar",
    "VisualizationRequestTypeTimeline": "visualization_request_type_timeline",
    "VisualizationResponse": "visualization_response",
    "VisualizationResponseType": "visualization_response_type",
    "VisualizationResponseTypeFacets": "visualization_response_type_facets",
    "VisualizationResponseTypeFacetsGroup": "visualization_response_type_facets_group",
    "VisualizationResponseTypeFacetsGroupFacet": "visualization_response_type_facets_group_facet",
    "VisualizationResponseTypeFacetsGroupFacetDate": "visualization_response_type_facets_group_facet_date",
    "VisualizationResponseTypeFacetsGroupFacetDateAccuracy": "visualization_response_type_facets_group_facet_date_accuracy",
    "VisualizationResponseTypeFacetsGroupFacetDateRange": "visualization_response_type_facets_group_facet_date_range",
    "VisualizationResponseTypeFacetsGroupFacetNumerical": "visualization_response_type_facets_group_facet_numerical",
    "VisualizationResponseTypeFacetsGroupFacetNumericalRange": "visualization_response_type_facets_group_facet_numerical_range",
    "VisualizationResponseTypeFacetsGroupFacetTerms": "visualization_response_type_facets_group_facet_terms",
    "VisualizationResponseTypeFacetsGroupFacetTermsBucket": "visualization_response_type_facets_group_facet_terms_bucket",
    "VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm": "visualization_response_type_facets_group_facet_terms_bucket_term",
    "VisualizationResponseTypeFacetsGroupFacetType": "visualization_response_type_facets_group_facet_type",
    "VisualizationResponseTypeFacetsGroupFacetTypeBucket": "visualization_response_type_facets_group_facet_type_bucket",
    "VisualizationResponseTypeFacetsGroupFacetTypeResults": "visualization_response_type_facets_group_facet_type_results",
    "VisualizationResponseTypeHits": "visualization_response_type_hits",
    "VisualizationResponseTypeHitsCount": "visualization_response_type_hits_count",
    "VisualizationResponseTypeMap": "visualization_response_type_map",
    "VisualizationResponseTypeMapCluster": "visualization_response_type_map_cluster",
    "VisualizationResponseTypeMapFeature": "visualization_response_type_map_feature",
    "VisualizationResponseTypeSummary": "visualization_response_type_summary",
    "VisualizationResponseTypeSummaryResult": "visualization_response_type_summary_result",
    "VisualizationResponseTypeSummaryResultHighlighting": "visualization_response_type_summary_result_highlighting",
    "VisualizationResponseTypeTable": "visualization_response_type_table",
    "VisualizationResponseTypeTableColumn": "visualization_response_type_table_column",
    "VisualizationResponseTypeTableColumnType": "visualization_response_type_table_column_type",
    "VisualizationResponseTypeTimebar": "visualization_response_type_timebar",
    "VisualizationResponseTypeTimebarBucket": "visualization_response_type_timebar_bucket",
    "VisualizationResponseTypeTimebarInterval": "visualization_response_type_timebar_interval",
    "VisualizationResponseTypeTimeline": "visualization_response_type_timeline",
    "VisualizationResponseTypeTimelineInterval": "visualization_response_type_timeline_interval",
    "VisualizationResponseTypeTimelineSwimLane": "visualization_response_type_timeline_swim_lane",
}

__all__ = (
    "AnalyticsCategories",
    "AnalyticsCategoriesCategoriesItem",
    "AnalyticsExcludesMap",
    "AnalyticsExplorationLevel",
    "AnalyticsExplorationLevelCategory",
    "AnalyticsExplore",
    "AnalyticsIdentities",
    "AnalyticsIdentitiesMap",
    "AnalyticsIdentity",
    "AnalyticsIdentityAlias",
    "AnalyticsJob",
    "AnalyticsJobCategoriesItem",
    "AnalyticsJobState",
    "AnalyticsLocale",
    "AnalyticsLocaleCollection",
    "AnalyticsRequest",
    "AnalyticsRequestCategoriesItem",
    "AnalyticsResult",
    "AnalyticsResults",
    "AnalyticsSankeyDiagram",
    "AnalyticsSankeyDiagramFromCategory",
    "AnalyticsSankeyDiagramRequest",
    "AnalyticsSankeyDiagramRequestFromCategory",
    "AnalyticsSankeyDiagramRequestToCategory",
    "AnalyticsSankeyDiagramToCategory",
    "AnalyticsSankeyLink",
    "AnalyticsSankeyNode",
    "AnalyticsSankeyNodeCategory",
    "Analyzer",
    "AnalyzerCollection",
    "Api",
    "AssistedSearchRequest",
    "AssistedSearchRequestVisualizationType",
    "AssistedSearchResponse",
    "AssistedSearchResponseVisualizationType",
    "AssistedSearchVisualizationTypeRequest",
    "AssistedSearchVisualizationTypeResponse",
    "AssistedSearchVisualizationTypeResponseVisualizationType",
    "BaseCollection2",
    "CentralityEdge",
    "CentralityMetrics",
    "CentralityMetricsCollection",
    "CentralityNetwork",
    "ChildObjectHighlighting",
    "ChildObjectHighlightingHighlighting",
    "ChildObjectHighlightingMaskedFields",
    "ChildObjectTypeHighlighting",
    "ChildObjectTypeHighlightingParameters",
    "Configuration",
    "ConfigurationTypes",
    "Edge",
    "EdgeCollection",
    "Endpoint",
    "Error2",
    "Event",
    "FilterTypeAnd",
    "FilterTypeBox",
    "FilterTypeDateRange",
    "FilterTypeDateRangeAccuracy",
    "FilterTypeNot",
    "FilterTypeOr",
    "FilterTypePolygon",
    "FilterTypeQuery",
    "FilterTypeRadius",
    "FilterTypeRange",
    "FilterTypeShape",
    "FilterTypeShapeRelation",
    "FilterTypeShapeShape",
    "FilterTypeTerms",
    "FilterTypeType",
    "GeoJsonFeature",
    "GeoJsonFeatureCollection",
    "GeoJsonFeatureGeometry",
    "GeoJsonFeatureProperties",
    "GeoJsonShape",
    "GeoJsonShapeCollection",
    "GeoJsonShapeShape",
    "Graph",
    "GraphCounts",
    "GraphRequest",
    "Highlighting",
    "HighlightingChildEntityHighlighting",
    "HighlightingFieldHighlighting",
    "HighlightingMaskedFields",
    "HighlightingRequest",
    "HighlightingRequestChildEntityHighlightingParameters",
    "Index",
    "IndexCollection",
    "IndexFormatUpgradeResponse",
    "IndicatorIcon",
    "Link",
    "MaskedFieldConfiguration",
    "MaskedFieldConfigurationType",
    "ObjectIdentifier",
    "ObjectTypeFields",
    "ObjectTypeStyle",
    "OperationRequest",
    "OperationRequestOperation",
    "OperationRequestParametersForMakeIndexSearchable",
    "OperationRequestParametersForRefreshConfiguration",
    "OperationResponse",
    "Path",
    "PathCollection",
    "PathsRequest",
    "PathsRequestNextLevel",
    "QueryRequest",
    "QueryTypeAnd",
    "QueryTypeCompound",
    "QueryTypeObject",
    "QueryTypeOr",
    "QueryTypeText",
    "RelatedObjectsRequest",
    "RelationshipStyle",
    "SearchRequest",
    "SearchRequestVisualizations",
    "SearchResponse",
    "Selection",
    "SelectionQueryAndObjectReferences",
    "Setting",
    "SettingCollection",
    "SettingValue",
    "SummaryField",
    "SummaryFieldType",
    "Synonym",
    "SynonymCollection",
    "TraversalRequest",
    "Type",
    "TypeCategory",
    "TypeCollection",
    "TypeConfiguration",
    "TypeConfigurationEvent",
    "TypeConfigurationEventFields",
    "TypeConfigurationFacet",
    "TypeConfigurationFacetDate",
    "TypeConfigurationFacetDateAccuracy",
    "TypeConfigurationFacetDateRange",
    "TypeConfigurationFacetNumerical",
    "TypeConfigurationFacetNumericalRange",
    "TypeConfigurationFacetRangeFilter",
    "TypeConfigurationFacetRangeFilterFromType",
    "TypeConfigurationFacetRangeFilterToType",
    "TypeConfigurationFacetTerms",
    "TypeConfigurationFacetTermsOrderBy",
    "TypeConfigurationFacetTermsOrderDirection",
    "TypeConfigurationFacetType",
    "TypeConfigurationFacetTypeFacet",
    "TypeConfigurationFacetTypeFacetOrderBy",
    "TypeConfigurationFacetTypeFacetOrderDirection",
    "TypeConfigurationGraph",
    "TypeConfigurationLabel",
    "TypeConfigurationSummary",
    "TypeConfigurationSummaryHighlighting",
    "TypeConfigurationSummaryHighlightingHighlighter",
    "TypeConfigurationTable",
    "TypeConfigurationTextAnalytics",
    "TypeField",
    "TypeFieldInnerFields",
    "TypeFieldOptions",
    "TypeFieldType",
    "TypeFields",
    "TypeOptions",
    "TypeStatus",
    "Vertex",
    "VertexAdjacentByType",
    "VertexDegreeByType",
    "VisualizationRequest",
    "VisualizationRequestOrder",
    "VisualizationRequestOrderDirection",
    "VisualizationRequestOrderField",
    "VisualizationRequestOrderFieldDirection",
    "VisualizationRequestOrderType",
    "VisualizationRequestType",
    "VisualizationRequestTypeFacets",
    "VisualizationRequestTypeFacetsMode",
    "VisualizationRequestTypeMap",
    "VisualizationRequestTypeMapFeature",
    "VisualizationRequestTypeSummary",
    "VisualizationRequestTypeTable",
    "VisualizationRequestTypeTimebar",
    "VisualizationRequestTypeTimeline",
    "VisualizationResponse",
    "VisualizationResponseType",
    "VisualizationResponseTypeFacets",
    "VisualizationResponseTypeFacetsGroup",
    "VisualizationResponseTypeFacetsGroupFacet",
    "VisualizationResponseTypeFacetsGroupFacetDate",
    "VisualizationResponseTypeFacetsGroupFacetDateAccuracy",
    "VisualizationResponseTypeFacetsGroupFacetDateRange",
    "VisualizationResponseTypeFacetsGroupFacetNumerical",
    "VisualizationResponseTypeFacetsGroupFacetNumericalRange",
    "VisualizationResponseTypeFacetsGroupFacetTerms",
    "VisualizationResponseTypeFacetsGroupFacetTermsBucket",
    "VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm",
    "VisualizationResponseTypeFacetsGroupFacetType",
    "VisualizationResponseTypeFacetsGroupFacetTypeBucket",
    "VisualizationResponseTypeFacetsGroupFacetTypeResults",
    "VisualizationResponseTypeHits",
    "VisualizationResponseTypeHitsCount",
    "VisualizationResponseTypeMap",
    "VisualizationResponseTypeMapCluster",
    "VisualizationResponseTypeMapFeature",
    "VisualizationResponseTypeSummary",
    "VisualizationResponseTypeSummaryResult",
    "VisualizationResponseTypeSummaryResultHighlighting",
    "VisualizationResponseTypeTable",
    "VisualizationResponseTypeTableColumn",
    "VisualizationResponseTypeTableColumnType",
    "VisualizationResponseTypeTimebar",
    "VisualizationResponseTypeTimebarBucket",
    "VisualizationResponseTypeTimebarInterval",
    "VisualizationResponseTypeTimeline",
    "VisualizationResponseTypeTimelineInterval",
    "VisualizationResponseTypeTimelineSwimLane",
)


def __getattr__(name: str) -> Any:
    try:
        submodule = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    value = getattr(importlib.import_module(f".{submodule}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})

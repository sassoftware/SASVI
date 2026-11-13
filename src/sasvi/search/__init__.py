# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public surface for ``sasvi.search``.

Import the canonical names from here:

    from sasvi.search import F, Q, Search, SearchPattern, SearchVisualization

The implementation is split by responsibility into private modules, which
are not part of the public API: ``_expressions`` (``Q``, ``F`` and the
expression classes), ``_order`` and ``_selection`` (sort and selection
input), ``_wire`` (the SAND vocabulary shared by all of them), ``_request``
(the client-free compile into SAND request bodies), ``_search`` and
``_pattern`` (the builders that send requests), and ``_responses`` (response
normalization into the result objects of :mod:`sasvi.search.results`).
"""

from .._preview import RequestPreview
from ..errors import SearchOperationError
from ._expressions import (
    CompoundQueryExpr,
    DateRangeFilterExpr,
    F,
    FieldExpr,
    FilterBooleanExpr,
    FilterExpr,
    FilterInput,
    FilterNotExpr,
    GeoBoxFilterExpr,
    GeoNamespace,
    GeoPolygonFilterExpr,
    GeoRadiusFilterExpr,
    GeoShapeFilterExpr,
    IdsQueryExpr,
    Q,
    QueryBooleanExpr,
    QueryExpr,
    QueryFilterExpr,
    QueryInput,
    RangeFilterExpr,
    RawFilterExpr,
    RawQueryExpr,
    TermsFilterExpr,
    TextQueryExpr,
    TypeFilterExpr,
    field,
)
from ._order import (
    Order,
    OrderEntry,
    OrderExpr,
    OrderInput,
)
from ._pattern import (
    PatternNodeScope,
    SearchPattern,
)
from ._request import (
    CentralityEdgeInput,
    SearchVisualization,
)
from ._responses import (
    FacetBucket,
    Facets,
)
from ._search import (
    Search,
)
from ._selection import (
    SelectionInput,
    SelectionSpec,
)
from ._wire import (
    DateAccuracy,
    FacetMode,
    FilterModel,
    GeoRelation,
    Language,
    OrderDirection,
    QueryModel,
    SearchMode,
    SearchView,
)
from .results import (
    CentralityMetrics,
    Edge,
    GraphCounts,
    GraphResult,
    HighlightingResult,
    PathEndpoint,
    PathResult,
    PathResults,
    SearchHit,
    SearchQueryModel,
    SearchResponseSnapshot,
    SearchResultRef,
    SearchResults,
    Vertex,
)

__all__ = [
    "CentralityEdgeInput",
    "CentralityMetrics",
    "CompoundQueryExpr",
    "DateAccuracy",
    "DateRangeFilterExpr",
    "Edge",
    "F",
    "FacetBucket",
    "FacetMode",
    "Facets",
    "FieldExpr",
    "FilterBooleanExpr",
    "FilterExpr",
    "FilterInput",
    "FilterModel",
    "FilterNotExpr",
    "GeoBoxFilterExpr",
    "GeoNamespace",
    "GeoPolygonFilterExpr",
    "GeoRadiusFilterExpr",
    "GeoRelation",
    "GeoShapeFilterExpr",
    "GraphCounts",
    "GraphResult",
    "HighlightingResult",
    "IdsQueryExpr",
    "Language",
    "Order",
    "OrderDirection",
    "OrderEntry",
    "OrderExpr",
    "OrderInput",
    "PathEndpoint",
    "PathResult",
    "PathResults",
    "PatternNodeScope",
    "Q",
    "QueryBooleanExpr",
    "QueryExpr",
    "QueryFilterExpr",
    "QueryInput",
    "QueryModel",
    "RangeFilterExpr",
    "RawFilterExpr",
    "RawQueryExpr",
    "RequestPreview",
    "Search",
    "SearchHit",
    "SearchMode",
    "SearchQueryModel",
    "SearchOperationError",
    "SearchPattern",
    "SearchResponseSnapshot",
    "SearchResultRef",
    "SearchResults",
    "SearchView",
    "SearchVisualization",
    "SelectionInput",
    "SelectionSpec",
    "TermsFilterExpr",
    "TextQueryExpr",
    "TypeFilterExpr",
    "Vertex",
    "field",
]

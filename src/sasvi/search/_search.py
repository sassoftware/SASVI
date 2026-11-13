# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``Search`` builder and its execution against SAND.

``Search`` is the fluent, immutable entry point: its chaining methods record
clauses, and its terminals (``summary``, ``count``, ``facets``, ``execute``,
the graph and path operations, and their ``_async`` and ``_preview`` siblings)
compile the clauses through ``_request._SearchClauses``,
send the request through the SAND API, and normalize the response.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, cast

from .._generated.sand.api.network import (
    centrality as _centrality_op,
)
from .._generated.sand.api.network import (
    get_edges as _get_edges_op,
)
from .._generated.sand.api.network import (
    get_vertex as _get_vertex_op,
)
from .._generated.sand.api.network import (
    graph_search as _graph_search_op,
)
from .._generated.sand.api.network import (
    graph_traversal as _graph_traversal_op,
)
from .._generated.sand.api.network import (
    paths_search as _paths_search_op,
)
from .._generated.sand.api.network import (
    related_objects_search as _related_objects_op,
)
from .._generated.sand.api.search import (
    highlight as _highlight_op,
)
from .._generated.sand.api.search import (
    search as _search_op,
)
from .._generated.sand.models.edge_collection import EdgeCollection
from .._generated.sand.models.graph import Graph
from .._generated.sand.models.highlighting import Highlighting
from .._generated.sand.models.object_identifier import ObjectIdentifier
from .._generated.sand.models.object_type_fields import ObjectTypeFields
from .._generated.sand.models.path_collection import PathCollection
from .._generated.sand.models.search_request import SearchRequest
from .._generated.sand.models.search_response import SearchResponse
from .._generated.sand.models.vertex import Vertex as GeneratedVertex
from .._generated.sand.models.visualization_response_type_facets import (
    VisualizationResponseTypeFacets,
)
from .._generated.sand.types import Unset
from .._preview import RequestPreview, build_preview
from .._protocols import AlertLookupProtocol, DocumentLookupProtocol
from .._service_utils import Page, bind_page, collection_items, paginate, paginate_async
from .._typing import JsonObject
from ..api import SandAPI
from ..errors import (
    InvalidSearchInputError,
    SearchScopeError,
    ensure_search_success,
)
from ._expressions import (
    FilterExpr,
    FilterInput,
    Q,
    QueryExpr,
    QueryInput,
    _coerce_filter_expr,
    _combine_filter,
    _combine_query,
)
from ._order import OrderInput, _coerce_order_input
from ._pattern import SearchPattern
from ._request import (
    CentralityEdgeInput,
    SearchVisualization,
    _centrality_body,
    _check_page_bounds,
    _SearchClauses,
)
from ._responses import (
    Facets,
    _extract_visualization,
    _hit_count,
    _normalize_path_collection,
    _normalize_search_results,
)
from ._selection import SelectionInput, SelectionSpec
from ._wire import (
    FacetMode,
    SearchMode,
    SearchView,
    _owned_input,
    _snapshot_value,
)
from .results import (
    CentralityMetrics,
    Edge,
    GraphResult,
    HighlightingResult,
    PathResults,
    SearchHit,
    SearchResponseSnapshot,
    SearchResults,
    Vertex,
)


@dataclass(frozen=True)
class Search:
    """Immutable fluent search builder over the handwritten SAND layer.

    Each chaining method returns a new ``Search`` instance so callers can reuse
    base searches and derive narrower variants without mutating shared state.
    """

    sand_api: SandAPI
    documents: DocumentLookupProtocol
    alerts: AlertLookupProtocol
    _query: QueryExpr | None = None
    _filter: FilterExpr | None = None
    _types: tuple[str, ...] | None = None
    _selection: SelectionInput | None = None
    _fields: tuple[ObjectTypeFields, ...] | None = None
    _order: Mapping[str, Any] | None = None
    _raw_request: SearchRequest | Mapping[str, Any] | None = None

    def __repr__(self) -> str:
        """Return a summary of the search builder's configured clauses."""
        parts: list[str] = []
        if self._types:
            parts.append(f"types={list(self._types)!r}")
        if self._query is not None:
            parts.append(f"query={self._query!r}")
        if self._filter is not None:
            parts.append(f"filter={self._filter!r}")
        if self._fields:
            field_names = [getattr(f, "entity_name", "?") for f in self._fields]
            parts.append(f"fields={field_names!r}")
        if self._raw_request is not None:
            parts.append("raw_request=<set>")
        return f"Search({', '.join(parts)})"

    def from_request(self, request: SearchRequest | Mapping[str, Any]) -> Search:
        """Seed the search from an existing raw/generated search request.

        Fluent clauses added afterwards narrow the seeded request: a later
        :meth:`query` or :meth:`filter` is AND-ed with the seeded clause, and
        :meth:`types` appends to the seeded types. :meth:`selection` replaces
        the seeded selection.

        Args:
            request: Generated ``SearchRequest`` model or plain payload mapping.

        Returns:
            A new ``Search`` rooted in the supplied request payload.
        """
        return replace(self, _raw_request=_owned_input(request))

    def to_dict(self) -> JsonObject:
        """Return a constructor-shaped snapshot of the fluent search builder."""
        return {
            "query": self._query.to_dict() if self._query is not None else None,
            "filter": self._filter.to_dict() if self._filter is not None else None,
            "types": list(self._types) if self._types is not None else None,
            "selection": _snapshot_value(self._selection) if self._selection is not None else None,
            "fields": _snapshot_value(self._fields) if self._fields is not None else None,
            "order": _snapshot_value(self._order) if self._order is not None else None,
            "raw_request": _snapshot_value(self._raw_request)
            if self._raw_request is not None
            else None,
        }

    def raw_dict(self) -> JsonObject:
        """Return the compiled SAND request payload for the current search."""
        return self._clauses().compile_request()

    def query(self, query: QueryInput) -> Search:
        """Add a query expression to the search.

        Args:
            query: Handwritten query expression, generated query model, or raw
                mapping payload.

        Returns:
            A new ``Search`` with the additional query clause applied.
        """
        return replace(self, _query=_combine_query(self._query, query))

    def filter(self, filter_: FilterInput) -> Search:
        """Add a filter expression to the search.

        Args:
            filter_: Handwritten filter expression, generated filter model, or raw
                mapping payload.

        Returns:
            A new ``Search`` with the additional filter clause applied.
        """
        return replace(self, _filter=_combine_filter(self._filter, filter_))

    def exclude(self, filter_: FilterInput) -> Search:
        """Exclude results matching the given filter expression.

        Args:
            filter_: Handwritten filter expression, generated filter model, or raw
                mapping payload to negate and apply.

        Returns:
            A new ``Search`` with the exclusion filter applied.
        """
        return self.filter(~_coerce_filter_expr(filter_))

    def text(self, text: str, *, modes: Iterable[SearchMode] | None = None) -> Search:
        """Add a free-text query clause, escaping Lucene metacharacters.

        ``Search.text`` is safe by default. :meth:`Q.safe_text` escapes every
        Lucene metacharacter in ``text`` and quotes a bare ``AND``, ``OR`` or
        ``NOT``, so any value (including untrusted input) parses as literal
        terms.

        For raw Lucene syntax (wildcards, field-scoped searches, boolean
        operators), use ``Search.query(Q.text(...))``. For the SAS parser,
        use ``Search.query(Q.text(..., language="sas"))``.

        Args:
            text: Search text. Treated as a literal, so special characters do
                not retain their Lucene meaning.
            modes: SAND text-query modes such as ``["synonym"]`` or
                ``["phonetic"]``. ``"standard"`` is always sent first.
                ``None`` (the default) sends no modes. See :meth:`Q.text`.

        Returns:
            A new :class:`Search` with the safe text query applied.

        Raises:
            InvalidSearchInputError: When ``modes`` is empty, a bare string,
                or holds an unknown mode.
        """
        return self.query(Q.safe_text(text, modes=modes))

    def types(self, *type_names: str) -> Search:
        """Restrict the search to one or more entity types.

        Repeated calls append: ``.types("alerts").types("cases")`` produces a
        search scoped to both ``alerts`` and ``cases``. Duplicate names are
        kept, and in their original order, so the payload on the wire matches
        what the caller asked for exactly.

        Args:
            *type_names: Entity type names accepted by SAND.

        Returns:
            A new ``Search`` restricted to those types in addition to any
            previously scoped types.
        """
        existing = self._types or ()
        return replace(self, _types=existing + tuple(type_names))

    def selection(self, selection: SelectionInput) -> Search:
        """Attach a SAND selection payload used by graph-style operations.

        Args:
            selection: ``SelectionSpec``, generated ``Selection`` model, or raw
                mapping payload.

        Returns:
            A new ``Search`` with the selection payload attached.
        """
        return replace(self, _selection=_owned_input(selection))

    def fields(self, *field_names: str, entity_name: str | None = None) -> Search:
        """Request a narrower field set for summary/table visualizations.

        Repeated calls accumulate per-entity-type selections:

        - Same ``entity_name`` twice: field names are merged into one
          ``ObjectTypeFields`` payload, preserving order, dropping duplicates.
        - Different ``entity_name`` values: separate ``ObjectTypeFields``
          payloads are appended, enabling multi-type table views.

        ``entity_name`` defaults to the search's single scoped type when the
        search targets exactly one type. When the search targets multiple
        types, ``entity_name`` must be supplied explicitly so the SDK knows
        which type the fields belong to.

        Args:
            *field_names: Field names to request in summary/table visualizations.
            entity_name: Explicit entity type name. Required when the search
                targets more than one type; inferred from ``types()`` when
                the search is scoped to exactly one type.

        Returns:
            A new ``Search`` with the visualization field selection attached.

        Raises:
            SearchScopeError: If ``entity_name`` cannot be inferred and was
                not supplied.
        """
        resolved_entity = entity_name or self._clauses().default_field_entity_name()
        if resolved_entity is None:
            scoped_types = list(self._types or ())
            scope_hint = (
                f" (got: {scoped_types!r})" if scoped_types else " (the search has no types)"
            )
            raise SearchScopeError(
                "fields() needs an explicit entity_name=... when the search "
                f"targets multiple entity types{scope_hint}. "
                'Example: .fields("name", entity_name="alerts")'
                '.fields("label", entity_name="cases")'
            )

        existing = self._fields or ()
        merged: list[ObjectTypeFields] = []
        appended = False
        for entry in existing:
            if entry.entity_name == resolved_entity:
                entry_names = entry.field_names
                existing_names = list(entry_names) if not isinstance(entry_names, Unset) else []
                for name in field_names:
                    if name not in existing_names:
                        existing_names.append(name)
                merged.append(
                    ObjectTypeFields(entity_name=resolved_entity, field_names=existing_names)
                )
                appended = True
            else:
                merged.append(entry)
        if not appended:
            merged.append(
                ObjectTypeFields(entity_name=resolved_entity, field_names=list(field_names))
            )
        return replace(self, _fields=tuple(merged))

    def sort(self, order: OrderInput) -> Search:
        """Set the visualization ordering for summary/table views.

        ``order`` accepts:

        * An :class:`OrderExpr` from the :class:`Order` factories
          (``Order.relevance()``, ``Order.doc()``, ``Order.field("name")``,
          ``Order.compose(...)``).
        * A string shorthand: ``"created:desc"`` or
          ``"status:asc,score:desc"`` (comma-separated ``field[:dir]``
          entries; ``dir`` is ``asc``/``ascending``/``desc``/``descending``).
        * A generated :class:`VisualizationRequestOrder` model or a raw
          mapping payload for full SAND control.

        Args:
            order: The ordering, in any of the forms above. It replaces any
                ordering set before.

        Returns:
            A new :class:`Search` with the ordering attached.

        Raises:
            InvalidSearchInputError: When ``order`` is none of the forms
                above, or a string shorthand is empty or names an unknown
                direction.
        """
        return replace(self, _order=_coerce_order_input(order))

    def select(self, builder: Callable[[SelectionSpec], SelectionSpec]) -> Search:
        """Build and attach a selection inline.

        The ``builder`` callable receives a fresh :class:`SelectionSpec` and
        returns the configured spec. The resulting selection is attached to
        the search via :meth:`selection`.

        For reusable / standalone selections, instantiate :class:`SelectionSpec`
        directly and pass the result to :meth:`selection`.

        Args:
            builder: Callable that takes an empty :class:`SelectionSpec` and
                returns the configured spec.

        Returns:
            A new :class:`Search` with the selection attached.

        Example:
            search.select(
                lambda s: s.include(ids=[("alerts", "alert-1"), ("alerts", "alert-2")])
                          .deselect(ids=[("alerts", "alert-2")])
            )
        """
        return self.selection(builder(SelectionSpec()))

    def pattern(self) -> SearchPattern:
        """Start a graph/path pattern builder from this search root.

        Must be called on a fresh search. Apply per-node query/filter on the
        resulting pattern's ``start(...)`` / ``to(...)`` scopes instead of
        chaining clauses onto the outer search. The outer search's query and
        filter would otherwise be silently dropped.

        Raises:
            SearchScopeError: If the search already has a query, filter,
                explicit types, selection or seeded request attached.
        """
        # A search seeded with from_request(...) passed this check and
        # the seeded request contributed nothing to the path search.
        if (
            self._query is not None
            or self._filter is not None
            or self._types is not None
            or self._selection is not None
            or self._raw_request is not None
        ):
            raise SearchScopeError(
                "Search.pattern() must be called on a fresh search. Apply "
                "query/filter on the pattern's start()/to() scopes instead. "
                "(Got a search with query/filter/types/selection/from_request set.)"
            )
        return SearchPattern(_search=self._root())

    def summary(self, *, start: int = 0, limit: int = 50) -> SearchResults:
        """Execute the search as a summary-hit request.

        Args:
            start: Zero-based result offset within the full result set.
            limit: Maximum number of hits to return for this page.

        Returns:
            A :class:`SearchResults` page that knows how to fetch siblings
            via :meth:`SearchResults.next_page` / :meth:`SearchResults.iter_all`.

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the response carries no summary
                visualization.
        """
        response = self._execute_raw([
            self._clauses().hit_visualization("summary", start=start, limit=limit)
        ])
        return _normalize_search_results(
            response=response,
            view="summary",
            documents=self.documents,
            alerts=self.alerts,
            offset=start,
            limit=limit,
            source=self,
        )

    def table(self, *, start: int = 0, limit: int = 50) -> SearchResults:
        """Execute the search as a table-hit request.

        Args:
            start: Zero-based result offset within the full result set.
            limit: Maximum number of hits to return for this page.

        Returns:
            A :class:`SearchResults` page (table view).

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the response carries no table
                visualization.
        """
        response = self._execute_raw([
            self._clauses().hit_visualization("table", start=start, limit=limit)
        ])
        return _normalize_search_results(
            response=response,
            view="table",
            documents=self.documents,
            alerts=self.alerts,
            offset=start,
            limit=limit,
            source=self,
        )

    async def summary_async(self, *, start: int = 0, limit: int = 50) -> SearchResults:
        """Asynchronously execute the search as a summary-hit request.

        Args:
            start: Zero-based result offset within the full result set.
            limit: Maximum number of hits to return for this page.

        Returns:
            A :class:`SearchResults` page (summary view).

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the response carries no summary
                visualization.
        """
        response = await self._aexecute_raw([
            self._clauses().hit_visualization("summary", start=start, limit=limit)
        ])
        return _normalize_search_results(
            response=response,
            view="summary",
            documents=self.documents,
            alerts=self.alerts,
            offset=start,
            limit=limit,
            source=self,
        )

    async def table_async(self, *, start: int = 0, limit: int = 50) -> SearchResults:
        """Asynchronously execute the search as a table-hit request.

        Args:
            start: Zero-based result offset within the full result set.
            limit: Maximum number of hits to return for this page.

        Returns:
            A :class:`SearchResults` page (table view).

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the response carries no table
                visualization.
        """
        response = await self._aexecute_raw([
            self._clauses().hit_visualization("table", start=start, limit=limit)
        ])
        return _normalize_search_results(
            response=response,
            view="table",
            documents=self.documents,
            alerts=self.alerts,
            offset=start,
            limit=limit,
            source=self,
        )

    def iter(
        self,
        *,
        page_size: int = 100,
        view: SearchView = "summary",
    ) -> Iterator[SearchHit]:
        """Lazily walk every hit by paginating ``page_size`` at a time.

        This is the canonical pagination helper for large result sets. It pulls
        one page at a time and yields each :class:`SearchHit`. When SAND reports
        a hit count, the walk runs to that count and logs a WARNING if it ends
        short; without one, it stops at the first short page. Halt iteration to
        halt paging.

        Args:
            page_size: Number of hits to request per page; must be positive.
            view: Which visualization shape SAND returns per page,
                ``"summary"`` (default) or ``"table"``.

        Yields:
            Every :class:`SearchHit` matching the current search scope.

        Raises:
            InvalidSearchInputError: When ``page_size`` is not positive.
            SearchOperationError: When SAND rejects a page request.
            InvalidSearchQueryError: When a response carries no hit
                visualization.
            IncompleteListingError: When the server stops advancing, the page
                cap is reached, or a page after the first is refused.
        """
        method = self.summary if view == "summary" else self.table
        page = method(start=0, limit=page_size)
        yield from page.iter_all()

    async def iter_async(
        self,
        *,
        page_size: int = 100,
        view: SearchView = "summary",
    ) -> AsyncIterator[SearchHit]:
        """Asynchronously walk every hit by paginating ``page_size`` at a time.

        Same completeness contract as :meth:`iter`.

        Args:
            page_size: Number of hits to request per page; must be positive.
            view: Which visualization shape SAND returns per page,
                ``"summary"`` (default) or ``"table"``.

        Yields:
            Every :class:`SearchHit` matching the current search scope.

        Raises:
            InvalidSearchInputError: When ``page_size`` is not positive.
            SearchOperationError: When SAND rejects a page request.
            InvalidSearchQueryError: When a response carries no hit
                visualization.
            IncompleteListingError: When the server stops advancing, the page
                cap is reached, or a page after the first is refused.
        """
        amethod = self.summary_async if view == "summary" else self.table_async
        page = await amethod(start=0, limit=page_size)
        async for hit in page.iter_all_async():
            yield hit

    def count(self) -> int:
        """Execute the search as a hit-count request.

        Returns:
            Total matching hits for the current builder state.

        Raises:
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the response carries no hit count.
        """
        return _hit_count(self._execute_raw([SearchVisualization.count()]))

    def facets(
        self,
        *,
        facet_types: str | Sequence[str] | None = None,
        mode: FacetMode = "filter",
    ) -> Facets:
        """Execute the search as a facets request.

        Args:
            facet_types: Optional type restriction for the facet calculation.
            mode: Facet mode sent to SAND.

        Returns:
            The generated facets visualization payload.
        """
        response = self._execute_raw([
            SearchVisualization.facets(facet_types=facet_types, mode=mode)
        ])
        raw = cast(
            VisualizationResponseTypeFacets,
            _extract_visualization(response, VisualizationResponseTypeFacets),
        )
        return Facets(raw=raw)

    def execute(
        self,
        *visualizations: SearchVisualization | Mapping[str, Any] | Any,
    ) -> SearchResponseSnapshot:
        """Execute the search with one or more visualization requests.

        Args:
            *visualizations: ``SearchVisualization`` helpers, generated
                visualization models, or raw payload mappings.

        Returns:
            A :class:`SearchResponseSnapshot` wrapping the SAND
            ``SearchResponse`` with a readable ``visualizations`` dict and
            clean ``repr()``. Drop down to ``.raw`` for the typed model.
        """
        return SearchResponseSnapshot(self._execute_raw(visualizations or None))

    async def execute_async(
        self,
        *visualizations: SearchVisualization | Mapping[str, Any] | Any,
    ) -> SearchResponseSnapshot:
        """Asynchronously execute the search.

        Args:
            *visualizations: ``SearchVisualization`` helpers, generated
                visualization models, or raw payload mappings.

        Returns:
            A :class:`SearchResponseSnapshot` (see :meth:`execute`).
        """
        return SearchResponseSnapshot(await self._aexecute_raw(visualizations or None))

    def _execute_raw(
        self,
        visualizations: Sequence[SearchVisualization | Mapping[str, Any] | Any] | None,
    ) -> SearchResponse:
        """Internal sync execute returning the raw SAND ``SearchResponse``."""
        payload = self._clauses().search_request_payload(visualizations)
        result = ensure_search_success(self.sand_api.search(body=SearchRequest.from_dict(payload)))
        return cast(SearchResponse, result)

    async def _aexecute_raw(
        self,
        visualizations: Sequence[SearchVisualization | Mapping[str, Any] | Any] | None,
    ) -> SearchResponse:
        """Internal async execute returning the raw SAND ``SearchResponse``."""
        payload = self._clauses().search_request_payload(visualizations)
        result = ensure_search_success(
            await self.sand_api.search_async(body=SearchRequest.from_dict(payload))
        )
        return cast(SearchResponse, result)

    async def count_async(self) -> int:
        """Asynchronously execute the search as a hit-count request.

        Returns:
            Total matching hits for the current builder state.

        Raises:
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the response carries no hit count.
        """
        return _hit_count(await self._aexecute_raw([SearchVisualization.count()]))

    async def facets_async(
        self,
        *,
        facet_types: str | Sequence[str] | None = None,
        mode: FacetMode = "filter",
    ) -> Facets:
        """Asynchronously execute the search as a facets request.

        Args:
            facet_types: Optional type restriction for the facet calculation.
            mode: Facet mode sent to SAND.

        Returns:
            The generated facets visualization payload.
        """
        response = await self._aexecute_raw([
            SearchVisualization.facets(facet_types=facet_types, mode=mode)
        ])
        raw = cast(
            VisualizationResponseTypeFacets,
            _extract_visualization(response, VisualizationResponseTypeFacets),
        )
        return Facets(raw=raw)

    # ------------------------------------------------------------------
    # Graph and path terminals
    #
    # Each terminal builds its body once, through the matching ``*_body``
    # method of ``_SearchClauses``, and has three entry points:
    #   * ``*_preview`` returns the request as a ``RequestPreview`` (no network).
    #   * the sync executor sends the body through the sync SAND op.
    #   * the async sibling (``*_async``) sends it through the async SAND op.
    # ------------------------------------------------------------------

    def around_graph_preview(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        edge_types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        selection: SelectionInput | None = None,
        calculate_metrics: bool = True,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> RequestPreview:
        """Preview the request that :meth:`around_graph` would fire.

        Nothing is sent. Call ``.to_curl()`` on the result to render a
        copy-paste curl command, or read ``.body_model`` for the typed
        :class:`GraphRequest`.

        Args:
            vertex_types: Entity types to place in the graph, sent as
                ``vertexTypes``. Defaults to the search's types; with neither,
                SAND includes every type.
            edge_types: Relationship types to include, sent as ``edgeTypes``.
                ``None`` includes every type.
            filters: Extra filter AND-ed with the search's filter.
            selection: Selection to send in place of the one attached with
                :meth:`selection`.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex. The calculation is slow on highly connected vertices;
                pass ``False`` when the counts are not needed.
            expansion_limit: Most adjacent vertices a vertex may have. A vertex
                above the limit is left out of the edge search and the metrics.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            A :class:`RequestPreview` holding the method, URL, query string,
            headers, and body.
        """
        return build_preview(
            op_module=_graph_search_op,
            client=self.sand_api._client,
            body=self._clauses().around_graph_body(
                vertex_types=vertex_types,
                edge_types=edge_types,
                filters=filters,
                selection=selection,
            ),
            calculate_metrics=calculate_metrics,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
        )

    def around_graph(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        edge_types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        selection: SelectionInput | None = None,
        calculate_metrics: bool = True,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> GraphResult:
        """Build a graph around the current query/filter scope.

        Args:
            vertex_types: Entity types to place in the graph, sent as
                ``vertexTypes``. Defaults to the search's types; with neither,
                SAND includes every type.
            edge_types: Relationship types to include, sent as ``edgeTypes``.
                ``None`` includes every type.
            filters: Extra filter AND-ed with the search's filter.
            selection: Selection to send in place of the one attached with
                :meth:`selection`.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex. The calculation is slow on highly connected vertices;
                pass ``False`` when the counts are not needed.
            expansion_limit: Most adjacent vertices a vertex may have. A vertex
                above the limit is left out of the edge search and the metrics.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            The objects that matched the search as vertices, and the
            relationships between them as edges.

        Raises:
            SearchOperationError: When SAND rejects the request.
        """
        body = self._clauses().around_graph_body(
            vertex_types=vertex_types,
            edge_types=edge_types,
            filters=filters,
            selection=selection,
        )
        result = ensure_search_success(
            self.sand_api.graph_search(
                body=body,
                calculate_metrics=calculate_metrics,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )
        )
        return GraphResult(cast(Graph, result))

    async def around_graph_async(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        edge_types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        selection: SelectionInput | None = None,
        calculate_metrics: bool = True,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> GraphResult:
        """Async sibling of :meth:`around_graph`.

        Args:
            vertex_types: Entity types to place in the graph, sent as
                ``vertexTypes``. Defaults to the search's types; with neither,
                SAND includes every type.
            edge_types: Relationship types to include, sent as ``edgeTypes``.
                ``None`` includes every type.
            filters: Extra filter AND-ed with the search's filter.
            selection: Selection to send in place of the one attached with
                :meth:`selection`.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex. The calculation is slow on highly connected vertices;
                pass ``False`` when the counts are not needed.
            expansion_limit: Most adjacent vertices a vertex may have. A vertex
                above the limit is left out of the edge search and the metrics.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            The objects that matched the search as vertices, and the
            relationships between them as edges.

        Raises:
            SearchOperationError: When SAND rejects the request.
        """
        body = self._clauses().around_graph_body(
            vertex_types=vertex_types,
            edge_types=edge_types,
            filters=filters,
            selection=selection,
        )
        result = ensure_search_success(
            await self.sand_api.graph_search_async(
                body=body,
                calculate_metrics=calculate_metrics,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )
        )
        return GraphResult(cast(Graph, result))

    # --- centrality -------------------------------------------------------

    def centrality_preview(
        self,
        *,
        edges: Sequence[CentralityEdgeInput | tuple[str, str, str] | Mapping[str, Any]],
    ) -> RequestPreview:
        """Preview the request that :meth:`centrality` would fire.

        Args:
            edges: The network's edges as :class:`CentralityEdgeInput`,
                ``(id, source, target)`` tuples or mappings.

        Returns:
            A :class:`RequestPreview`; ``.body_model`` is the typed
            :class:`CentralityNetwork`.

        Raises:
            InvalidSearchInputError: When ``edges`` is empty or an edge is
                malformed.
        """
        return build_preview(
            op_module=_centrality_op,
            client=self.sand_api._client,
            body=_centrality_body(edges=edges),
        )

    def centrality(
        self,
        *,
        edges: Sequence[CentralityEdgeInput | tuple[str, str, str] | Mapping[str, Any]],
    ) -> list[CentralityMetrics]:
        """Compute centrality metrics for a network (``POST /centrality``).

        The network is given explicitly; the builder's query, filter and types
        are not involved. Vertex ids are whatever the edges reference, e.g.
        ``"person~123"`` from a :class:`GraphResult`.

        Args:
            edges: The network's edges as :class:`CentralityEdgeInput`,
                ``(id, source, target)`` tuples or mappings.

        Returns:
            One :class:`CentralityMetrics` row per vertex.

        Raises:
            InvalidSearchInputError: When ``edges`` is empty or an edge is
                malformed.
            SearchOperationError: When SAND rejects the request.
        """
        result = ensure_search_success(self.sand_api.centrality(body=_centrality_body(edges=edges)))
        return [CentralityMetrics(cast(Any, item)) for item in collection_items(result)]

    async def centrality_async(
        self,
        *,
        edges: Sequence[CentralityEdgeInput | tuple[str, str, str] | Mapping[str, Any]],
    ) -> list[CentralityMetrics]:
        """Async sibling of :meth:`centrality`.

        Args:
            edges: The network's edges as :class:`CentralityEdgeInput`,
                ``(id, source, target)`` tuples or mappings.

        Returns:
            One :class:`CentralityMetrics` row per vertex.

        Raises:
            InvalidSearchInputError: When ``edges`` is empty or an edge is
                malformed.
            SearchOperationError: When SAND rejects the request.
        """
        result = ensure_search_success(
            await self.sand_api.centrality_async(body=_centrality_body(edges=edges))
        )
        return [CentralityMetrics(cast(Any, item)) for item in collection_items(result)]

    # --- edges ------------------------------------------------------------

    def edges_preview(self, *, start: int = 0, limit: int = 100) -> RequestPreview:
        """Preview the request that :meth:`edges` would fire.

        Args:
            start: Zero-based offset of the first edge.
            limit: Page size.

        Returns:
            A :class:`RequestPreview`; ``.body_model`` is the typed
            :class:`QueryRequest`.

        Raises:
            InvalidSearchInputError: When the builder carries a filter or no query.
        """
        return build_preview(
            op_module=_get_edges_op,
            client=self.sand_api._client,
            body=self._clauses().edges_body(),
            start=start,
            limit=limit,
        )

    def edges(self, *, start: int = 0, limit: int = 100) -> list[Edge]:
        """Find edges matching the builder's types and query (``POST /graphs/edges``).

        Args:
            start: Zero-based offset of the first edge.
            limit: Page size.

        Returns:
            One page of :class:`Edge` wrappers with summary information.

        Raises:
            InvalidSearchInputError: When the builder carries a filter (the
                endpoint has no filter clause) or no query (the endpoint
                rejects an empty query), or when ``start`` is negative or
                ``limit`` is not positive.
            SearchOperationError: When SAND rejects the request.
        """
        _check_page_bounds(start, limit)
        result = ensure_search_success(
            self.sand_api.get_edges(body=self._clauses().edges_body(), start=start, limit=limit)
        )
        return [Edge(cast(Any, item)) for item in collection_items(cast(EdgeCollection, result))]

    async def edges_async(self, *, start: int = 0, limit: int = 100) -> list[Edge]:
        """Async sibling of :meth:`edges`.

        Args:
            start: Zero-based offset of the first edge.
            limit: Page size.

        Returns:
            One page of :class:`Edge` wrappers.

        Raises:
            InvalidSearchInputError: When the builder carries a filter or no
                query, or when ``start`` is negative or ``limit`` is not positive.
            SearchOperationError: When SAND rejects the request.
        """
        _check_page_bounds(start, limit)
        result = ensure_search_success(
            await self.sand_api.get_edges_async(
                body=self._clauses().edges_body(), start=start, limit=limit
            )
        )
        return [Edge(cast(Any, item)) for item in collection_items(cast(EdgeCollection, result))]

    def edges_all(self, *, batch_size: int = 100, max_items: int | None = None) -> list[Edge]:
        """Collect every matching edge, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of edges returned.

        Returns:
            Every matching :class:`Edge` across the pages.

        Raises:
            InvalidSearchInputError: When ``batch_size`` is not positive or
                the builder carries a filter.
            SearchOperationError: When SAND rejects a page.
        """
        # A server that ignored ``start`` re-served one page forever, so the walk goes
        # through ``paginate``.
        if batch_size <= 0:
            raise InvalidSearchInputError("batch_size must be greater than 0")
        body = self._clauses().edges_body()

        def fetch(start: int, limit: int) -> Page[Edge]:
            # Returning a bare list threw away SAND's own count, so a
            # page it clamped short of `limit` ended the walk early.
            result = ensure_search_success(
                self.sand_api.get_edges(body=body, start=start, limit=limit)
            )
            return bind_page(result, lambda item: Edge(cast(Any, item)))

        return list(
            paginate(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda edge: (edge.type_name, edge.id),
                label="edges",
            )
        )

    async def edges_all_async(
        self, *, batch_size: int = 100, max_items: int | None = None
    ) -> list[Edge]:
        """Async sibling of :meth:`edges_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of edges returned.

        Returns:
            Every matching :class:`Edge` across the pages.

        Raises:
            InvalidSearchInputError: When ``batch_size`` is not positive or
                the builder carries a filter.
            SearchOperationError: When SAND rejects a page.
        """
        if batch_size <= 0:
            raise InvalidSearchInputError("batch_size must be greater than 0")
        body = self._clauses().edges_body()

        async def fetch(start: int, limit: int) -> Page[Edge]:
            result = ensure_search_success(
                await self.sand_api.get_edges_async(body=body, start=start, limit=limit)
            )
            return bind_page(result, lambda item: Edge(cast(Any, item)))

        return [
            edge
            async for edge in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda edge: (edge.type_name, edge.id),
                label="edges",
            )
        ]

    # --- vertex -----------------------------------------------------------

    def vertex_preview(
        self,
        *,
        type_name: str,
        identifier: str,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> RequestPreview:
        """Preview the request that :meth:`vertex` would fire.

        Args:
            type_name: The SAND type of the vertex.
            identifier: The object id within that type.
            expansion_limit: Cap on adjacent vertices SAND inspects.
            metrics_limit: Cap on edges SAND inspects for the metrics.
            metrics_aggregation_limit: Cap on per-type aggregation (``-1`` for
                no cap).

        Returns:
            A :class:`RequestPreview` for the ``GET``.
        """
        return build_preview(
            op_module=_get_vertex_op,
            client=self.sand_api._client,
            type_=type_name,
            identifier=identifier,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
        )

    def vertex(
        self,
        *,
        type_name: str,
        identifier: str,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> Vertex | None:
        """Fetch one vertex with its degree metrics (``GET /vertices/{type}/{id}``).

        Args:
            type_name: The SAND type of the vertex.
            identifier: The object id within that type.
            expansion_limit: Cap on adjacent vertices SAND inspects.
            metrics_limit: Cap on edges SAND inspects for the metrics.
            metrics_aggregation_limit: Cap on per-type aggregation (``-1`` for
                no cap).

        Returns:
            The :class:`Vertex`, or ``None`` when the object is not indexed.

        Raises:
            SearchOperationError: When SAND rejects the request.
        """
        result = ensure_search_success(
            self.sand_api.get_vertex(
                type_=type_name,
                identifier=identifier,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            ),
            missing_is_none=True,
        )
        return Vertex(cast(GeneratedVertex, result)) if result is not None else None

    async def vertex_async(
        self,
        *,
        type_name: str,
        identifier: str,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> Vertex | None:
        """Async sibling of :meth:`vertex`.

        Args:
            type_name: The SAND type of the vertex.
            identifier: The object id within that type.
            expansion_limit: Cap on adjacent vertices SAND inspects.
            metrics_limit: Cap on edges SAND inspects for the metrics.
            metrics_aggregation_limit: Cap on per-type aggregation.

        Returns:
            The :class:`Vertex`, or ``None`` when the object is not indexed.

        Raises:
            SearchOperationError: When SAND rejects the request.
        """
        result = ensure_search_success(
            await self.sand_api.get_vertex_async(
                type_=type_name,
                identifier=identifier,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            ),
            missing_is_none=True,
        )
        return Vertex(cast(GeneratedVertex, result)) if result is not None else None

    def expand_graph_preview(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        vertex_filter: FilterInput | None = None,
        edge_types: str | Sequence[str] | None = None,
        edge_filter: FilterInput | None = None,
        depth: int = 1,
        extended_format: bool = True,
        graph_object_ids: Sequence[ObjectIdentifier | tuple[str, str] | Any] | None = None,
        graph_compound_values: Sequence[str] | None = None,
        calculate_metrics: bool = True,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> RequestPreview:
        """Preview the request that :meth:`expand_graph` would fire.

        Args:
            vertex_types: Entity types the traversal may reach. Defaults to the
                builder's types.
            vertex_filter: Filter every reached vertex must match.
            edge_types: Relationship types the traversal may follow.
            edge_filter: Filter every followed edge must match.
            depth: Number of hops to expand from the search scope.
            extended_format: Ask SAND for the extended format, which returns
                the edges and each vertex's degree and adjacent counts. On by
                default; ``False`` returns the vertices only.
            graph_object_ids: Extra vertices to include, as
                :class:`ObjectIdentifier` values or ``(type, id)`` pairs.
            graph_compound_values: Extra compound values to include.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            The request, built but not sent.
        """
        return build_preview(
            op_module=_graph_traversal_op,
            client=self.sand_api._client,
            body=self._clauses().expand_graph_body(
                vertex_types=vertex_types,
                vertex_filter=vertex_filter,
                edge_types=edge_types,
                edge_filter=edge_filter,
                depth=depth,
                extended_format=extended_format,
                graph_object_ids=graph_object_ids,
                graph_compound_values=graph_compound_values,
            ),
            calculate_metrics=calculate_metrics,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
        )

    def expand_graph(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        vertex_filter: FilterInput | None = None,
        edge_types: str | Sequence[str] | None = None,
        edge_filter: FilterInput | None = None,
        depth: int = 1,
        extended_format: bool = True,
        graph_object_ids: Sequence[ObjectIdentifier | tuple[str, str] | Any] | None = None,
        graph_compound_values: Sequence[str] | None = None,
        calculate_metrics: bool = True,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> GraphResult:
        """Traverse outward from the current search scope to expand a graph.

        Args:
            vertex_types: Entity types the traversal may reach. Defaults to the
                builder's types.
            vertex_filter: Filter every reached vertex must match.
            edge_types: Relationship types the traversal may follow.
            edge_filter: Filter every followed edge must match.
            depth: Number of hops to expand from the search scope.
            extended_format: Ask SAND for the extended format, which returns
                the edges and each vertex's degree and adjacent counts. On by
                default; ``False`` returns the vertices only.
            graph_object_ids: Extra vertices to include, as
                :class:`ObjectIdentifier` values or ``(type, id)`` pairs.
            graph_compound_values: Extra compound values to include.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            The traversed graph.

        Raises:
            SearchOperationError: When SAND rejects the traversal.
        """
        body = self._clauses().expand_graph_body(
            vertex_types=vertex_types,
            vertex_filter=vertex_filter,
            edge_types=edge_types,
            edge_filter=edge_filter,
            depth=depth,
            extended_format=extended_format,
            graph_object_ids=graph_object_ids,
            graph_compound_values=graph_compound_values,
        )
        result = ensure_search_success(
            self.sand_api.graph_traversal(
                body=body,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )
        )
        return GraphResult(cast(Graph, result))

    async def expand_graph_async(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        vertex_filter: FilterInput | None = None,
        edge_types: str | Sequence[str] | None = None,
        edge_filter: FilterInput | None = None,
        depth: int = 1,
        extended_format: bool = True,
        graph_object_ids: Sequence[ObjectIdentifier | tuple[str, str] | Any] | None = None,
        graph_compound_values: Sequence[str] | None = None,
        calculate_metrics: bool = True,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> GraphResult:
        """Asynchronously traverse outward from the current search scope.

        Args:
            vertex_types: Entity types the traversal may reach. Defaults to the
                builder's types.
            vertex_filter: Filter every reached vertex must match.
            edge_types: Relationship types the traversal may follow.
            edge_filter: Filter every followed edge must match.
            depth: Number of hops to expand from the search scope.
            extended_format: Ask SAND for the extended format, which returns
                the edges and each vertex's degree and adjacent counts. On by
                default; ``False`` returns the vertices only.
            graph_object_ids: Extra vertices to include, as
                :class:`ObjectIdentifier` values or ``(type, id)`` pairs.
            graph_compound_values: Extra compound values to include.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            The traversed graph.

        Raises:
            SearchOperationError: When SAND rejects the traversal.
        """
        body = self._clauses().expand_graph_body(
            vertex_types=vertex_types,
            vertex_filter=vertex_filter,
            edge_types=edge_types,
            edge_filter=edge_filter,
            depth=depth,
            extended_format=extended_format,
            graph_object_ids=graph_object_ids,
            graph_compound_values=graph_compound_values,
        )
        result = ensure_search_success(
            await self.sand_api.graph_traversal_async(
                body=body,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )
        )
        return GraphResult(cast(Graph, result))

    def paths_from_preview(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        next_level: Any | None = None,
        start: int = 0,
        limit: int = 20,
        calculate_metrics: bool = False,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> RequestPreview:
        """Preview the request that :meth:`paths_from` would fire.

        Nothing is sent, and ``start`` and ``limit`` are not range-checked.

        Args:
            object_ref: The seed object, as an ``ObjectIdentifier``, a
                ``(type, id)`` tuple, or an object exposing ``type``/``id``.
            types: Start-object types, sent as the request's ``types``;
                defaults to the search's types. SAND reads ``types``,
                ``query`` and ``filter`` as another way to pick start
                objects. The request also names the seed's ``type`` and
                ``id``, and the SAND spec does not say how the two combine.
                To restrict the hops, use ``next_level``.
            filters: Extra filter AND-ed with the search's filter and sent
                as the request's start-object ``filter``, like ``types``.
            next_level: Raw ``nextLevel`` payload that restricts the next
                hop, with the SAND keys ``vertexTypes``, ``vertexFilter``,
                ``edgeTypes``, ``edgeFilter`` and a nested ``nextLevel``.
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex on the paths. Off by default because it is slow on
                highly connected vertices.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            A :class:`RequestPreview` holding the method, URL, query string,
            headers, and body.

        Raises:
            InvalidSearchInputError: When ``object_ref`` is not an
                ``ObjectIdentifier``, a ``(type, id)`` tuple, or an object
                exposing a type and id.
        """
        return build_preview(
            op_module=_paths_search_op,
            client=self.sand_api._client,
            body=self._clauses().paths_from_body(
                object_ref=object_ref, types=types, filters=filters, next_level=next_level
            ),
            start=start,
            limit=limit,
            calculate_metrics=calculate_metrics,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
        )

    def paths_from(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        next_level: Any | None = None,
        start: int = 0,
        limit: int = 20,
        calculate_metrics: bool = False,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> PathResults:
        """Find paths that start from a concrete object and match this search scope.

        Args:
            object_ref: The seed object, as an ``ObjectIdentifier``, a
                ``(type, id)`` tuple, or an object exposing ``type``/``id``.
            types: Start-object types, sent as the request's ``types``;
                defaults to the search's types. SAND reads ``types``,
                ``query`` and ``filter`` as another way to pick start
                objects. The request also names the seed's ``type`` and
                ``id``, and the SAND spec does not say how the two combine.
                To restrict the hops, use ``next_level``.
            filters: Extra filter AND-ed with the search's filter and sent
                as the request's start-object ``filter``, like ``types``.
            next_level: Raw ``nextLevel`` payload that restricts the next
                hop, with the SAND keys ``vertexTypes``, ``vertexFilter``,
                ``edgeTypes``, ``edgeFilter`` and a nested ``nextLevel``.
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex on the paths. Off by default because it is slow on
                highly connected vertices.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            One page of :class:`PathResults` that can fetch the pages after it.

        Raises:
            InvalidSearchInputError: When ``start`` is negative, ``limit`` is
                not positive, or ``object_ref`` is not an ``ObjectIdentifier``,
                a ``(type, id)`` tuple, or an object exposing a type and id.
            SearchOperationError: When SAND rejects the request.
        """
        _check_page_bounds(start, limit)
        body = self._clauses().paths_from_body(
            object_ref=object_ref, types=types, filters=filters, next_level=next_level
        )
        result = ensure_search_success(
            self.sand_api.paths_search(
                body=body,
                start=start,
                limit=limit,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )
        )

        def _next_page(*, start: int) -> PathResults:
            return self.paths_from(
                object_ref=object_ref,
                types=types,
                filters=filters,
                next_level=next_level,
                start=start,
                limit=limit,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )

        async def _anext_page(*, start: int) -> PathResults:
            return await self.paths_from_async(
                object_ref=object_ref,
                types=types,
                filters=filters,
                next_level=next_level,
                start=start,
                limit=limit,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )

        return _normalize_path_collection(
            cast(PathCollection, result),
            next_fetcher=_next_page,
            anext_fetcher=_anext_page,
            requested_start=start,
            requested_limit=limit,
        )

    async def paths_from_async(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        next_level: Any | None = None,
        start: int = 0,
        limit: int = 20,
        calculate_metrics: bool = False,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
        metrics_limit: int = 5000,
        metrics_aggregation_limit: int = -1,
    ) -> PathResults:
        """Async sibling of :meth:`paths_from`.

        Args:
            object_ref: The seed object, as an ``ObjectIdentifier``, a
                ``(type, id)`` tuple, or an object exposing ``type``/``id``.
            types: Start-object types, sent as the request's ``types``;
                defaults to the search's types. SAND reads ``types``,
                ``query`` and ``filter`` as another way to pick start
                objects. The request also names the seed's ``type`` and
                ``id``, and the SAND spec does not say how the two combine.
                To restrict the hops, use ``next_level``.
            filters: Extra filter AND-ed with the search's filter and sent
                as the request's start-object ``filter``, like ``types``.
            next_level: Raw ``nextLevel`` payload that restricts the next
                hop, with the SAND keys ``vertexTypes``, ``vertexFilter``,
                ``edgeTypes``, ``edgeFilter`` and a nested ``nextLevel``.
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            calculate_metrics: Calculate degree and adjacent counts for every
                vertex on the paths. Off by default because it is slow on
                highly connected vertices.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.
            metrics_limit: Most new vertices found while calculating metrics
                before SAND cancels the search.
            metrics_aggregation_limit: Leaf-vertex count above which the
                aggregation that excludes highly connected vertices is
                skipped. ``-1`` always runs it, ``0`` never does.

        Returns:
            One page of :class:`PathResults` that can fetch the pages after it.

        Raises:
            InvalidSearchInputError: When ``start`` is negative, ``limit`` is
                not positive, or ``object_ref`` is not an ``ObjectIdentifier``,
                a ``(type, id)`` tuple, or an object exposing a type and id.
            SearchOperationError: When SAND rejects the request.
        """
        _check_page_bounds(start, limit)
        body = self._clauses().paths_from_body(
            object_ref=object_ref, types=types, filters=filters, next_level=next_level
        )
        result = ensure_search_success(
            await self.sand_api.paths_search_async(
                body=body,
                start=start,
                limit=limit,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )
        )

        # This twin passed no sync fetcher, so a later sync next_page()
        # or iter_all() on a result obtained through async stopped after page
        # one, without a word when the server sent no count.
        def _next_page(*, start: int) -> PathResults:
            return self.paths_from(
                object_ref=object_ref,
                types=types,
                filters=filters,
                next_level=next_level,
                start=start,
                limit=limit,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )

        async def _anext_page(*, start: int) -> PathResults:
            return await self.paths_from_async(
                object_ref=object_ref,
                types=types,
                filters=filters,
                next_level=next_level,
                start=start,
                limit=limit,
                calculate_metrics=calculate_metrics,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
                metrics_limit=metrics_limit,
                metrics_aggregation_limit=metrics_aggregation_limit,
            )

        return _normalize_path_collection(
            cast(PathCollection, result),
            next_fetcher=_next_page,
            anext_fetcher=_anext_page,
            requested_start=start,
            requested_limit=limit,
        )

    def connect_to_preview(
        self,
        other: Search | QueryInput,
        *,
        end_types: str | Sequence[str] | None = None,
        end_filters: FilterInput | None = None,
        hops: int = 1,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> RequestPreview:
        """Preview the request that :meth:`connect_to` would fire.

        Nothing is sent, and ``start`` and ``limit`` are not range-checked.

        Args:
            other: The target scope: another ``Search`` or a query input.
            end_types: Entity types at the far end; defaults to the target's
                types.
            end_filters: Filter on the far end; defaults to the target's
                filter.
            hops: Most relationships on each path, from 1 (the default) to 4.
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.

        Returns:
            A :class:`RequestPreview` holding the method, URL, query string,
            headers, and body.
        """
        return build_preview(
            op_module=_related_objects_op,
            client=self.sand_api._client,
            body=self._clauses().connect_to_body(
                other=other._clauses() if isinstance(other, Search) else other,
                end_types=end_types,
                end_filters=end_filters,
                hops=hops,
            ),
            start=start,
            limit=limit,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
        )

    def connect_to(
        self,
        other: Search | QueryInput,
        *,
        end_types: str | Sequence[str] | None = None,
        end_filters: FilterInput | None = None,
        hops: int = 1,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> PathResults:
        """Find related paths between this search scope and another search/query.

        Args:
            other: The target scope: another ``Search`` or a query input.
            end_types: Entity types at the far end; defaults to the target's
                types.
            end_filters: Filter on the far end; defaults to the target's
                filter.
            hops: Most relationships on each path, from 1 (the default) to 4.
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.

        Returns:
            One page of :class:`PathResults` that can fetch the pages after it.

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
        """
        _check_page_bounds(start, limit)
        body = self._clauses().connect_to_body(
            other=other._clauses() if isinstance(other, Search) else other,
            end_types=end_types,
            end_filters=end_filters,
            hops=hops,
        )
        result = ensure_search_success(
            self.sand_api.related_objects_search(
                body=body,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )
        )

        def _next_page(*, start: int) -> PathResults:
            return self.connect_to(
                other=other,
                end_types=end_types,
                end_filters=end_filters,
                hops=hops,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        async def _anext_page(*, start: int) -> PathResults:
            return await self.connect_to_async(
                other=other,
                end_types=end_types,
                end_filters=end_filters,
                hops=hops,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        return _normalize_path_collection(
            cast(PathCollection, result),
            next_fetcher=_next_page,
            anext_fetcher=_anext_page,
            requested_start=start,
            requested_limit=limit,
        )

    async def connect_to_async(
        self,
        other: Search | QueryInput,
        *,
        end_types: str | Sequence[str] | None = None,
        end_filters: FilterInput | None = None,
        hops: int = 1,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> PathResults:
        """Async sibling of :meth:`connect_to`.

        Args:
            other: The target scope: another ``Search`` or a query input.
            end_types: Entity types at the far end; defaults to the target's
                types.
            end_filters: Filter on the far end; defaults to the target's
                filter.
            hops: Most relationships on each path, from 1 (the default) to 4.
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            edge_expansion_limit: Most new vertices found while traversing
                edges before SAND cancels the search.
            expansion_limit: Most new vertices found while searching vertices
                before SAND cancels the search.

        Returns:
            One page of :class:`PathResults` that can fetch the pages after it.

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
        """
        _check_page_bounds(start, limit)
        body = self._clauses().connect_to_body(
            other=other._clauses() if isinstance(other, Search) else other,
            end_types=end_types,
            end_filters=end_filters,
            hops=hops,
        )
        result = ensure_search_success(
            await self.sand_api.related_objects_search_async(
                body=body,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )
        )

        # This twin passed no sync fetcher, so a later sync next_page()
        # or iter_all() on a result obtained through async stopped after page
        # one, without a word when the server sent no count.
        def _next_page(*, start: int) -> PathResults:
            return self.connect_to(
                other=other,
                end_types=end_types,
                end_filters=end_filters,
                hops=hops,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        async def _anext_page(*, start: int) -> PathResults:
            return await self.connect_to_async(
                other=other,
                end_types=end_types,
                end_filters=end_filters,
                hops=hops,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        return _normalize_path_collection(
            cast(PathCollection, result),
            next_fetcher=_next_page,
            anext_fetcher=_anext_page,
            requested_start=start,
            requested_limit=limit,
        )

    def explain_match_preview(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        query: QueryInput | None = None,
        include_field_highlighting: bool | None = None,
        default_child_entity_limit: int | None = None,
        child_entity_highlighting_parameters: Any | None = None,
    ) -> RequestPreview:
        """Preview the request that :meth:`explain_match` would fire.

        Nothing is sent.

        Args:
            object_ref: The object to explain, as an ``ObjectIdentifier``, a
                ``(type, id)`` tuple, or an object exposing ``type``/``id``.
            query: Query to highlight against, in place of the search's own
                query. ``None`` uses the search's query.
            include_field_highlighting: Whether SAND returns highlighting
                snippets for the object's top-level fields. ``None`` leaves the
                field out of the request and takes the server default.
            default_child_entity_limit: Most child objects highlighted per
                child entity when ``child_entity_highlighting_parameters`` sets
                no limit for it. ``0`` leaves child highlighting out. ``None``
                takes the server default of 10.
            child_entity_highlighting_parameters: Paging per child entity,
                keyed by child entity name, each with ``start`` and ``limit``.
                A generated model or a raw mapping; sent as given.

        Returns:
            A :class:`RequestPreview` holding the method, URL, query string,
            headers, and body.

        Raises:
            InvalidSearchInputError: When ``object_ref`` is not an
                ``ObjectIdentifier``, a ``(type, id)`` tuple, or an object
                exposing a type and id.
        """
        return build_preview(
            op_module=_highlight_op,
            client=self.sand_api._client,
            body=self._clauses().explain_match_body(
                object_ref=object_ref,
                query=query,
                include_field_highlighting=include_field_highlighting,
                default_child_entity_limit=default_child_entity_limit,
                child_entity_highlighting_parameters=child_entity_highlighting_parameters,
            ),
        )

    def explain_match(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        query: QueryInput | None = None,
        include_field_highlighting: bool | None = None,
        default_child_entity_limit: int | None = None,
        child_entity_highlighting_parameters: Any | None = None,
    ) -> HighlightingResult:
        """Explain why one object matches a query by requesting highlighting.

        Args:
            object_ref: The object to explain, as an ``ObjectIdentifier``, a
                ``(type, id)`` tuple, or an object exposing ``type``/``id``.
            query: Query to highlight against, in place of the search's own
                query. ``None`` uses the search's query.
            include_field_highlighting: Whether SAND returns highlighting
                snippets for the object's top-level fields. ``None`` leaves the
                field out of the request and takes the server default.
            default_child_entity_limit: Most child objects highlighted per
                child entity when ``child_entity_highlighting_parameters`` sets
                no limit for it. ``0`` leaves child highlighting out. ``None``
                takes the server default of 10.
            child_entity_highlighting_parameters: Paging per child entity,
                keyed by child entity name, each with ``start`` and ``limit``.
                A generated model or a raw mapping; sent as given.

        Returns:
            The highlighting snippets for the object's fields and child
            objects.

        Raises:
            InvalidSearchInputError: When ``object_ref`` is not an
                ``ObjectIdentifier``, a ``(type, id)`` tuple, or an object
                exposing a type and id.
            SearchOperationError: When SAND rejects the request.
        """
        body = self._clauses().explain_match_body(
            object_ref=object_ref,
            query=query,
            include_field_highlighting=include_field_highlighting,
            default_child_entity_limit=default_child_entity_limit,
            child_entity_highlighting_parameters=child_entity_highlighting_parameters,
        )
        result = ensure_search_success(self.sand_api.highlight(body=body))
        return HighlightingResult(cast(Highlighting, result))

    async def explain_match_async(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        query: QueryInput | None = None,
        include_field_highlighting: bool | None = None,
        default_child_entity_limit: int | None = None,
        child_entity_highlighting_parameters: Any | None = None,
    ) -> HighlightingResult:
        """Async sibling of :meth:`explain_match`.

        Args:
            object_ref: The object to explain, as an ``ObjectIdentifier``, a
                ``(type, id)`` tuple, or an object exposing ``type``/``id``.
            query: Query to highlight against, in place of the search's own
                query. ``None`` uses the search's query.
            include_field_highlighting: Whether SAND returns highlighting
                snippets for the object's top-level fields. ``None`` leaves the
                field out of the request and takes the server default.
            default_child_entity_limit: Most child objects highlighted per
                child entity when ``child_entity_highlighting_parameters`` sets
                no limit for it. ``0`` leaves child highlighting out. ``None``
                takes the server default of 10.
            child_entity_highlighting_parameters: Paging per child entity,
                keyed by child entity name, each with ``start`` and ``limit``.
                A generated model or a raw mapping; sent as given.

        Returns:
            The highlighting snippets for the object's fields and child
            objects.

        Raises:
            InvalidSearchInputError: When ``object_ref`` is not an
                ``ObjectIdentifier``, a ``(type, id)`` tuple, or an object
                exposing a type and id.
            SearchOperationError: When SAND rejects the request.
        """
        body = self._clauses().explain_match_body(
            object_ref=object_ref,
            query=query,
            include_field_highlighting=include_field_highlighting,
            default_child_entity_limit=default_child_entity_limit,
            child_entity_highlighting_parameters=child_entity_highlighting_parameters,
        )
        result = ensure_search_success(await self.sand_api.highlight_async(body=body))
        return HighlightingResult(cast(Highlighting, result))

    def preview(
        self,
        *visualizations: SearchVisualization | Mapping[str, Any] | Any,
    ) -> RequestPreview:
        """Preview the request that :meth:`execute` would fire.

        Returns a :class:`RequestPreview` capturing method, URL, query
        string, headers, and body. Call ``.to_curl()`` to render a
        copy-paste curl command, or read ``.body_model`` for the typed
        :class:`SearchRequest`.

        When no visualizations are supplied, this previews the request
        :meth:`summary` would send at its default ``start`` and ``limit``,
        so callers can preview a search without constructing a visualization
        by hand. A bare :meth:`execute` has no such default and refuses to
        send; pass the same visualizations to both to preview an ``execute``.

        Args:
            *visualizations: ``SearchVisualization`` helpers, generated
                visualization models, or raw payload mappings. None previews
                the :meth:`summary` request.

        Returns:
            A :class:`RequestPreview` holding the method, URL, query string,
            headers, and body.
        """
        body = self._clauses().search_body(visualizations or None)
        return build_preview(
            op_module=_search_op,
            client=self.sand_api._client,
            body=body,
        )

    def _clauses(self) -> _SearchClauses:
        """Return this search's clauses, without the clients, for request building."""
        return _SearchClauses(
            query=self._query,
            filter=self._filter,
            types=self._types,
            selection=self._selection,
            fields=self._fields,
            order=self._order,
            raw_request=self._raw_request,
        )

    def _root(self) -> Search:
        return Search(sand_api=self.sand_api, documents=self.documents, alerts=self.alerts)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Graph-pattern search: paths from one node type to another.

Owns ``SearchPattern`` and ``PatternNodeScope``, the builder returned by
``Search.pattern()``. A one-hop pattern runs as a paths search; a longer one
runs as a related-objects search between the two node scopes.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

from .._generated.sand.api.network import (
    paths_search as _paths_search_op,
)
from .._generated.sand.models.path_collection import PathCollection
from .._generated.sand.models.paths_request import PathsRequest
from .._generated.sand.types import UNSET, Unset
from .._preview import RequestPreview, build_preview
from .._typing import JsonObject
from ..errors import (
    SearchScopeError,
    ensure_search_success,
)
from ._expressions import (
    FilterExpr,
    FilterInput,
    QueryExpr,
    QueryInput,
    _coerce_filter_expr,
    _combine_filter,
    _combine_query,
)
from ._request import (
    _check_page_bounds,
    _one_hop_paths_body,
    _PatternNode,
)
from ._responses import _normalize_path_collection, _path_count
from ._wire import _snapshot_value
from .results import (
    GraphResult,
    PathResults,
)

if TYPE_CHECKING:
    from ._search import Search


@dataclass(frozen=True)
class SearchPattern:
    """Path-pattern builder layered on top of the fluent ``Search`` API."""

    _search: Search
    _start: _PatternNode | None = None
    _end: _PatternNode | None = None
    _hop_limit: int | None = None

    def to_dict(self) -> JsonObject:
        """Return a constructor-shaped snapshot of the path-pattern builder."""
        return {
            "start": _snapshot_value(self._start) if self._start is not None else None,
            "end": _snapshot_value(self._end) if self._end is not None else None,
            "hop_limit": self._hop_limit,
            "search": self._search.to_dict(),
        }

    def start(self, type_name: str) -> PatternNodeScope:
        """Define the starting node type for the pattern.

        Args:
            type_name: Entity type name for the starting node.

        Returns:
            A node-scope builder for the start side of the pattern.
        """
        return PatternNodeScope(
            _pattern=replace(self, _start=_PatternNode(type_name=type_name)),
            _which="start",
        )

    def to(self, type_name: str) -> PatternNodeScope:
        """Define the ending node type for the pattern.

        Args:
            type_name: Entity type name for the ending node.

        Returns:
            A node-scope builder for the end side of the pattern.
        """
        return PatternNodeScope(
            _pattern=replace(self, _end=_PatternNode(type_name=type_name)),
            _which="end",
        )

    def within_hops(self, hops: int) -> SearchPattern:
        """Restrict the pattern to a maximum hop count.

        Args:
            hops: Maximum number of hops between the start and end nodes; must be
                at least 1.

        Returns:
            A new pattern with the hop cap applied.

        Raises:
            SearchScopeError: When ``hops`` is less than 1. A ``0`` would
                otherwise be silently treated as 1-hop (``self._hop_limit or 1``),
                giving wrong results with no error.
        """
        if hops < 1:
            raise SearchScopeError(f"within_hops(hops) requires hops >= 1; got {hops!r}")
        return replace(self, _hop_limit=hops)

    def at_hops(self, hops: int) -> SearchPattern:
        """Request an exact hop count.

        Exact-hop matching is not supported by the current SAND graph
        endpoints, so this method raises ``NotImplementedError`` at the call
        site instead of failing later from :meth:`find_paths`.

        Args:
            hops: Exact number of hops between the start and end nodes.

        Raises:
            NotImplementedError: Always, whatever ``hops`` is.
        """
        raise NotImplementedError(
            "Exact-hop pattern matching is not supported by the current graph endpoints"
        )

    def find_paths(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> PathResults:
        """Execute the pattern as a path search.

        Args:
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            edge_expansion_limit: Cap on edges SAND follows per vertex.
            expansion_limit: Cap on adjacent vertices SAND inspects.

        Returns:
            One page of :class:`PathResults` that can fetch the pages after it.

        Raises:
            SearchScopeError: When the pattern lacks a start or an end node.
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
        """
        if self._start is None or self._end is None:
            raise SearchScopeError("pattern().find_paths() requires both start() and to() nodes")
        _check_page_bounds(start, limit)

        if (self._hop_limit or 1) == 1:
            return self._find_paths_one_hop(
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        start_search = self._pattern_node_search(self._start)
        end_search = self._pattern_node_search(self._end)
        return start_search.connect_to(
            end_search,
            hops=self._hop_limit or 1,
            start=start,
            limit=limit,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
        )

    async def find_paths_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> PathResults:
        """Async sibling of :meth:`find_paths`.

        Args:
            start: Zero-based offset of the first path in the page.
            limit: Maximum number of paths to return for this page.
            edge_expansion_limit: Cap on edges SAND follows per vertex.
            expansion_limit: Cap on adjacent vertices SAND inspects.

        Returns:
            One page of :class:`PathResults` that can fetch the pages after it.

        Raises:
            SearchScopeError: When the pattern lacks a start or an end node.
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
            SearchOperationError: When SAND rejects the request.
        """
        if self._start is None or self._end is None:
            raise SearchScopeError("pattern().find_paths() requires both start() and to() nodes")
        _check_page_bounds(start, limit)

        if (self._hop_limit or 1) == 1:
            return await self._afind_paths_one_hop(
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        start_search = self._pattern_node_search(self._start)
        end_search = self._pattern_node_search(self._end)
        return await start_search.connect_to_async(
            end_search,
            hops=self._hop_limit or 1,
            start=start,
            limit=limit,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
        )

    def count(self) -> int:
        """Return the path count for the current pattern.

        Returns:
            The total number of paths the server reported.

        Raises:
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the server reported no path count.
        """
        return _path_count(self.find_paths())

    async def count_async(self) -> int:
        """Asynchronously return the path count for the current pattern.

        Returns:
            The total number of paths the server reported.

        Raises:
            SearchOperationError: When SAND rejects the request.
            InvalidSearchQueryError: When the server reported no path count.
        """
        return _path_count(await self.find_paths_async())

    def graph(self) -> GraphResult:
        """Pattern graph rendering is not currently supported by the endpoints.

        Raises:
            NotImplementedError: Always; the graph endpoints cannot render a
                pattern without approximation.
        """
        raise NotImplementedError(
            "Pattern graph output is not supported by the current graph endpoints "
            "without approximation"
        )

    def preview(self) -> RequestPreview:
        """Preview the request that :meth:`find_paths` would fire at its defaults.

        Dispatches to the same SAND operation ``find_paths`` would call
        (one-hop → ``/paths``, multi-hop → ``/relatedObjects``) and
        returns a :class:`RequestPreview` capturing the full wire
        request. The typed body model is reachable via ``.body_model``.
        This method takes no arguments, so the preview shows the default
        ``start``, ``limit`` and expansion limits; a ``find_paths(start=...,
        limit=...)`` call with other values is not previewable.

        Raises:
            SearchScopeError: When the pattern lacks a start or an end node.
        """
        if self._start is None or self._end is None:
            raise SearchScopeError("pattern().preview() requires both start() and to() nodes")
        if (self._hop_limit or 1) == 1:
            return build_preview(
                op_module=_paths_search_op,
                client=self._search.sand_api._client,
                body=self._build_one_hop_request(),
            )
        start_search = self._pattern_node_search(self._start)
        end_search = self._pattern_node_search(self._end)
        return start_search.connect_to_preview(end_search, hops=self._hop_limit or 1)

    def _pattern_node_search(self, node: _PatternNode) -> Search:
        search = self._search.types(node.type_name)
        if node.query is not None:
            search = search.query(node.query)
        if node.filter is not None:
            search = search.filter(node.filter)
        return search

    def _build_one_hop_request(self) -> PathsRequest:
        return _one_hop_paths_body(cast(_PatternNode, self._start), cast(_PatternNode, self._end))

    def _find_paths_one_hop(
        self,
        *,
        start: int,
        limit: int,
        edge_expansion_limit: int,
        expansion_limit: int,
    ) -> PathResults:
        body = self._build_one_hop_request()
        result = ensure_search_success(
            self._search.sand_api.paths_search(
                body=body,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )
        )

        # This built the result with no fetcher, so next_page() answered
        # None after a full first page and iter_all() ended one page in, as if
        # the pattern had no more paths.
        def _next_page(*, start: int) -> PathResults:
            return self._find_paths_one_hop(
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        async def _anext_page(*, start: int) -> PathResults:
            return await self._afind_paths_one_hop(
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

    async def _afind_paths_one_hop(
        self,
        *,
        start: int,
        limit: int,
        edge_expansion_limit: int,
        expansion_limit: int,
    ) -> PathResults:
        body = self._build_one_hop_request()
        result = ensure_search_success(
            await self._search.sand_api.paths_search_async(
                body=body,
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )
        )

        # This built the result with no fetcher, so next_page() answered
        # None after a full first page and iter_all() ended one page in, as if
        # the pattern had no more paths.
        def _next_page(*, start: int) -> PathResults:
            return self._find_paths_one_hop(
                start=start,
                limit=limit,
                edge_expansion_limit=edge_expansion_limit,
                expansion_limit=expansion_limit,
            )

        async def _anext_page(*, start: int) -> PathResults:
            return await self._afind_paths_one_hop(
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


@dataclass(frozen=True)
class PatternNodeScope:
    """Fluent scope for adding query and filter clauses to a graph pattern node."""

    _pattern: SearchPattern
    _which: str

    def query(self, query: QueryInput) -> PatternNodeScope:
        """Add a query clause to the current pattern node.

        Args:
            query: Handwritten query expression, generated query model, or raw mapping.

        Returns:
            The updated node-scope builder.
        """
        return self._replace_node(query=_combine_query(self._node().query, query))

    def filter(self, filter_: FilterInput) -> PatternNodeScope:
        """Add a filter clause to the current pattern node.

        Args:
            filter_: Handwritten filter expression, generated filter model, or raw mapping.

        Returns:
            The updated node-scope builder.
        """
        return self._replace_node(filter=_combine_filter(self._node().filter, filter_))

    def exclude(self, filter_: FilterInput) -> PatternNodeScope:
        """Exclude matches from the current pattern node.

        Args:
            filter_: Filter expression to negate and apply.

        Returns:
            The updated node-scope builder.
        """
        return self.filter(~_coerce_filter_expr(filter_))

    def within_hops(self, hops: int) -> SearchPattern:
        """Restrict the overall pattern to a maximum hop count.

        Args:
            hops: Maximum number of hops between the start and end nodes.

        Returns:
            The updated pattern.
        """
        return self._pattern.within_hops(hops)

    def at_hops(self, hops: int) -> SearchPattern:
        """Request an exact hop count on the overall pattern.

        Forwards to :meth:`SearchPattern.at_hops`, which raises
        ``NotImplementedError`` immediately.

        Args:
            hops: Exact number of hops between the start and end nodes.

        Raises:
            NotImplementedError: Always, whatever ``hops`` is.
        """
        return self._pattern.at_hops(hops)

    def to(self, type_name: str) -> PatternNodeScope:
        """Define the ending node type for the pattern.

        Args:
            type_name: Entity type name for the ending node.

        Returns:
            The end-node scope builder.
        """
        return self._pattern.to(type_name)

    def find_paths(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> PathResults:
        """Execute the current pattern as a path search.

        Args:
            start: Zero-based offset of the first path to return.
            limit: Maximum number of paths per page.
            edge_expansion_limit: Maximum number of edges the service expands.
            expansion_limit: Maximum number of vertices the service expands.

        Returns:
            Normalized path results.
        """
        # ``**kwargs`` hid these keywords from IDEs and mypy, so a
        # misspelt one surfaced as a TypeError one frame down.
        return self._pattern.find_paths(
            start=start,
            limit=limit,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
        )

    async def find_paths_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        edge_expansion_limit: int = 10000,
        expansion_limit: int = 2000,
    ) -> PathResults:
        """Async sibling of :meth:`find_paths`, forwarding to the pattern.

        Args:
            start: Zero-based offset of the first path to return.
            limit: Maximum number of paths per page.
            edge_expansion_limit: Maximum number of edges the service expands.
            expansion_limit: Maximum number of vertices the service expands.

        Returns:
            Normalized path results.
        """
        # ``**kwargs`` hid these keywords from IDEs and mypy, so a
        # misspelt one surfaced as a TypeError one frame down.
        return await self._pattern.find_paths_async(
            start=start,
            limit=limit,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
        )

    def count(self) -> int:
        """Return the path count for the current pattern."""
        return self._pattern.count()

    async def count_async(self) -> int:
        """Async sibling of :meth:`count`, forwarding to the pattern.

        Returns:
            The path count for the current pattern.
        """
        return await self._pattern.count_async()

    def preview(self) -> RequestPreview:
        """Forward to :meth:`SearchPattern.preview`."""
        return self._pattern.preview()

    def graph(self) -> GraphResult:
        """Forward to the pattern graph helper.

        Raises ``NotImplementedError`` immediately, because the current SAND
        graph endpoints do not support pattern graph rendering.
        """
        return self._pattern.graph()

    def _node(self) -> _PatternNode:
        node = self._pattern._start if self._which == "start" else self._pattern._end
        if node is None:
            raise SearchScopeError("Pattern node scope is not initialized")
        return node

    def _replace_node(
        self,
        *,
        query: QueryExpr | None | object = UNSET,
        filter: FilterExpr | None | object = UNSET,
    ) -> PatternNodeScope:
        current = self._node()
        updated = _PatternNode(
            type_name=current.type_name,
            query=current.query if isinstance(query, Unset) else cast(QueryExpr | None, query),
            filter=current.filter if isinstance(filter, Unset) else cast(FilterExpr | None, filter),
        )
        if self._which == "start":
            pattern = replace(self._pattern, _start=updated)
        else:
            pattern = replace(self._pattern, _end=updated)
        return PatternNodeScope(_pattern=pattern, _which=self._which)

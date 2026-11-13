# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Request building: the client-free compile from search state to SAND requests.

Owns ``_SearchClauses``, which holds the clauses of a search and compiles them
into each SAND request body (search, graph, traversal, paths, related objects,
edges, highlighting), and ``SearchVisualization``, which builds the
visualization blocks of a search request. Also owns the request-level rules
that are not part of any one expression: page bounds, type lists, the
match-all query some endpoints need, combining a seeded clause with a built
one, the centrality network body, and the one-hop path body of a pattern.

Nothing here holds a client, so every request a search would send can be built
and inspected without one.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Literal, cast

from .._generated.sand.models.centrality_edge import CentralityEdge
from .._generated.sand.models.centrality_network import CentralityNetwork
from .._generated.sand.models.graph_request import GraphRequest
from .._generated.sand.models.highlighting_request import HighlightingRequest
from .._generated.sand.models.object_identifier import ObjectIdentifier
from .._generated.sand.models.object_type_fields import ObjectTypeFields
from .._generated.sand.models.paths_request import PathsRequest
from .._generated.sand.models.query_request import QueryRequest
from .._generated.sand.models.related_objects_request import RelatedObjectsRequest
from .._generated.sand.models.search_request import SearchRequest
from .._generated.sand.models.selection import Selection
from .._generated.sand.models.traversal_request import TraversalRequest
from .._generated.sand.types import UNSET, Unset
from .._typing import JsonObject
from ..errors import (
    InvalidSearchInputError,
)
from ._expressions import (
    FilterExpr,
    FilterInput,
    IdsQueryExpr,
    QueryExpr,
    QueryFilterExpr,
    QueryInput,
    _coerce_filter_payload,
    _coerce_query_payload,
    _combine_filter,
)
from ._order import OrderInput, _coerce_order_payload, _order_scoped_to_types
from ._selection import SelectionInput, _coerce_selection_payload
from ._wire import (
    FILTER_TYPES,
    QUERY_TYPES,
    FacetMode,
    _copy_model,
    _normalize_identifier,
    _snapshot_value,
    _tag_filter_model,
    _tag_query_model,
    _tag_selection_model,
)


def _normalize_types(types: str | Sequence[str] | None) -> list[str] | Unset:
    if types is None:
        return UNSET
    if isinstance(types, str):
        return [types]
    return list(types)


def _check_page_bounds(start: int, limit: int) -> None:
    """Refuse a page window SAND cannot serve before anything is sent.

    Args:
        start: Zero-based offset of the page.
        limit: Page size.

    Raises:
        InvalidSearchInputError: When ``start`` is negative or ``limit`` is not
            positive.
    """
    # summary(start=-1) went out as wire start 0, limit=0 and negative
    # limits were sent as given, and edges(start=-3, limit=0) was sent, while
    # edges_all refused the same mistake locally. One rule for every page.
    if start < 0:
        raise InvalidSearchInputError(f"start must be 0 or greater; got {start}.")
    if limit <= 0:
        raise InvalidSearchInputError(f"limit must be greater than 0; got {limit}.")


def _and_clauses(
    kind: Literal["query", "filter"],
    seeded: dict[str, Any] | None,
    built: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """AND a seeded request's clause with the builder's own, keeping either alone.

    Args:
        kind: Which clause is being combined.
        seeded: The clause carried by ``from_request(...)``, if any.
        built: The clause the fluent methods compiled, if any.

    Returns:
        One clause, the conjunction, or ``None`` when neither side has one.
    """
    # ``.query()``, ``.filter()`` and ``.types()`` on a seeded search
    # overwrote the seeded clause instead of narrowing it, so the request went
    # out wider than either clause alone and nothing said so.
    if built is None:
        return seeded
    if seeded is None:
        return built
    key = "queries" if kind == "query" else "filters"
    return {"type": "and", key: [seeded, built]}


def _default_related_query_payload() -> dict[str, Any]:
    """Return a match-all query payload for related/path endpoints.

    Some graph/path endpoints reject requests where one side only has filters or
    types and no explicit query. In those cases we synthesize a harmless
    match-all text query so the request remains valid without changing the
    caller's intent.
    """
    return {"type": "text", "language": "lucene", "text": "*:*"}


def _should_inject_default_query(payload: Mapping[str, Any]) -> bool:
    """Return whether a compiled search payload needs a match-all query.

    Core SAND search requests reject empty queries even when the caller has
    already supplied meaningful scope through ``filter``, ``types``, or
    ``selection``. In those cases we synthesize a harmless match-all Lucene
    query so filter-only and type-only searches execute successfully.
    """
    query = payload.get("query")
    if isinstance(query, Mapping) and query:
        return False
    return any(key in payload for key in ("filter", "types", "selection"))


@dataclass(frozen=True)
class SearchVisualization:
    """Visualization request helper for search responses."""

    name: str
    request: Mapping[str, Any] | Any

    @classmethod
    def summary(
        cls,
        *,
        name: str = "summary",
        start: int = 1,
        limit: int = 50,
        fields: Sequence[ObjectTypeFields] | None = None,
        order: OrderInput | None = None,
    ) -> SearchVisualization:
        """Request summary-style hits from a search execution.

        Args:
            name: Visualization key used in the request payload.
            start: One-based result offset used by SAND summary views.
            limit: Maximum number of hits to return.
            fields: Optional explicit field selection payloads.
            order: Optional sort, in any form :meth:`Search.sort` accepts.

        Returns:
            A visualization request wrapper for ``Search.execute()``.

        Raises:
            InvalidSearchInputError: When ``order`` is not a supported sort
                input.
        """
        payload: dict[str, Any] = {
            "type": "summary",
            "start": start,
            "limit": limit,
        }
        fields_payload = _coerce_entity_fields(fields)
        if fields_payload is not None:
            payload["fields"] = fields_payload
        order_payload = _coerce_order_payload(order)
        if order_payload is not None:
            payload["order"] = order_payload
        return cls(name=name, request=payload)

    @classmethod
    def table(
        cls,
        *,
        name: str = "table",
        start: int = 1,
        limit: int = 50,
        fields: Sequence[ObjectTypeFields] | None = None,
        order: OrderInput | None = None,
    ) -> SearchVisualization:
        """Request table-style hits from a search execution.

        Args:
            name: Visualization key used in the request payload.
            start: One-based result offset used by SAND table views.
            limit: Maximum number of hits to return.
            fields: Optional explicit field selection payloads.
            order: Optional sort, in any form :meth:`Search.sort` accepts.

        Returns:
            A visualization request wrapper for ``Search.execute()``.

        Raises:
            InvalidSearchInputError: When ``order`` is not a supported sort
                input.
        """
        payload: dict[str, Any] = {
            "type": "table",
            "start": start,
            "limit": limit,
        }
        fields_payload = _coerce_entity_fields(fields)
        if fields_payload is not None:
            payload["fields"] = fields_payload
        order_payload = _coerce_order_payload(order)
        if order_payload is not None:
            payload["order"] = order_payload
        return cls(name=name, request=payload)

    @classmethod
    def count(cls, *, name: str = "hits") -> SearchVisualization:
        """Request a hit-count visualization.

        Args:
            name: Visualization key used in the request payload.

        Returns:
            A visualization request wrapper for hit counts.
        """
        return cls(name=name, request={"type": "hits"})

    @classmethod
    def facets(
        cls,
        *,
        name: str = "facets",
        facet_types: str | Sequence[str] | None = None,
        mode: FacetMode = "filter",
    ) -> SearchVisualization:
        """Request a facets visualization.

        Args:
            name: Visualization key used in the request payload.
            facet_types: Optional type restriction for the facet calculation.
            mode: Facet mode sent to SAND, typically ``"filter"``.

        Returns:
            A visualization request wrapper for facets.
        """
        payload: dict[str, Any] = {"type": "facets", "mode": mode}
        types = _normalize_types(facet_types)
        if not isinstance(types, Unset):
            payload["types"] = list(types)
        return cls(name=name, request=payload)

    def to_payload(self) -> JsonObject:
        """Return the visualization request as a plain payload dictionary."""
        return _coerce_visualization_request_payload(self.request)

    def to_dict(self) -> JsonObject:
        """Return a constructor-shaped snapshot of the visualization request."""
        return {
            "name": self.name,
            "request": _snapshot_value(self.request),
        }

    def raw_dict(self) -> JsonObject:
        """Return the SAND visualization request payload."""
        return self.to_payload()


def _coerce_entity_fields(
    fields: Sequence[ObjectTypeFields] | Sequence[Mapping[str, Any]] | None,
) -> list[dict[str, Any]] | None:
    if fields is None:
        return None
    payload: list[dict[str, Any]] = []
    for field_spec in fields:
        if isinstance(field_spec, ObjectTypeFields):
            payload.append(cast(dict[str, Any], field_spec.to_dict()))
        else:
            payload.append(deepcopy(dict(field_spec)))
    return payload


def _coerce_visualization_request_payload(value: Mapping[str, Any] | Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return deepcopy(dict(value))
    if hasattr(value, "to_dict"):
        # See _copy_model; a plain deepcopy leaked every unset field.
        return cast(dict[str, Any], _copy_model(value).to_dict())
    raise InvalidSearchInputError("Expected a visualization request model or mapping")


def _default_visualization_name(kind: str, counters: dict[str, int]) -> str:
    count = counters.get(kind, 0) + 1
    counters[kind] = count
    return kind if count == 1 else f"{kind}_{count}"


def _compile_visualizations(
    values: Sequence[SearchVisualization | Mapping[str, Any] | Any],
    *,
    types: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    compiled: dict[str, Any] = {}
    counters: dict[str, int] = {}
    for value in values:
        if isinstance(value, SearchVisualization):
            compiled[value.name] = value.to_payload()
            continue

        if isinstance(value, Mapping) and "type" not in value:
            for key, item in value.items():
                compiled[str(key)] = _coerce_visualization_request_payload(cast(Any, item))
            continue

        payload = _coerce_visualization_request_payload(value)
        kind = str(payload.get("type", "visualization"))
        compiled[_default_visualization_name(kind, counters)] = payload
    # The entityType qualification ran only through Search.sort,
    # so execute(SearchVisualization.summary(order=...)) on a single-type
    # search sent an entry SAND refuses outright.
    for payload in compiled.values():
        if payload.get("type") in ("summary", "table") and "order" in payload:
            payload["order"] = _order_scoped_to_types(payload["order"], types)
    return compiled


@dataclass(frozen=True, slots=True)
class CentralityEdgeInput:
    """One edge of the network handed to ``Search.centrality``.

    Attributes:
        id: The edge's identifier (any string unique within the network).
        source: The vertex id the edge starts at.
        target: The vertex id the edge ends at.
    """

    id: str
    source: str
    target: str

    def __post_init__(self) -> None:
        """Reject blank ids.

        Raises:
            InvalidSearchInputError: When ``id``, ``source`` or ``target`` is
                not a non-empty string.
        """
        for name in ("id", "source", "target"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise InvalidSearchInputError(
                    f"CentralityEdgeInput.{name} must be a non-empty string; got {value!r}"
                )

    @classmethod
    def coerce(
        cls, value: CentralityEdgeInput | tuple[str, str, str] | Mapping[str, Any]
    ) -> CentralityEdgeInput:
        """Lift an ``(id, source, target)`` tuple or mapping into an edge input.

        Args:
            value: A ``CentralityEdgeInput``, a three-tuple of
                ``(id, source, target)``, or a mapping with those keys.

        Returns:
            The edge input.

        Raises:
            InvalidSearchInputError: When ``value`` has none of those shapes.
        """
        if isinstance(value, CentralityEdgeInput):
            return value
        if isinstance(value, Mapping):
            return cls(
                id=cast(str, value.get("id")),
                source=cast(str, value.get("source")),
                target=cast(str, value.get("target")),
            )
        if isinstance(value, tuple) and len(value) == 3:
            return cls(id=value[0], source=value[1], target=value[2])
        raise InvalidSearchInputError(
            f"Expected CentralityEdgeInput or (id, source, target); got {value!r}"
        )

    def to_dict(self) -> JsonObject:
        """Return ``{"id": ..., "source": ..., "target": ...}``."""
        return {"id": self.id, "source": self.source, "target": self.target}

    def raw_dict(self) -> JsonObject:
        """Return the SAND ``CentralityEdge`` wire shape (adds ``version``)."""
        return {"version": 1, **self.to_dict()}


def _centrality_body(
    *, edges: Sequence[CentralityEdgeInput | tuple[str, str, str] | Mapping[str, Any]]
) -> CentralityNetwork:
    """Build the typed :class:`CentralityNetwork` that ``centrality`` would send."""
    coerced = [CentralityEdgeInput.coerce(edge) for edge in edges]
    if not coerced:
        raise InvalidSearchInputError(
            "centrality() needs at least one edge; pass edges=[(id, source, target), ...]"
        )
    return CentralityNetwork(
        version=1,
        edges=[
            CentralityEdge(version=1, id=edge.id, source=edge.source, target=edge.target)
            for edge in coerced
        ],
    )


@dataclass(frozen=True)
class _SearchClauses:
    """The clauses of one search and their compile into SAND request bodies.

    ``Search`` keeps the same clauses next to the clients it sends through. This
    class holds only the clauses, so every body a ``Search`` terminal sends can
    be built and inspected without a client. Each ``*_body`` method returns the
    typed model that the matching terminal and its ``*_preview`` sibling use.

    Attributes:
        query: The fluent query clause.
        filter: The fluent filter clause.
        types: The entity types named through ``Search.types``.
        selection: The selection attached through ``Search.selection``.
        fields: The per-type field lists for summary and table views.
        order: The coerced sort payload.
        raw_request: The request seeded through ``Search.from_request``.
    """

    query: QueryExpr | None = None
    filter: FilterExpr | None = None
    types: tuple[str, ...] | None = None
    selection: SelectionInput | None = None
    fields: tuple[ObjectTypeFields, ...] | None = None
    order: Mapping[str, Any] | None = None
    raw_request: SearchRequest | Mapping[str, Any] | None = None

    # ------------------------------------------------------------------
    # Search request
    # ------------------------------------------------------------------

    def compile_request(self) -> dict[str, Any]:
        """Compile the seeded request and the fluent clauses into one payload.

        Returns:
            The SAND search payload without the visualizations block.
        """
        # ``raw_dict`` and ``_search_request_payload`` were two copies
        # of this compile that only agreed by inspection.
        payload = self.raw_search_payload()
        payload["version"] = 3
        query_payload = self.compiled_query()
        if query_payload is not None:
            payload["query"] = query_payload
        filter_payload = self.compiled_filter()
        if filter_payload is not None:
            payload["filter"] = filter_payload
        selection_payload = _coerce_selection_payload(self.selection)
        if selection_payload is not None:
            payload["selection"] = selection_payload
        types = self.resolved_types()
        if not isinstance(types, Unset):
            payload["types"] = types
        if _should_inject_default_query(payload):
            payload["query"] = _default_related_query_payload()
        return payload

    def search_request_payload(
        self,
        visualizations: Sequence[SearchVisualization | Mapping[str, Any] | Any] | None,
    ) -> dict[str, Any]:
        """Compile the full search payload, visualizations included.

        Args:
            visualizations: The visualization requests to send, or ``None`` to
                rely on a block the seeded request already carries.

        Returns:
            The SAND search payload.

        Raises:
            InvalidSearchInputError: When neither ``visualizations`` nor the
                seeded request supplies a visualization.
        """
        payload = self.compile_request()
        if visualizations is not None:
            payload["visualizations"] = _compile_visualizations(
                list(visualizations), types=self.order_types()
            )
        elif "visualizations" not in payload:
            raise InvalidSearchInputError(
                "A SAND search request needs at least one visualization. "
                "Pass one to execute(...)/preview(...) (e.g. "
                "SearchVisualization.summary()), or use a typed terminal "
                "(summary/table/count/facets) that supplies one for you."
            )
        return payload

    def search_body(
        self,
        visualizations: Sequence[SearchVisualization | Mapping[str, Any] | Any] | None = None,
    ) -> SearchRequest:
        """Build the typed :class:`SearchRequest` for ``execute`` / ``preview``.

        Defaults visualizations to the block :meth:`summary` would send at its
        own default offset and limit, so a bare preview is always meaningful
        and always matches the request it is previewing.

        The default used to be a bare ``SearchVisualization.summary()``,
        which dropped the ``fields`` and ``order`` clauses the caller had set.
        A preview that omits part of the executed request is worse than no
        preview, because the docstring promises the two agree.
        """
        resolved: Sequence[SearchVisualization | Mapping[str, Any] | Any] = (
            visualizations
            if visualizations
            else [self.hit_visualization("summary", start=0, limit=50)]
        )
        payload = self.search_request_payload(resolved)
        return SearchRequest.from_dict(payload)

    def hit_visualization(
        self,
        view: Literal["summary", "table"],
        *,
        start: int,
        limit: int,
    ) -> SearchVisualization:
        """Build the hit visualization for a summary or table execution.

        ``summary``, ``table``, their async twins and the default
        preview each assembled this block themselves, and the preview left out
        the fields and the order it claimed to be showing. One builder means a
        preview cannot drift from the request it previews.

        Args:
            view: Which hit view to request.
            start: Zero-based result offset; SAND takes 1-based on the wire.
            limit: Maximum number of hits to return for this page.

        Returns:
            The visualization request for this search's current clauses.

        Raises:
            InvalidSearchInputError: When ``start`` is negative or ``limit``
                is not positive.
        """
        _check_page_bounds(start, limit)
        factory = SearchVisualization.summary if view == "summary" else SearchVisualization.table
        return factory(
            start=start + 1,  # SAND uses 1-based offsets on the wire.
            limit=limit,
            fields=self.fields,
            order=_order_scoped_to_types(self.order, self.order_types()),
        )

    # ------------------------------------------------------------------
    # Clause resolution shared by every body
    # ------------------------------------------------------------------

    def raw_search_payload(self) -> dict[str, Any]:
        """Return a tagged, independent copy of the seeded request's payload.

        Returns:
            The seeded payload, or an empty dict when nothing was seeded.
        """
        if self.raw_request is None:
            return {}
        if isinstance(self.raw_request, SearchRequest):
            # The generated ``SearchRequest.to_dict`` does not write the
            # ``type`` discriminator of a nested query, filter or selection
            # member, so a request built from model constructors went out
            # with a type-less filter. Tag a copy the same way the fluent
            # clauses are tagged before serializing.
            copied = _copy_model(self.raw_request)
            query = getattr(copied, "query", UNSET)
            if isinstance(query, QUERY_TYPES):
                copied.query = _tag_query_model(query)
            filter_ = getattr(copied, "filter_", UNSET)
            if isinstance(filter_, FILTER_TYPES):
                copied.filter_ = _tag_filter_model(filter_)
            selection = getattr(copied, "selection", UNSET)
            if isinstance(selection, Selection):
                copied.selection = _tag_selection_model(selection)
            return cast(dict[str, Any], copied.to_dict())
        return deepcopy(dict(self.raw_request))

    def raw_payload_value(self, key: str) -> Any:
        """Return a copy of one mapping or list member of the seeded payload.

        Args:
            key: The payload key to read.

        Returns:
            A copy of the member, or ``None`` when it is absent or a scalar.
        """
        payload = self.raw_search_payload()
        value = payload.get(key)
        if isinstance(value, Mapping):
            return deepcopy(dict(value))
        if isinstance(value, list):
            return list(value)
        return None

    def compiled_query(self) -> dict[str, Any] | None:
        """The query to send: the seeded request's clause AND the builder's."""
        return _and_clauses(
            "query", self.raw_payload_value("query"), _coerce_query_payload(self.query)
        )

    def compiled_filter(self, extra: FilterInput | None = None) -> dict[str, Any] | None:
        """The filter to send: the seeded clause AND the builder's AND ``extra``."""
        return _and_clauses(
            "filter",
            self.raw_payload_value("filter"),
            _coerce_filter_payload(self._combined_filter(extra)),
        )

    def _combined_filter(self, extra: FilterInput | None) -> FilterExpr | None:
        combined = self.filter
        if extra is not None:
            combined = _combine_filter(combined, extra)
        return combined

    def resolved_types(self) -> list[str] | Unset:
        """The entity types to send: the seeded types followed by the builder's.

        Returns:
            The types, or ``UNSET`` when neither side names any.
        """
        # The builder's types replaced the seeded ones; they append now.
        raw_types = self.raw_payload_value("types")
        seeded = cast(list[str], raw_types) if isinstance(raw_types, list) else None
        if seeded is None and self.types is None:
            return UNSET
        return list(seeded or []) + list(self.types or ())

    def order_types(self) -> tuple[str, ...] | None:
        """The entity types an order entry should be qualified against.

        This used to read the builder's own types alone, so a search
        scoped through ``from_request({"types": [...]})`` sent an order entry
        with no ``entityType`` and SAND refused the whole search. The scope is
        whatever the executed request will carry, whichever clause supplied it.

        Returns:
            The resolved entity types, or ``None`` when the search names none.
        """
        resolved = self.resolved_types()
        if isinstance(resolved, list):
            return tuple(str(name) for name in resolved)
        return None

    def default_field_entity_name(self) -> str | None:
        """The entity type ``fields()`` applies to when none is named.

        Returns:
            The single resolved type, or ``None`` unless exactly one is set.
        """
        resolved = self.resolved_types()
        if isinstance(resolved, list) and len(resolved) == 1 and isinstance(resolved[0], str):
            return resolved[0]
        return None

    # ------------------------------------------------------------------
    # Graph and path bodies
    # ------------------------------------------------------------------

    def around_graph_body(
        self,
        *,
        vertex_types: str | Sequence[str] | None = None,
        edge_types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        selection: SelectionInput | None = None,
    ) -> GraphRequest:
        """Build the typed :class:`GraphRequest` that ``around_graph`` would send."""
        payload: dict[str, Any] = {"version": 2}
        query_payload = self.compiled_query()
        filter_payload = self.compiled_filter(filters)
        selection_payload = _coerce_selection_payload(
            selection or self.selection
        ) or self.raw_payload_value("selection")
        resolved_vertex_types = _normalize_types(vertex_types) or self.resolved_types()
        resolved_edge_types = _normalize_types(edge_types)
        if not isinstance(resolved_vertex_types, Unset):
            payload["vertexTypes"] = resolved_vertex_types
        if not isinstance(resolved_edge_types, Unset):
            payload["edgeTypes"] = resolved_edge_types
        if query_payload is not None:
            payload["query"] = query_payload
        if filter_payload is not None:
            payload["filter"] = filter_payload
        if selection_payload is not None:
            payload["selection"] = selection_payload
        return GraphRequest.from_dict(payload)

    def edges_body(self) -> QueryRequest:
        """Build the typed :class:`QueryRequest` that ``edges`` would send.

        ``POST /graphs/edges`` accepts types and a query but no filter clause,
        so a builder (or raw-request) filter is rejected rather than dropped.
        """
        if self.compiled_filter() is not None:
            raise InvalidSearchInputError(
                "edges() does not accept a filter: POST /graphs/edges has no filter clause. "
                "Express the restriction as a query (Q.*) or drop the filter."
            )
        payload: dict[str, Any] = {"version": 2}
        resolved_types = self.resolved_types()
        if not isinstance(resolved_types, Unset):
            payload["types"] = resolved_types
        query_payload = self.compiled_query()
        if query_payload is None:
            # SAND answers 400 "query cannot be null or empty" (live-verified);
            # fail locally with the same meaning and a fix.
            raise InvalidSearchInputError(
                "edges() needs a query: POST /graphs/edges rejects an empty query. "
                'Call .text(...)/.query(...) first, e.g. .query(Q.text("*")) for every edge.'
            )
        payload["query"] = query_payload
        return QueryRequest.from_dict(payload)

    def expand_graph_body(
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
    ) -> TraversalRequest:
        """Build the typed :class:`TraversalRequest` for ``expand_graph``."""
        payload: dict[str, Any] = {"version": 3, "depth": depth, "extendedFormat": extended_format}
        query_payload = self.compiled_query()
        vertex_filter_payload = self.compiled_filter(vertex_filter)
        edge_filter_payload = _coerce_filter_payload(edge_filter)
        resolved_vertex_types = _normalize_types(vertex_types) or self.resolved_types()
        resolved_edge_types = _normalize_types(edge_types)
        if not isinstance(resolved_vertex_types, Unset):
            payload["vertexTypes"] = resolved_vertex_types
        if not isinstance(resolved_edge_types, Unset):
            payload["edgeTypes"] = resolved_edge_types
        if query_payload is not None:
            payload["query"] = query_payload
        if vertex_filter_payload is not None:
            payload["vertexFilter"] = vertex_filter_payload
        if edge_filter_payload is not None:
            payload["edgeFilter"] = edge_filter_payload
        if graph_object_ids:
            payload["graphObjectIds"] = [
                _normalize_identifier(identifier).to_dict() for identifier in graph_object_ids
            ]
        if graph_compound_values:
            payload["graphCompoundValues"] = list(graph_compound_values)
        return TraversalRequest.from_dict(payload)

    def paths_from_body(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        types: str | Sequence[str] | None = None,
        filters: FilterInput | None = None,
        next_level: Any | None = None,
    ) -> PathsRequest:
        """Build the typed :class:`PathsRequest` for ``paths_from``."""
        identifier = _normalize_identifier(object_ref)
        payload: dict[str, Any] = {"version": 3, "type": identifier.type_, "id": identifier.id}
        query_payload = self.compiled_query()
        filter_payload = self.compiled_filter(filters)
        resolved_types = _normalize_types(types) or self.resolved_types()
        if not isinstance(resolved_types, Unset):
            payload["types"] = resolved_types
        if query_payload is not None:
            payload["query"] = query_payload
        if filter_payload is not None:
            payload["filter"] = filter_payload
        if next_level is not None:
            payload["nextLevel"] = (
                next_level.to_dict() if hasattr(next_level, "to_dict") else deepcopy(next_level)
            )
        return PathsRequest.from_dict(payload)

    def connect_to_body(
        self,
        other: _SearchClauses | QueryInput,
        *,
        end_types: str | Sequence[str] | None = None,
        end_filters: FilterInput | None = None,
        hops: int = 1,
    ) -> RelatedObjectsRequest:
        """Build the typed :class:`RelatedObjectsRequest` for ``connect_to``.

        ``other`` is the target search's clauses, or a query input naming the
        far end directly.
        """
        start_query = self.compiled_query()
        start_filter = self.compiled_filter()
        start_types = self.resolved_types()

        other_clauses = other if isinstance(other, _SearchClauses) else None
        end_query = (
            _coerce_query_payload(cast(QueryInput, other)) if other_clauses is None else None
        )
        end_filter_payload = _coerce_filter_payload(end_filters)
        if other_clauses is not None:
            # The end filter of a raw target was dropped. Every
            # end clause now comes from the one compile the target itself uses.
            end_query = other_clauses.compiled_query()
            if end_filter_payload is None:
                end_filter_payload = other_clauses.compiled_filter()
            if end_types is None:
                other_types = other_clauses.resolved_types()
                end_types = None if isinstance(other_types, Unset) else other_types

        payload: dict[str, Any] = {"version": 1, "hops": hops}
        resolved_end_types = _normalize_types(end_types)
        if start_query is None and (start_filter is not None or not isinstance(start_types, Unset)):
            start_query = _default_related_query_payload()
        if end_query is None and (
            end_filter_payload is not None or not isinstance(resolved_end_types, Unset)
        ):
            end_query = _default_related_query_payload()
        if not isinstance(start_types, Unset):
            payload["startTypes"] = start_types
        if start_query is not None:
            payload["startQuery"] = start_query
        if start_filter is not None:
            payload["startFilter"] = start_filter
        if not isinstance(resolved_end_types, Unset):
            payload["endTypes"] = resolved_end_types
        if end_query is not None:
            payload["endQuery"] = end_query
        if end_filter_payload is not None:
            payload["endFilter"] = end_filter_payload

        return RelatedObjectsRequest.from_dict(payload)

    def explain_match_body(
        self,
        object_ref: ObjectIdentifier | tuple[str, str] | Any,
        *,
        query: QueryInput | None = None,
        include_field_highlighting: bool | None = None,
        default_child_entity_limit: int | None = None,
        child_entity_highlighting_parameters: Any | None = None,
    ) -> HighlightingRequest:
        """Build the typed :class:`HighlightingRequest` for ``explain_match``."""
        identifier = _normalize_identifier(object_ref)
        payload: dict[str, Any] = {"version": 1, "type": identifier.type_, "id": identifier.id}
        query_payload = _coerce_query_payload(query) if query is not None else self.compiled_query()
        if query_payload is not None:
            payload["query"] = query_payload
        if include_field_highlighting is not None:
            payload["includeFieldHighlighting"] = include_field_highlighting
        if default_child_entity_limit is not None:
            payload["defaultChildEntityLimit"] = default_child_entity_limit
        if child_entity_highlighting_parameters is not None:
            payload["childEntityHighlightingParameters"] = (
                child_entity_highlighting_parameters.to_dict()
                if hasattr(child_entity_highlighting_parameters, "to_dict")
                else deepcopy(child_entity_highlighting_parameters)
            )
        return HighlightingRequest.from_dict(payload)


@dataclass(frozen=True)
class _PatternNode:
    """One end of a graph pattern: a node type and its own clauses."""

    type_name: str
    query: QueryExpr | None = None
    filter: FilterExpr | None = None


def _pattern_node_filter(node: _PatternNode) -> FilterExpr | None:
    query_filter = QueryFilterExpr(query=node.query) if node.query is not None else None
    if query_filter is None:
        return node.filter
    if node.filter is None:
        return query_filter
    return _combine_filter(query_filter, node.filter)


def _single_pattern_object_id(node: _PatternNode) -> ObjectIdentifier | None:
    query = node.query
    if not isinstance(query, IdsQueryExpr):
        return None
    if len(query.object_ids) != 1:
        return None
    identifier = query.object_ids[0]
    if identifier.type_ != node.type_name:
        return None
    return identifier


def _one_hop_paths_body(start_node: _PatternNode, end_node: _PatternNode) -> PathsRequest:
    """Build the typed :class:`PathsRequest` a one-hop pattern sends."""
    payload: dict[str, Any] = {"version": 3}
    start_identifier = _single_pattern_object_id(start_node)
    if start_identifier is not None:
        payload["type"] = start_identifier.type_
        payload["id"] = start_identifier.id
    else:
        payload["types"] = [start_node.type_name]
        if start_node.query is not None:
            payload["query"] = start_node.query.to_payload()
    start_filter = _coerce_filter_payload(start_node.filter)
    if start_filter is not None:
        payload["filter"] = start_filter

    next_level: dict[str, Any] = {"vertexTypes": [end_node.type_name]}
    vertex_filter = _coerce_filter_payload(_pattern_node_filter(end_node))
    if vertex_filter is not None:
        next_level["vertexFilter"] = vertex_filter
    payload["nextLevel"] = next_level
    return PathsRequest.from_dict(payload)

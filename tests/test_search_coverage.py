# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Behavioral coverage for ``sasvi.search`` payload builders, result wrappers,
and async terminals.

Complements ``tests/test_search_service_helpers.py`` by driving the Lucene
pattern algebra, sort/order parsing, facet extraction, the async twins of every
graph/path/summary terminal, and the ``results.py`` wrapper surface (Vertex /
Edge / PathEndpoint / pagination). Everything here is offline: a fake SAND API
records the wire ``body`` and returns real generated response models.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from dataclasses import FrozenInstanceError
from datetime import datetime
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi._generated.sand.models.edge import Edge as GeneratedEdge
from sasvi._generated.sand.models.graph import Graph
from sasvi._generated.sand.models.graph_counts import GraphCounts as GeneratedGraphCounts
from sasvi._generated.sand.models.highlighting import Highlighting
from sasvi._generated.sand.models.object_identifier import ObjectIdentifier
from sasvi._generated.sand.models.path_collection import PathCollection
from sasvi._generated.sand.models.search_response import SearchResponse
from sasvi._generated.sand.models.vertex import Vertex as GeneratedVertex
from sasvi._generated.sand.models.visualization_request_order import VisualizationRequestOrder
from sasvi._generated.sand.models.visualization_request_order_field import (
    VisualizationRequestOrderField,
)
from sasvi.errors import (
    IncompleteListingError,
    InvalidSearchInputError,
    SearchOperationError,
    SearchScopeError,
)
from sasvi.search import (
    Edge,
    F,
    Facets,
    GraphCounts,
    GraphResult,
    HighlightingResult,
    Order,
    OrderEntry,
    OrderExpr,
    PathEndpoint,
    PathResult,
    PathResults,
    Q,
    Search,
    SearchResponseSnapshot,
    Vertex,
)
from sasvi.search._expressions import (
    FilterBooleanExpr,
    IdsQueryExpr,
    QueryFilterExpr,
    TermsFilterExpr,
    TextQueryExpr,
    _resolve_stored_shape_id,
)
from sasvi.search._order import _parse_sort_string
from sasvi.search._request import (
    _pattern_node_filter,
    _PatternNode,
    _SearchClauses,
    _single_pattern_object_id,
)
from sasvi.search.results import SearchHit, SearchResultRef, SearchResults

# ---------------------------------------------------------------------------
# Small fakes
# ---------------------------------------------------------------------------


class _Documents:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def get(self, *, entity_type_name: str, document_id: str) -> str:
        self.calls.append((entity_type_name, document_id))
        return f"{entity_type_name}:{document_id}"


class _Alerts:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get(self, *, alert_id: str) -> str:
        self.calls.append(alert_id)
        return f"alerts:{alert_id}"


_SUMMARY_RESPONSE = {
    "type": "summary",
    "hitCount": 2,
    "results": [
        {
            "id": "alert-1",
            "type": "alerts",
            "label": "Alert 1",
            "fields": [{"fieldName": "status", "value": "OPEN"}],
        },
        {
            "id": "person-1",
            "type": "Person",
            "label": "Alice",
            "fields": [{"fieldName": "status", "value": "ACTIVE"}],
        },
    ],
}
_TABLE_RESPONSE = {
    "type": "table",
    "hitCount": 1,
    "data": [{"id": "person-1", "type": "Person", "label": "Alice", "status": "ACTIVE"}],
}
_HITS_RESPONSE = {"type": "hits", "hitCount": 3}
_FACETS_RESPONSE = {
    "type": "facets",
    "mode": "filter",
    "facets": [{"fieldName": "status", "buckets": [{"label": "OPEN", "hitCount": 5}]}],
}


def _build_search_response(body: Any) -> SearchResponse:
    # The fake sees the wire form, so a body that cannot be JSON-encoded fails here.
    json.dumps(body.to_dict())
    visualizations = body.visualizations.additional_properties
    responses: list[dict[str, Any]] = []
    for request in visualizations.values():
        request_type = request.to_dict()["type"] if hasattr(request, "to_dict") else request["type"]
        responses.append(
            {
                "summary": _SUMMARY_RESPONSE,
                "table": _TABLE_RESPONSE,
                "hits": _HITS_RESPONSE,
                "facets": _FACETS_RESPONSE,
            }[request_type]
        )
    return SearchResponse.from_dict({"visualizations": responses})


class FakeAsyncSandAPI:
    """SAND API double with sync *and* async twins for every terminal."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._client = SimpleNamespace()

    # -- search --
    def search(self, **kwargs: Any) -> SearchResponse:
        self.calls.append(("search", kwargs))
        return _build_search_response(kwargs["body"])

    async def search_async(self, **kwargs: Any) -> SearchResponse:
        self.calls.append(("search_async", kwargs))
        return _build_search_response(kwargs["body"])

    # -- graph_search --
    def graph_search(self, **kwargs: Any) -> Graph:
        self.calls.append(("graph_search", kwargs))
        return Graph.from_dict({"vertices": [], "edges": []})

    async def graph_search_async(self, **kwargs: Any) -> Graph:
        self.calls.append(("graph_search_async", kwargs))
        return Graph.from_dict({"vertices": [], "edges": []})

    # -- graph_traversal --
    def graph_traversal(self, **kwargs: Any) -> Graph:
        self.calls.append(("graph_traversal", kwargs))
        return Graph.from_dict({"vertices": [], "edges": []})

    async def graph_traversal_async(self, **kwargs: Any) -> Graph:
        self.calls.append(("graph_traversal_async", kwargs))
        return Graph.from_dict({"vertices": [], "edges": []})

    # -- paths_search --
    def paths_search(self, **kwargs: Any) -> PathCollection:
        self.calls.append(("paths_search", kwargs))
        return PathCollection.from_dict({"items": [], "count": 0})

    async def paths_search_async(self, **kwargs: Any) -> PathCollection:
        self.calls.append(("paths_search_async", kwargs))
        return PathCollection.from_dict({"items": [], "count": 0})

    # -- related_objects_search --
    def related_objects_search(self, **kwargs: Any) -> PathCollection:
        self.calls.append(("related_objects_search", kwargs))
        return PathCollection.from_dict({"items": [], "count": 0})

    async def related_objects_search_async(self, **kwargs: Any) -> PathCollection:
        self.calls.append(("related_objects_search_async", kwargs))
        return PathCollection.from_dict({"items": [], "count": 0})

    # -- highlight --
    def highlight(self, **kwargs: Any) -> Highlighting:
        self.calls.append(("highlight", kwargs))
        return Highlighting.from_dict({"type": kwargs["body"].type_, "id": kwargs["body"].id})

    async def highlight_async(self, **kwargs: Any) -> Highlighting:
        self.calls.append(("highlight_async", kwargs))
        return Highlighting.from_dict({"type": kwargs["body"].type_, "id": kwargs["body"].id})


def _make_search() -> tuple[Search, FakeAsyncSandAPI]:
    api = FakeAsyncSandAPI()
    return (
        Search(sand_api=api, documents=_Documents(), alerts=_Alerts()),
        api,
    )


# ---------------------------------------------------------------------------
# Lucene pattern-filter algebra (410-563)
# ---------------------------------------------------------------------------


def test_pattern_node_filter_and_object_id() -> None:
    node = _PatternNode(
        type_name="alerts",
        query=TextQueryExpr(text="fraud"),
        filter=TermsFilterExpr(field="status", terms=("OPEN",)),
    )
    # _pattern_node_filter combines query + filter into a QueryFilterExpr AND.
    combined = _pattern_node_filter(node)
    assert isinstance(combined, FilterBooleanExpr)
    # Only a filter -> returns the filter.
    only_filter = _pattern_node_filter(_PatternNode(type_name="alerts", filter=node.filter))
    assert only_filter is node.filter
    # Only a query -> wraps in QueryFilterExpr.
    only_query = _pattern_node_filter(_PatternNode(type_name="alerts", query=node.query))
    assert isinstance(only_query, QueryFilterExpr)
    # Neither -> None.
    assert _pattern_node_filter(_PatternNode(type_name="alerts")) is None

    # _single_pattern_object_id: matching single id resolves; mismatches return None.
    ident = ObjectIdentifier(type_="alerts", id="alert-1")
    id_node = _PatternNode(type_name="alerts", query=IdsQueryExpr(object_ids=(ident,)))
    assert _single_pattern_object_id(id_node) == ident
    text_node = _PatternNode(type_name="alerts", query=TextQueryExpr("x"))
    assert _single_pattern_object_id(text_node) is None
    mismatched = _PatternNode(type_name="cases", query=IdsQueryExpr(object_ids=(ident,)))
    assert _single_pattern_object_id(mismatched) is None
    multi = _PatternNode(
        type_name="alerts",
        query=IdsQueryExpr(object_ids=(ident, ObjectIdentifier(type_="alerts", id="alert-2"))),
    )
    assert _single_pattern_object_id(multi) is None


# ---------------------------------------------------------------------------
# Stored-shape resolution (950-970)
# ---------------------------------------------------------------------------


def test_resolve_stored_shape_id_variants() -> None:
    assert _resolve_stored_shape_id(None, fallback="fb") == "fb"
    assert _resolve_stored_shape_id("shape-1", fallback=None) == "shape-1"
    assert _resolve_stored_shape_id({"id": "map-shape"}, fallback="fb") == "map-shape"
    assert _resolve_stored_shape_id({"other": 1}, fallback="fb") == "fb"
    assert _resolve_stored_shape_id(SimpleNamespace(id="attr-shape"), fallback="fb") == "attr-shape"
    assert _resolve_stored_shape_id(SimpleNamespace(id=123), fallback="fb") == "fb"

    # Wired through F.geo_shape.
    payload = F.geo_shape(stored=SimpleNamespace(id="stored-99")).to_payload()
    assert payload == {"type": "shape", "id": "stored-99"}


# ---------------------------------------------------------------------------
# Sort / Order parsing (1631-1727)
# ---------------------------------------------------------------------------


def test_parse_sort_string_single_and_multi() -> None:
    single = _parse_sort_string("created")
    assert single.to_payload() == {
        "type": "field",
        "fields": [{"name": "created", "direction": "ascending"}],
    }

    multi = _parse_sort_string("status:asc, score:desc")
    assert multi.to_payload() == {
        "type": "field",
        "fields": [
            {"name": "status", "direction": "ascending"},
            {"name": "score", "direction": "descending"},
        ],
    }
    # Blank entries are skipped.
    assert _parse_sort_string("created:desc,,").to_payload()["fields"] == [
        {"name": "created", "direction": "descending"}
    ]

    with pytest.raises(InvalidSearchInputError, match="Empty sort spec"):
        _parse_sort_string("  ,  ")
    with pytest.raises(InvalidSearchInputError, match="Invalid sort direction"):
        _parse_sort_string("created:sideways")


def test_order_factories_and_compose() -> None:
    assert Order.relevance().to_payload() == {"type": "score", "direction": "descending"}
    assert Order.doc(direction="descending").to_payload() == {
        "type": "doc",
        "direction": "descending",
    }
    assert Order.field("name", direction="descending", entity_type="alerts").to_payload() == {
        "type": "field",
        "fields": [{"name": "name", "direction": "descending", "entityType": "alerts"}],
    }

    composed = Order.compose(
        Order.field("status"),
        OrderEntry(name="score", direction="descending"),
    )
    assert composed.to_payload() == {
        "type": "field",
        "fields": [
            {"name": "status", "direction": "ascending"},
            {"name": "score", "direction": "descending"},
        ],
    }
    # to_dict mirrors to_payload for OrderExpr.
    assert composed.to_dict() == composed.to_payload()

    with pytest.raises(InvalidSearchInputError, match="only accepts field-ordered"):
        Order.compose(OrderExpr(type_="score", direction="descending"))
    with pytest.raises(InvalidSearchInputError, match="requires at least one"):
        Order.compose()
    with pytest.raises(InvalidSearchInputError, match="Order.field"):
        Order.compose("not-an-order")  # type: ignore[arg-type]

    # Search.sort accepts the string sugar and compiles it into the request.
    # Scoping to one type qualifies the entry with that type.
    search, api = _make_search()
    search.types("alerts").sort("status:desc").summary(limit=5)
    body = api.calls[-1][1]["body"].to_dict()
    assert body["visualizations"]["summary"]["order"] == {
        "type": "field",
        "fields": [{"name": "status", "direction": "descending", "entityType": "alerts"}],
    }


def test_sort_fields_are_qualified_with_a_single_scoped_type() -> None:
    # SAND resolves an order field against one entity type and rejects
    # the whole request when the entry names none, which is every entry the
    # string shorthand can build. A search scoped to exactly one type has only
    # one possible answer, so it is filled in.
    search, api = _make_search()
    search.types("alerts").sort("score:desc").summary(limit=1)
    fields = api.calls[-1][1]["body"].to_dict()["visualizations"]["summary"]["order"]["fields"]
    assert fields == [{"name": "score", "direction": "descending", "entityType": "alerts"}]

    # An entity type the caller named explicitly is left alone.
    search, api = _make_search()
    search.types("alerts").sort(Order.field("score", entity_type="person")).summary(limit=1)
    fields = api.calls[-1][1]["body"].to_dict()["visualizations"]["summary"]["order"]["fields"]
    assert fields == [{"name": "score", "direction": "ascending", "entityType": "person"}]

    # With two types in scope there is no single answer, so nothing is guessed.
    search, api = _make_search()
    search.types("alerts", "person").sort("score:desc").summary(limit=1)
    fields = api.calls[-1][1]["body"].to_dict()["visualizations"]["summary"]["order"]["fields"]
    assert fields == [{"name": "score", "direction": "descending"}]

    # And a non-field order carries no fields to qualify.
    search, api = _make_search()
    search.types("alerts").sort(Order.relevance()).summary(limit=1)
    order = api.calls[-1][1]["body"].to_dict()["visualizations"]["summary"]["order"]
    assert order == {"type": "score", "direction": "descending"}


QUALIFIED_STATUS_DESC = [{"name": "status", "direction": "descending", "entityType": "alerts"}]


def _generated_status_order() -> VisualizationRequestOrder:
    """The ``status:desc`` sort spelled as the generated request model."""
    return VisualizationRequestOrder(
        type_="field",
        fields=[VisualizationRequestOrderField(name="status", direction="descending")],
    )


def _sort_inputs() -> list[tuple[str, Any]]:
    """Every accepted spelling of the same single-field descending sort."""
    return [
        ("string", "status:desc"),
        ("order-expr", Order.field("status", direction="descending")),
        ("mapping", {"type": "field", "fields": [{"name": "status", "direction": "descending"}]}),
        ("generated-model", _generated_status_order()),
    ]


def _emitted_order(api: FakeAsyncSandAPI, view: str) -> Any:
    """The order payload of the last request this fake recorded."""
    return api.calls[-1][1]["body"].to_dict()["visualizations"][view]["order"]


def test_every_sort_input_form_emits_the_same_qualified_order() -> None:
    # Four spellings of one sort, and two ways to scope the search to a
    # type. Qualification once covered only some of them, so `.sort(VisualizationRequestOrder)`
    # and `from_request({"types": [...]}).sort(...)` still sent an entry with no
    # entityType -- exactly the payload SAND refuses. Equivalent inputs must
    # produce an equivalent request, in both views and both execution modes.
    for label, order_input in _sort_inputs():
        for scope in ("fluent", "from_request"):
            for view in ("summary", "table"):
                search, api = _make_search()
                scoped = (
                    search.types("alerts")
                    if scope == "fluent"
                    else search.from_request({"types": ["alerts"]})
                )
                getattr(scoped.sort(order_input), view)(limit=1)
                assert _emitted_order(api, view)["fields"] == QUALIFIED_STATUS_DESC, (
                    f"{label} via {scope} in {view}"
                )

                search, api = _make_search()
                scoped = (
                    search.types("alerts")
                    if scope == "fluent"
                    else search.from_request({"types": ["alerts"]})
                )
                asyncio.run(getattr(scoped.sort(order_input), f"{view}_async")(limit=1))
                assert _emitted_order(api, view)["fields"] == QUALIFIED_STATUS_DESC, (
                    f"{label} via {scope} in {view}_async"
                )


def test_sort_does_not_alias_caller_owned_input() -> None:
    # The builder stored a caller's mapping (or generated model) by
    # reference, so mutating it after `.sort()` silently changed a search that
    # had already been described. Normalizing at the door makes the builder own
    # its own payload.
    caller_mapping = {"type": "field", "fields": [{"name": "status", "direction": "descending"}]}
    search, api = _make_search()
    scoped = search.types("alerts").sort(caller_mapping)
    caller_mapping["fields"][0]["name"] = "mutated-after-sort"  # type: ignore[index]
    scoped.summary(limit=1)
    assert _emitted_order(api, "summary")["fields"] == QUALIFIED_STATUS_DESC

    caller_model = _generated_status_order()
    search, api = _make_search()
    scoped = search.types("alerts").sort(caller_model)
    caller_model.fields[0].name = "mutated-after-sort"  # type: ignore[index,union-attr]
    scoped.summary(limit=1)
    assert _emitted_order(api, "summary")["fields"] == QUALIFIED_STATUS_DESC


def test_default_preview_body_equals_the_executed_summary_body() -> None:
    # `preview()` documents itself as "the request that summary() would
    # send", but its default visualization was a bare
    # SearchVisualization.summary(), which dropped the fields and order the
    # caller had set. A preview that omits part of the executed request is a
    # broken promise, not a shortcut.
    search, api = _make_search()
    query = search.types("alerts").fields("status").sort("status:desc")

    previewed = query._clauses().search_body().to_dict()
    query.summary()
    executed = api.calls[-1][1]["body"].to_dict()

    assert previewed == executed
    assert previewed["visualizations"]["summary"]["fields"]
    assert previewed["visualizations"]["summary"]["order"]["fields"] == QUALIFIED_STATUS_DESC


def test_request_bodies_build_from_clauses_without_a_client() -> None:
    """W11: the compile from clauses to SAND bodies needs no client.

    ``_SearchClauses`` is built here from values alone, and its bodies are the
    ones a client-backed ``Search`` with the same clauses previews and sends.
    """
    clauses = _SearchClauses(
        query=TextQueryExpr(text="fraud"),
        filter=TermsFilterExpr(field="status", terms=("OPEN",)),
        types=("alerts",),
    )
    assert clauses.search_body().to_dict()["types"] == ["alerts"]
    assert clauses.paths_from_body(("alerts", "a-1")).to_dict()["filter"] == {
        "type": "terms",
        "field": "status",
        "terms": ["OPEN"],
    }

    search, api = _make_search()
    scoped = search.types("alerts").query(Q.text("fraud")).filter(F.term("status", "OPEN"))
    assert scoped._clauses() == clauses

    scoped.summary()
    assert api.calls[-1][1]["body"].to_dict() == clauses.search_body().to_dict()
    scoped.around_graph()
    assert api.calls[-1][1]["body"].to_dict() == clauses.around_graph_body().to_dict()


def test_hashable_search_identity_cannot_be_mutated() -> None:
    # Both objects hash on (entity_type_name, document_id), and both let
    # you assign to them. A reference used as a dict key -- which the search
    # hydration recipe recommends -- became unreachable the moment its id
    # changed: the dict still held the object, and `ref in mapping` said False.
    ref = SearchResultRef(entity_type_name="alerts", document_id="alert-1")
    bucket = {ref: "payload"}
    assert ref in bucket

    with pytest.raises(FrozenInstanceError):
        ref.document_id = "alert-2"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        ref.entity_type_name = "person"  # type: ignore[misc]

    assert ref in bucket
    assert bucket[ref] == "payload"

    # Equality and hashing still ignore the label, as documented.
    labelled = SearchResultRef(entity_type_name="alerts", document_id="alert-1", label="Alert 1")
    assert labelled == ref
    assert hash(labelled) == hash(ref)
    assert labelled in bucket


def test_search_hit_identity_is_read_only_but_projections_are_not() -> None:
    # A SearchHit hashes on the same pair. Its projected data stays
    # writable, because nothing keys on it.
    search, api = _make_search()
    hits = search.types("alerts").summary(limit=5)
    hit = hits.items[0]
    bucket = {hit: "payload"}

    with pytest.raises(AttributeError):
        hit.document_id = "somewhere-else"  # type: ignore[misc]
    with pytest.raises(AttributeError):
        hit.entity_type_name = "person"  # type: ignore[misc]
    assert hit in bucket

    hit.label = "renamed"
    hit.fields = {"status": "closed"}
    assert hit in bucket
    assert bucket[hit] == "payload"

    # to_ref() copies the identity across, so the reference is keyed the same.
    assert hit.to_ref() in {hit.to_ref(): "payload"}


def test_sort_rejects_unknown_input_type() -> None:
    search, _ = _make_search()
    with pytest.raises(InvalidSearchInputError, match="Expected an OrderExpr"):
        search.sort(object())  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Facets extraction (1787-1933)
# ---------------------------------------------------------------------------


def test_facets_wrapper_extracts_buckets_fields_and_types() -> None:
    raw = SimpleNamespace(
        mode="filter",
        facets=[
            {
                "fieldName": "status",
                "buckets": [
                    {"label": "OPEN", "hitCount": 5},
                    {"value": "CLOSED", "count": 2},
                    {"key": None},  # no label -> skipped
                ],
            },
            {"field": "_type", "buckets": [{"type_": "alerts", "hitCount": 3}]},
        ],
    )
    facets = Facets(raw=raw)
    assert facets.mode == "filter"
    assert facets.fields() == ["status", "_type"]
    assert [(b.label, b.count) for b in facets.by_field("status")] == [("OPEN", 5), ("CLOSED", 2)]
    assert facets.by_field("absent") == []
    assert facets.by_type() == {"alerts": 3}
    assert len(facets) == 2
    assert "status(2)" in repr(facets)
    assert facets.to_dict()["status"][0] == {"label": "OPEN", "count": 5}
    # Iteration yields (field, buckets) pairs.
    names = [name for name, _ in facets]
    assert names == ["status", "_type"]
    # FacetBucket carries raw and a compact to_dict.
    bucket = facets.by_field("status")[0]
    assert bucket.to_dict() == {"label": "OPEN", "count": 5}
    assert bucket.raw["hitCount"] == 5


def test_facets_by_type_falls_back_to_hits_per_type() -> None:
    raw = SimpleNamespace(
        mode="global",
        facets=[],
        hits_per_type=[
            {"type_": "alerts", "hit_count": 4},
            {"type_": "cases", "hit_count": 1},
        ],
    )
    facets = Facets(raw=raw)
    assert facets.by_type() == {"alerts": 4, "cases": 1}
    # No facets at all -> empty repr and zero length.
    assert repr(facets) == "Facets(empty)"
    assert len(facets) == 0


def test_facets_nested_older_payload_shape() -> None:
    # Older SAND shape: facet has nested `facets` list carrying buckets under
    # additional_properties.
    raw = SimpleNamespace(
        mode="filter",
        facets=[
            {
                "type": "_type",
                "facets": [
                    {"additional_properties": {"buckets": [{"type_": "alerts", "hitCount": 7}]}}
                ],
            }
        ],
    )
    facets = Facets(raw=raw)
    assert facets.by_type() == {"alerts": 7}


def test_facets_empty_when_raw_has_no_facets_attr() -> None:
    from sasvi._generated.sand.types import UNSET

    facets = Facets(raw=SimpleNamespace(facets=UNSET))
    assert facets.fields() == []
    assert list(facets) == []


# The shape a live SAND tenant returns. Facets are grouped by object type,
# and each group nests ``type``/``terms``/``range`` facets whose fields the generated
# model keeps in additional properties.
_LIVE_FACETS_RESPONSE = {
    "type": "facets",
    "mode": "filter",
    "facets": [
        {
            "objectType": "_all",
            "objectTypeLabel": "_all",
            "userEnteredFilters": [],
            "facets": [
                {
                    "type": "type",
                    "hitCount": 26,
                    "buckets": [
                        {"type": "alerts", "typeLabel": "Alert", "hitCount": 3, "selected": False},
                        {"type": "person", "typeLabel": "Person", "hitCount": 23},
                    ],
                }
            ],
        },
        {
            "objectType": "alerts",
            "objectTypeLabel": "Alert",
            "facets": [
                {
                    "type": "terms",
                    "field": "alert_status_id.label",
                    "fieldLabel": "Status",
                    "hitCount": 3,
                    "buckets": [{"term": "Active", "hitCount": 3}, {"term": None}],
                },
                {
                    "type": "range",
                    "field": "curr_score_val",
                    "ranges": [{"id": "r1", "description": "High", "gte": 80.0, "hitCount": 1}],
                },
            ],
        },
    ],
}


def _assert_live_facets(facets: Facets) -> None:
    assert facets.by_type() == {"alerts": 3, "person": 23}
    assert facets.fields() == ["_type", "alert_status_id.label", "curr_score_val"]
    assert [(b.label, b.count) for b in facets.by_field("alert_status_id.label")] == [("Active", 3)]
    assert facets.to_dict()["curr_score_val"] == [{"label": "High", "count": 1}]
    assert facets.by_field("_type")[0].raw["typeLabel"] == "Alert"


def test_facets_read_live_object_type_groups(monkeypatch: pytest.MonkeyPatch) -> None:
    """Live facets payloads (grouped by object type) yield buckets, sync and async."""
    import sys

    monkeypatch.setattr(sys.modules[__name__], "_FACETS_RESPONSE", _LIVE_FACETS_RESPONSE)
    search, _api = _make_search()
    _assert_live_facets(search.text("John").facets())
    _assert_live_facets(asyncio.run(search.text("John").facets_async(facet_types="alerts")))


# ---------------------------------------------------------------------------
# Async terminals
# ---------------------------------------------------------------------------


def test_summary_and_table_async() -> None:
    search, api = _make_search()

    summary = asyncio.run(search.types("alerts").summary_async(start=0, limit=5))
    assert summary.total == 2
    assert summary.view == "summary"
    assert api.calls[-1][0] == "search_async"

    table = asyncio.run(search.types("Person").table_async(limit=5))
    assert table.total == 1
    assert table.view == "table"


def test_count_and_facets_async() -> None:
    search, api = _make_search()
    assert asyncio.run(search.types("alerts").count_async()) == 3
    facets = asyncio.run(search.types("alerts").facets_async(facet_types="alerts"))
    assert isinstance(facets, Facets)
    assert facets.mode == "filter"
    assert api.calls[-1][0] == "search_async"


def test_execute_async_returns_snapshot() -> None:
    from sasvi.search import SearchVisualization

    search, api = _make_search()
    snapshot = asyncio.run(search.types("alerts").execute_async(SearchVisualization.summary()))
    assert isinstance(snapshot, SearchResponseSnapshot)
    assert api.calls[-1][0] == "search_async"


def test_iter_sync_and_async_walk_all_hits() -> None:
    search, _ = _make_search()
    sync_hits = list(search.types("alerts").iter(page_size=5))
    assert [hit.document_id for hit in sync_hits] == ["alert-1", "person-1"]

    async def _collect() -> list[str]:
        return [hit.document_id async for hit in search.types("alerts").iter_async(page_size=5)]

    assert asyncio.run(_collect()) == ["alert-1", "person-1"]

    async def _collect_table() -> list[str]:
        return [
            hit.document_id
            async for hit in search.types("Person").iter_async(page_size=5, view="table")
        ]

    assert asyncio.run(_collect_table()) == ["person-1"]


def test_graph_terminals_async() -> None:
    search, api = _make_search()
    seeded = search.types("alerts").filter(F.term("status", "OPEN"))

    graph = asyncio.run(seeded.around_graph_async(vertex_types="alerts", edge_types="linked"))
    assert isinstance(graph, GraphResult)
    assert api.calls[-1][0] == "graph_search_async"

    traversal = asyncio.run(
        seeded.expand_graph_async(
            vertex_types="alerts",
            vertex_filter=F.term("status", "OPEN"),
            edge_types="linked",
            depth=2,
            graph_object_ids=[("alerts", "alert-1")],
            graph_compound_values=["c-1"],
        )
    )
    assert isinstance(traversal, GraphResult)
    traversal_call = api.calls[-1]
    assert traversal_call[0] == "graph_traversal_async"
    body = traversal_call[1]["body"].to_dict()
    assert body["depth"] == 2
    assert body["graphObjectIds"] == [{"type": "alerts", "id": "alert-1"}]
    assert body["graphCompoundValues"] == ["c-1"]


def test_expand_graph_asks_for_edges_by_default() -> None:
    """``extendedFormat`` is on unless the caller turns it off, so ``edges`` is filled."""
    for method in (
        Search.expand_graph,
        Search.expand_graph_async,
        Search.expand_graph_preview,
        _SearchClauses.expand_graph_body,
    ):
        assert inspect.signature(method).parameters["extended_format"].default is True

    search, api = _make_search()
    seeded = search.types("alerts").text("seeded")

    assert seeded._clauses().expand_graph_body().to_dict()["extendedFormat"] is True

    seeded.expand_graph()
    assert api.calls[-1][0] == "graph_traversal"
    assert api.calls[-1][1]["body"].to_dict()["extendedFormat"] is True

    asyncio.run(seeded.expand_graph_async())
    assert api.calls[-1][0] == "graph_traversal_async"
    assert api.calls[-1][1]["body"].to_dict()["extendedFormat"] is True

    seeded.expand_graph(extended_format=False)
    assert api.calls[-1][1]["body"].to_dict()["extendedFormat"] is False


def test_paths_and_connect_and_explain_async() -> None:
    search, api = _make_search()
    seeded = search.types("alerts").filter(F.term("status", "OPEN"))

    paths = asyncio.run(seeded.paths_from_async(("alerts", "alert-1"), types="Person", limit=3))
    assert isinstance(paths, PathResults)
    assert api.calls[-1][0] == "paths_search_async"

    other = search._root().types("Person").filter(F.term("risk", "HIGH"))
    connected = asyncio.run(seeded.connect_to_async(other, start=1, limit=4, hops=2))
    assert isinstance(connected, PathResults)
    connect_call = api.calls[-1]
    assert connect_call[0] == "related_objects_search_async"
    connect_body = connect_call[1]["body"].to_dict()
    assert connect_body["hops"] == 2
    assert connect_body["startTypes"] == ["alerts"]
    assert connect_body["endTypes"] == ["Person"]

    highlighting = asyncio.run(
        seeded.explain_match_async(("alerts", "alert-1"), include_field_highlighting=True)
    )
    assert isinstance(highlighting, HighlightingResult)
    assert highlighting.id == "alert-1"
    assert api.calls[-1][0] == "highlight_async"


def test_pattern_find_paths_async_and_count_async() -> None:
    search, api = _make_search()

    one_hop = asyncio.run(
        search
        .pattern()
        .start("alerts")
        .filter(F.term("status", "OPEN"))
        .to("Person")
        .find_paths_async(limit=2)
    )
    assert isinstance(one_hop, PathResults)
    assert api.calls[-1][0] == "paths_search_async"

    multi_hop = search.pattern().start("alerts").query(Q.text("fraud")).within_hops(3).to("Person")
    assert asyncio.run(multi_hop.count_async()) == 0
    assert api.calls[-1][0] == "related_objects_search_async"

    with pytest.raises(SearchScopeError, match="requires both start"):
        asyncio.run(search.pattern().find_paths_async())


def test_pattern_node_scope_async_forwarders() -> None:
    search, api = _make_search()
    scope = search.pattern().start("alerts").filter(F.term("status", "OPEN")).to("Person")
    result = asyncio.run(scope.find_paths_async(limit=2))
    assert isinstance(result, PathResults)
    assert asyncio.run(scope.count_async()) == 0


# ---------------------------------------------------------------------------
# results.py — SearchResultRef / SearchHit
# ---------------------------------------------------------------------------


def _make_hit(entity_type_name: str = "cases", document_id: str = "c-1") -> SearchHit:
    return SearchHit(
        entity_type_name=entity_type_name,
        document_id=document_id,
        label="Case",
        fields={"status": "OPEN", "score": 9},
        raw={"id": document_id, "type": entity_type_name},
        documents=_Documents(),
        alerts=_Alerts(),
    )


def test_search_result_ref_semantics() -> None:
    docs = _Documents()
    alerts = _Alerts()
    ref = SearchResultRef(
        entity_type_name="cases",
        document_id="c-1",
        label="Case",
        _documents=docs,
        _alerts=alerts,
    )
    assert ref.to_dict() == {"entity_type_name": "cases", "document_id": "c-1", "label": "Case"}
    assert "SearchResultRef" in repr(ref)
    # Equality/hash keyed on (type, id) only.
    other = SearchResultRef(entity_type_name="cases", document_id="c-1", label="different")
    assert ref == other
    assert hash(ref) == hash(other)
    assert (ref == "not-a-ref") is False
    # Hydrate a document ref.
    assert ref.hydrate() == "cases:c-1"
    assert docs.calls == [("cases", "c-1")]
    # Hydrate an alerts ref goes through the alerts lookup.
    alert_ref = SearchResultRef(
        entity_type_name="Alerts", document_id="a-1", _documents=docs, _alerts=alerts
    )
    assert alert_ref.hydrate() == "alerts:a-1"
    assert alerts.calls == ["a-1"]
    # Unbound ref raises a typed error.
    with pytest.raises(SearchOperationError, match="not bound"):
        SearchResultRef(entity_type_name="cases", document_id="c-1").hydrate()


def test_search_hit_mapping_and_conversions() -> None:
    hit = _make_hit()
    # Mapping protocol.
    assert hit["status"] == "OPEN"
    assert set(hit) == {"status", "score"}
    assert len(hit) == 2
    assert "status" in hit
    assert "missing" not in hit
    assert "SearchHit" in repr(hit)
    # Identity equality.
    assert hit == _make_hit()
    assert hit != _make_hit(document_id="c-2")
    assert (hit == object()) is False
    assert hash(hit) == hash(_make_hit())
    # Conversions.
    assert hit.to_dict() == {
        "entity_type_name": "cases",
        "document_id": "c-1",
        "label": "Case",
        "fields": {"status": "OPEN", "score": 9},
    }
    assert hit.raw_dict() == {"id": "c-1", "type": "cases"}
    ref = hit.to_ref()
    assert isinstance(ref, SearchResultRef)
    assert ref.document_id == "c-1"
    # hydrate for a document type.
    assert hit.hydrate() == "cases:c-1"
    # hydrate for an alerts type.
    alert_hit = _make_hit(entity_type_name="alerts", document_id="a-1")
    assert alert_hit.hydrate() == "alerts:a-1"


def test_search_results_container_dunders() -> None:
    hits = [_make_hit(document_id="c-1"), _make_hit(document_id="c-2")]
    results = SearchResults(
        items=hits,
        total=2,
        raw=SearchResponse.from_dict({}),
        offset=0,
        limit=5,
    )
    assert len(results) == 2
    assert bool(results) is True
    assert results[1].document_id == "c-2"
    assert list(results) == hits
    assert "SearchResults(returned=2, total=2)" == repr(results)
    assert results.to_dict()["items"][0]["document_id"] == "c-1"
    assert results.raw_dict() == {}
    empty = SearchResults(items=[], total=0, raw=SearchResponse.from_dict({}))
    assert bool(empty) is False
    # limit defaults to len(items) when not supplied.
    assert empty.limit == 0


# ---------------------------------------------------------------------------
# results.py — PathEndpoint / PathResult / PathResults pagination
# ---------------------------------------------------------------------------


def _path_collection(*, count: int | None, start: int, limit: int, n_items: int) -> PathCollection:
    # Seed the row ids from ``start`` so successive pages hold different
    # paths, the way a server that honors the offset behaves. Restarting at 0
    # on every page is what a NON-advancing server looks like, and the repeat
    # guard is supposed to catch exactly that.
    items = [
        {
            "endpoints": [
                {
                    "endpointType": "Extended",
                    "type": "invoice",
                    "id": f"inv-{start + i}",
                    "label": f"Invoice {start + i}",
                },
                {
                    "endpointType": "Edge",
                    "type": "linked",
                    "id": f"e-{start + i}",
                    "label": "Linked",
                    "subtype": "inv_to_person",
                    "validFrom": "2026-01-01",
                    "typeLabel": "Linked",
                    "endpoints": [{"id": f"inv-{start + i}"}, {"id": f"person-{start + i}"}],
                },
                {"endpointType": "Extended", "type": "Person", "id": f"person-{start + i}"},
            ]
        }
        for i in range(n_items)
    ]
    payload: dict[str, Any] = {"start": start, "limit": limit, "items": items}
    if count is not None:
        payload["count"] = count
    return PathCollection.from_dict(payload)


def test_path_endpoint_properties_and_repr() -> None:
    from sasvi.search._responses import _normalize_path_collection

    paths = _normalize_path_collection(_path_collection(count=1, start=0, limit=5, n_items=1))
    path = paths[0]
    assert isinstance(path, PathResult)
    assert len(path) == 3
    vertex = path[0]
    assert vertex.endpoint_type == "Extended"
    assert vertex.type == "invoice"
    assert vertex.id == "inv-0"
    assert vertex.label == "Invoice 0"
    assert vertex.is_edge is False
    assert vertex.connected_endpoints == []  # vertices have no connected endpoints
    assert "PathVertex" in repr(vertex)

    edge = path.edges[0]
    assert edge.is_edge is True
    assert edge.subtype == "inv_to_person"
    assert edge.type_label == "Linked"
    # A path endpoint's validity is a datetime, as it is on Vertex and Edge.
    assert edge.valid_from == datetime(2026, 1, 1)
    assert edge.valid_to is None
    assert edge.connected_endpoints == [{"id": "inv-0"}, {"id": "person-0"}]
    assert "PathEdge" in repr(edge)
    assert edge.to_dict()["label"] == "Linked"

    # head/tail select the first/last vertex.
    assert path.head is not None and path.head.id == "inv-0"
    assert path.tail is not None and path.tail.id == "person-0"
    assert [v.id for v in path.vertices] == ["inv-0", "person-0"]
    assert list(iter(path))[0] is vertex
    assert "Path(" in repr(path)

    # A vertex with no id/label falls back in repr.
    bare = PathEndpoint({"endpointType": "Extended", "type": "thing"})
    assert repr(bare) == "PathVertex(type='thing', id='?')"
    labelled = PathEndpoint({"endpointType": "Extended", "type": "thing", "id": "x", "label": "Y"})
    assert "label='Y'" in repr(labelled)


def test_path_result_head_tail_empty() -> None:
    empty_path = PathResult(endpoints=[], raw={"endpoints": []})
    assert empty_path.head is None
    assert empty_path.tail is None
    assert empty_path.vertices == []
    assert empty_path.edges == []


class _PathPager:
    """Fetcher stub serving successive PathResults pages."""

    def __init__(self, pages: list[PathResults]) -> None:
        self.pages = pages
        self.calls: list[int] = []

    def next_sync(self, *, start: int) -> PathResults | None:
        self.calls.append(start)
        return self.pages.pop(0) if self.pages else None

    async def next_async(self, *, start: int) -> PathResults | None:
        self.calls.append(start)
        return self.pages.pop(0) if self.pages else None


def _paths(
    *,
    count: int | None,
    start: int,
    limit: int,
    n_items: int,
    pager: _PathPager | None = None,
) -> PathResults:
    from sasvi.search._responses import _normalize_path_collection

    return _normalize_path_collection(
        _path_collection(count=count, start=start, limit=limit, n_items=n_items),
        next_fetcher=pager.next_sync if pager else None,
        anext_fetcher=pager.next_async if pager else None,
    )


def test_path_results_has_next_branches() -> None:
    # No items -> no next.
    assert _paths(count=10, start=0, limit=5, n_items=0).has_next is False
    # limit None -> no next.
    empty_limit = PathResults(
        items=[], count=10, start=0, limit=None, raw=PathCollection.from_dict({})
    )
    assert empty_limit.has_next is False
    # Reading the last row the server reported -> final page.
    assert _paths(count=5, start=3, limit=5, n_items=2).has_next is False
    # Full page below count -> more available.
    assert _paths(count=100, start=0, limit=2, n_items=2).has_next is True
    # A SHORT page below the reported count is NOT the end. This
    # assertion used to read `is False` under the comment "heuristic stop",
    # which pinned the truncation: the server said 100 rows exist, two had been
    # seen, and the walk stopped. A reported total decides, and a short page
    # does not override it.
    assert _paths(count=100, start=0, limit=5, n_items=2).has_next is True
    # With no reported count there is nothing to follow, so the full-page
    # heuristic is all that is left.
    assert _paths(count=None, start=0, limit=5, n_items=2).has_next is False
    assert _paths(count=None, start=0, limit=2, n_items=2).has_next is True


def test_path_results_follow_the_server_total_past_a_short_page() -> None:
    # The server said three paths exist and sent one. has_next used to
    # answer False, so iter_all yielded that one path and the other two were
    # lost with no error and no warning -- the caller had a list that looked
    # complete. This is the same rule tests/test_paginate.py already pins for
    # the shared paginator.
    tail = _paths(count=3, start=1, limit=2, n_items=2)
    pager = _PathPager(pages=[tail])
    head = _paths(count=3, start=0, limit=2, n_items=1, pager=pager)

    assert head.has_next is True
    assert len(list(head.iter_all())) == 3
    # And the next request resumes at the row after the one actually
    # read, not at start + limit. Advancing by the requested limit skipped the
    # gap a short page leaves behind.
    assert pager.calls == [1]


def test_path_results_raise_when_the_server_re_serves_a_page() -> None:
    # iter_all had no page cap and no repeat detection, so a server that
    # ignored `start` yielded the same page forever. Its SearchResults twin
    # already carried both guards.
    class _StuckPager(_PathPager):
        """A server that ignores ``start`` and re-serves the first page."""

        def __init__(self) -> None:
            super().__init__(pages=[])

        def next_sync(self, *, start: int) -> PathResults:
            self.calls.append(start)
            page = _paths(count=100, start=0, limit=2, n_items=2)
            page._next_fetcher = self.next_sync
            page._anext_fetcher = self.next_async
            return page

        async def next_async(self, *, start: int) -> PathResults:
            return self.next_sync(start=start)

    pager = _StuckPager()
    head = _paths(count=100, start=0, limit=2, n_items=2, pager=pager)

    with pytest.raises(IncompleteListingError) as excinfo:
        list(head.iter_all())
    assert excinfo.value.reason == "repeated_page"
    assert excinfo.value.label == "Path"
    # Bounded: the first page, then the repeat that proved it.
    assert len(pager.calls) == 1

    pager = _StuckPager()
    head = _paths(count=100, start=0, limit=2, n_items=2, pager=pager)

    async def _drain() -> list[PathResult]:
        return [item async for item in head.iter_all_async()]

    with pytest.raises(IncompleteListingError) as async_excinfo:
        asyncio.run(_drain())
    assert async_excinfo.value.reason == "repeated_page"


def test_path_results_sync_pagination_iter_all() -> None:
    tail = _paths(count=4, start=2, limit=2, n_items=2)
    pager = _PathPager(pages=[tail])
    first = _paths(count=4, start=0, limit=2, n_items=2, pager=pager)

    second = first.next_page()
    assert second is not None
    assert pager.calls == [2]
    # No fetcher on the tail page -> stops.
    assert second.next_page() is None

    # iter_all walks both pages.
    pager2 = _PathPager(pages=[_paths(count=4, start=2, limit=2, n_items=2)])
    head = _paths(count=4, start=0, limit=2, n_items=2, pager=pager2)
    all_paths = list(head.iter_all())
    assert len(all_paths) == 4

    # next_page returns None when there is no fetcher.
    no_fetcher = _paths(count=100, start=0, limit=2, n_items=2)
    assert no_fetcher.next_page() is None


def test_path_results_async_pagination_iter_all() -> None:
    pager = _PathPager(pages=[_paths(count=4, start=2, limit=2, n_items=2)])
    first = _paths(count=4, start=0, limit=2, n_items=2, pager=pager)

    async def _collect() -> list[PathResult]:
        return [p async for p in first.iter_all_async()]

    assert len(asyncio.run(_collect())) == 4

    # next_page_async returns None without a fetcher.
    no_fetcher = _paths(count=100, start=0, limit=2, n_items=2)
    assert asyncio.run(no_fetcher.next_page_async()) is None


# ---------------------------------------------------------------------------
# results.py — Vertex / Edge / GraphCounts / GraphResult / Highlighting
# ---------------------------------------------------------------------------


def test_vertex_wrapper_full_field_surface() -> None:
    raw = GeneratedVertex.from_dict({
        "id": "v1",
        "type": "alerts",
        "typeLabel": "Alerts",
        "label": "A",
        "compoundValues": ["c1"],
        "attachmentsCount": 2,
        "adjacent": 4,
        "degree": 5,
        "fields": [{"fieldName": "x", "value": "y"}],
        "validFrom": "2026-01-01",
        "validTo": "2026-02-01",
        "selected": True,
    })
    vertex = Vertex(raw)
    assert vertex.id == "v1"
    assert vertex.type_name == "alerts"
    assert vertex.type_label == "Alerts"
    assert vertex.label == "A"
    assert vertex.compound_values == ["c1"]
    assert vertex.attachments_count == 2
    assert vertex.adjacent == 4
    assert vertex.degree == 5
    assert len(vertex.fields) == 1
    assert vertex.valid_from is not None
    assert vertex.valid_to is not None
    assert vertex.selected is True
    assert vertex.adjacent_by_type is None
    assert vertex.degree_by_type is None
    assert vertex.to_dict()["id"] == "v1"
    # Equality/hash on (type, id).
    assert vertex == Vertex(raw)
    assert hash(vertex) == hash(Vertex(raw))
    assert (vertex == object()) is False

    # A sparse vertex surfaces None / empty defaults.
    bare = Vertex(GeneratedVertex.from_dict({"id": "v2"}))
    assert bare.label is None
    assert bare.compound_values == []
    assert bare.fields == []


def test_edge_wrapper_full_field_surface() -> None:
    raw = GeneratedEdge.from_dict({
        "id": "e1",
        "type": "linked",
        "subtype": "a_b",
        "label": "L",
        "compoundValues": ["z"],
        "endpoints": [{"id": "v1"}],
        "fields": [{"fieldName": "k", "value": "val"}],
        "validFrom": "2026-01-01",
        "validTo": "2026-02-01",
    })
    edge = Edge(raw)
    assert edge.id == "e1"
    assert edge.type_name == "linked"
    assert edge.subtype == "a_b"
    assert edge.label == "L"
    assert edge.compound_values == ["z"]
    assert len(edge.endpoints) == 1
    assert len(edge.fields) == 1
    assert edge.valid_from is not None
    assert edge.valid_to is not None
    assert edge.style is None
    assert edge.to_dict()["id"] == "e1"
    assert "Edge(id='e1'" in repr(edge)
    assert edge == Edge(raw)
    assert hash(edge) == hash(Edge(raw))
    assert (edge == object()) is False

    # Sparse edge repr falls back through subtype/type/label.
    bare = Edge(GeneratedEdge.from_dict({"id": "e2", "subtype": "sub"}))
    assert "label='sub'" in repr(bare)
    assert bare.compound_values == []
    assert bare.endpoints == []


def test_graph_counts_and_graph_result_wrappers() -> None:
    counts = GraphCounts(GeneratedGraphCounts.from_dict({"vertices": 3, "edges": 2}))
    assert counts.vertices == 3
    assert counts.edges == 2
    assert counts.to_dict() == {"vertices": 3, "edges": 2}
    assert "GraphCounts(vertices=3, edges=2)" == repr(counts)

    raw_graph = Graph.from_dict({
        "version": 2,
        "counts": {"vertices": 1, "edges": 0},
        "vertices": [{"id": "v1", "type": "alerts"}],
        "edges": [],
        "expansionLimit": 2000,
        "expansionLimitExceeded": [{"type": "alerts", "id": "over-1"}],
    })
    graph = GraphResult(raw_graph)
    assert graph.version == 2
    assert graph.expansion_limit == 2000
    assert len(graph.expansion_limit_exceeded) == 1
    assert graph.counts is not None and graph.counts.vertices == 1
    # counts caching returns the same wrapper.
    assert graph.counts is graph.counts
    assert graph.edges == []
    assert graph.to_dict()["version"] == 2
    assert "GraphResult(vertices=1, edges=0)" == repr(graph)

    # A graph without counts surfaces None.
    no_counts = GraphResult(Graph.from_dict({"vertices": [], "edges": []}))
    assert no_counts.counts is None


def test_highlighting_result_wrapper_surface() -> None:
    raw = Highlighting.from_dict({
        "version": 1,
        "id": "alert-1",
        "type": "alerts",
        "includeFieldHighlighting": True,
        "defaultChildEntityLimit": 5,
        "fieldHighlighting": {"name": ["<em>A</em>"]},
        "errors": [],
    })
    result = HighlightingResult(raw)
    assert result.version == 1
    assert result.id == "alert-1"
    assert result.type_name == "alerts"
    assert result.include_field_highlighting is True
    assert result.default_child_entity_limit == 5
    assert result.field_highlighting is not None
    assert result.child_entity_highlighting is None
    assert result.masked_fields is None
    assert result.errors == []
    assert result.query is None
    assert result.to_dict()["id"] == "alert-1"
    assert "HighlightingResult(type='alerts', id='alert-1')" == repr(result)


def test_search_response_snapshot_visualizations_and_repr() -> None:
    raw = SearchResponse.from_dict({
        "version": 3,
        "types": ["alerts"],
        "visualizations": [_SUMMARY_RESPONSE, _HITS_RESPONSE],
    })
    snapshot = SearchResponseSnapshot(raw)
    assert snapshot.version == 3
    assert snapshot.types == ["alerts"]
    assert snapshot.query is None
    viz = snapshot.visualizations
    assert set(viz) == {"summary", "hits"}
    # Caching returns the same dict.
    assert snapshot.visualizations is snapshot.visualizations
    assert snapshot.to_dict()["version"] == 3
    text = repr(snapshot)
    assert "types=['alerts']" in text
    assert "Unset" not in text

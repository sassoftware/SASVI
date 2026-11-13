# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the SAND network terminals: centrality, edges, vertex."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from sasvi._generated.sand.models.centrality_metrics_collection import CentralityMetricsCollection
from sasvi._generated.sand.models.centrality_network import CentralityNetwork
from sasvi._generated.sand.models.edge_collection import EdgeCollection
from sasvi._generated.sand.models.error_2 import Error2 as SandError2
from sasvi._generated.sand.models.query_request import QueryRequest
from sasvi._generated.sand.models.vertex import Vertex as GeneratedVertex
from sasvi.errors import IncompleteListingError, InvalidSearchInputError, SearchOperationError
from sasvi.search import CentralityEdgeInput, CentralityMetrics, Edge, F, Q, Search, Vertex


class _StubClient:
    _base_url = "https://example.test/svi-sand"


class FakeNetworkSandAPI:
    def __init__(self, *, edge_pages: list[list[dict[str, Any]]] | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._client = _StubClient()
        self.edge_pages = edge_pages or [[{"id": "e1", "type": "knows"}]]

    def _centrality(self, name: str, kwargs: dict[str, Any]) -> CentralityMetricsCollection:
        self.calls.append((name, kwargs))
        body = kwargs["body"]
        assert isinstance(body, CentralityNetwork)
        vertices = sorted(
            {edge.source for edge in body.edges} | {edge.target for edge in body.edges}
        )
        return CentralityMetricsCollection.from_dict({
            "items": [
                {"id": vertex, "degree": float(index + 1), "between": 0.5}
                for index, vertex in enumerate(vertices)
            ],
            "count": len(vertices),
        })

    def centrality(self, **kwargs: Any) -> CentralityMetricsCollection:
        return self._centrality("centrality", kwargs)

    async def centrality_async(self, **kwargs: Any) -> CentralityMetricsCollection:
        return self._centrality("centrality_async", kwargs)

    def _edges(self, name: str, kwargs: dict[str, Any]) -> EdgeCollection | SandError2:
        self.calls.append((name, kwargs))
        assert isinstance(kwargs["body"], QueryRequest)
        if kwargs["body"].to_dict().get("types") == ["broken"]:
            return SandError2(http_status_code=500, message="boom")
        start, limit = kwargs["start"], kwargs["limit"]
        page_index = start // limit if limit else 0
        items = self.edge_pages[page_index] if page_index < len(self.edge_pages) else []
        return EdgeCollection.from_dict({"items": items, "count": len(items)})

    def get_edges(self, **kwargs: Any) -> EdgeCollection | SandError2:
        return self._edges("get_edges", kwargs)

    async def get_edges_async(self, **kwargs: Any) -> EdgeCollection | SandError2:
        return self._edges("get_edges_async", kwargs)

    def _vertex(self, name: str, kwargs: dict[str, Any]) -> GeneratedVertex | SandError2:
        self.calls.append((name, kwargs))
        if kwargs["identifier"] == "missing":
            return SandError2(http_status_code=404, message="not indexed")
        return GeneratedVertex.from_dict({
            "id": kwargs["identifier"],
            "type": kwargs["type_"],
            "label": "Alice",
            "degree": 3,
        })

    def get_vertex(self, **kwargs: Any) -> GeneratedVertex | SandError2:
        return self._vertex("get_vertex", kwargs)

    async def get_vertex_async(self, **kwargs: Any) -> GeneratedVertex | SandError2:
        return self._vertex("get_vertex_async", kwargs)


def _search(**kwargs: Any) -> tuple[Search, FakeNetworkSandAPI]:
    api = FakeNetworkSandAPI(**kwargs)
    return Search(sand_api=api, documents=None, alerts=None), api  # type: ignore[arg-type]


# --- centrality ---------------------------------------------------------------


def test_centrality_builds_network_and_wraps_metrics() -> None:
    search, api = _search()

    metrics = search.centrality(
        edges=[
            CentralityEdgeInput(id="e1", source="a", target="b"),
            ("e2", "b", "c"),
            {"id": "e3", "source": "c", "target": "a"},
        ]
    )

    (call,) = api.calls
    assert call[0] == "centrality"
    assert call[1]["body"].to_dict() == {
        "version": 1,
        "edges": [
            {"version": 1, "id": "e1", "source": "a", "target": "b"},
            {"version": 1, "id": "e2", "source": "b", "target": "c"},
            {"version": 1, "id": "e3", "source": "c", "target": "a"},
        ],
    }
    assert [row.id for row in metrics] == ["a", "b", "c"]
    first = metrics[0]
    assert isinstance(first, CentralityMetrics)
    assert first.degree == 1.0
    assert first.between == 0.5
    assert first.eigen is None
    assert first.to_dict() == {
        "id": "a",
        "degree": 1.0,
        "eigen": None,
        "close": None,
        "between": 0.5,
        "influence1": None,
        "influence2": None,
    }
    assert first == CentralityMetrics(first.raw)
    assert first != "a"
    assert hash(first) == hash("a")
    assert "degree=1.0" in repr(first)


def test_centrality_rejects_empty_or_malformed_edges() -> None:
    search, api = _search()
    with pytest.raises(InvalidSearchInputError, match="at least one edge"):
        search.centrality(edges=[])
    with pytest.raises(InvalidSearchInputError, match="Expected CentralityEdgeInput"):
        search.centrality(edges=["e1"])  # type: ignore[list-item]
    with pytest.raises(InvalidSearchInputError, match="non-empty string"):
        search.centrality(edges=[("e1", "", "b")])
    with pytest.raises(InvalidSearchInputError, match="non-empty string"):
        CentralityEdgeInput.coerce({"id": "e1", "source": "a"})
    assert api.calls == []
    edge = CentralityEdgeInput(id="e1", source="a", target="b")
    assert CentralityEdgeInput.coerce(edge) is edge
    assert edge.to_dict() == {"id": "e1", "source": "a", "target": "b"}
    assert edge.raw_dict() == {"version": 1, "id": "e1", "source": "a", "target": "b"}


def test_centrality_preview_and_async() -> None:
    search, api = _search()

    preview = search.centrality_preview(edges=[("e1", "a", "b")])
    assert preview.method == "POST"
    assert preview.url == "https://example.test/svi-sand/centrality"
    assert isinstance(preview.body_model, CentralityNetwork)
    assert preview.body_dict == {
        "version": 1,
        "edges": [{"version": 1, "id": "e1", "source": "a", "target": "b"}],
    }
    assert api.calls == []

    metrics = asyncio.run(search.centrality_async(edges=[("e1", "a", "b")]))
    assert [row.id for row in metrics] == ["a", "b"]
    assert api.calls[0][0] == "centrality_async"


# --- edges --------------------------------------------------------------------


def test_edges_sends_types_and_query_and_wraps_edges() -> None:
    search, api = _search()

    edges = search.types("person").query(Q.text("alice")).edges(start=0, limit=5)

    (call,) = api.calls
    assert call[0] == "get_edges"
    assert call[1]["start"] == 0
    assert call[1]["limit"] == 5
    assert call[1]["body"].to_dict() == {
        "version": 2,
        "types": ["person"],
        "query": {"type": "text", "language": "lucene", "text": "alice"},
    }
    assert isinstance(edges[0], Edge)
    assert edges[0].id == "e1"
    assert edges[0].type_name == "knows"

    bare = search.query(Q.text("*")).edges()
    assert api.calls[-1][1]["body"].to_dict() == {
        "version": 2,
        "query": {"type": "text", "language": "lucene", "text": "*"},
    }

    raw = search.from_request({"version": 3, "types": ["case"], "query": {"type": "text"}})
    raw.edges()
    assert api.calls[-1][1]["body"].to_dict()["types"] == ["case"]
    assert api.calls[-1][1]["body"].to_dict()["query"] == {"type": "text"}
    assert len(bare) == 1


def test_edges_requires_a_query() -> None:
    """SAND rejects an empty query (live-verified); fail locally with a fix."""
    search, api = _search()
    with pytest.raises(InvalidSearchInputError, match="needs a query"):
        search.types("person").edges()
    with pytest.raises(InvalidSearchInputError, match="needs a query"):
        search.edges_preview()
    with pytest.raises(InvalidSearchInputError, match="needs a query"):
        search.types("person").edges_all(batch_size=2)
    assert api.calls == []


def test_edges_rejects_filters_explicitly() -> None:
    search, api = _search()
    with pytest.raises(InvalidSearchInputError, match="no filter clause"):
        search.filter(F.term("status", "OPEN")).edges()
    with pytest.raises(InvalidSearchInputError, match="no filter clause"):
        search.from_request({"version": 3, "filter": {"type": "type", "types": ["x"]}}).edges()
    with pytest.raises(InvalidSearchInputError, match="no filter clause"):
        search.filter(F.term("status", "OPEN")).edges_preview()
    assert api.calls == []


def test_edges_preview_and_error_mapping() -> None:
    search, api = _search()
    preview = search.types("person").query(Q.text("*")).edges_preview(start=2, limit=3)
    assert preview.method == "POST"
    assert preview.url == "https://example.test/svi-sand/graphs/edges?start=2&limit=3"
    assert isinstance(preview.body_model, QueryRequest)
    assert preview.body_dict == {
        "version": 2,
        "types": ["person"],
        "query": {"type": "text", "language": "lucene", "text": "*"},
    }
    assert api.calls == []

    with pytest.raises(SearchOperationError, match="boom"):
        search.types("broken").query(Q.text("*")).edges()


def test_edges_all_paginates_with_progress_guard(caplog: pytest.LogCaptureFixture) -> None:
    pages = [
        [{"id": "e1", "type": "knows"}, {"id": "e2", "type": "knows"}],
        [{"id": "e3", "type": "knows"}],
    ]
    search, api = _search(edge_pages=pages)

    edges = search.types("person").query(Q.text("*")).edges_all(batch_size=2)

    assert [edge.id for edge in edges] == ["e1", "e2", "e3"]
    assert [(call[1]["start"], call[1]["limit"]) for call in api.calls] == [(0, 2), (2, 2)]
    assert [edge.id for edge in search.query(Q.text("*")).edges_all(batch_size=2, max_items=1)] == [
        "e1"
    ]
    with pytest.raises(InvalidSearchInputError, match="batch_size"):
        search.query(Q.text("*")).edges_all(batch_size=0)

    # A server re-serving the same full page is detected, not
    # looped, and the caller is told rather than handed a short list.
    stuck, _api = _search(edge_pages=[pages[0], pages[0], pages[0]])
    with pytest.raises(IncompleteListingError) as raised:
        stuck.query(Q.text("*")).edges_all(batch_size=2)
    assert raised.value.reason == "repeated_page"
    assert "edges" in raised.value.label


def test_edges_async_twins() -> None:
    pages = [[{"id": "e1", "type": "knows"}, {"id": "e2", "type": "knows"}], [{"id": "e3"}]]
    search, api = _search(edge_pages=pages)

    async def run() -> None:
        page = await search.types("person").query(Q.text("*")).edges_async(limit=2)
        assert [edge.id for edge in page] == ["e1", "e2"]
        everything = await search.types("person").query(Q.text("*")).edges_all_async(batch_size=2)
        assert [edge.id for edge in everything] == ["e1", "e2", "e3"]
        with pytest.raises(InvalidSearchInputError, match="batch_size"):
            await search.edges_all_async(batch_size=0)
        with pytest.raises(InvalidSearchInputError, match="no filter clause"):
            await search.filter(F.term("a", "b")).edges_async()

    asyncio.run(run())
    assert {name for name, _ in api.calls} == {"get_edges_async"}


# --- vertex -------------------------------------------------------------------


def test_vertex_wraps_result_and_returns_none_on_404() -> None:
    search, api = _search()

    vertex = search.vertex(type_name="person", identifier="p-1")

    assert api.calls == [
        (
            "get_vertex",
            {
                "type_": "person",
                "identifier": "p-1",
                "expansion_limit": 2000,
                "metrics_limit": 5000,
                "metrics_aggregation_limit": -1,
            },
        )
    ]
    assert isinstance(vertex, Vertex)
    assert vertex.id == "p-1"
    assert vertex.type_name == "person"
    assert vertex.label == "Alice"
    assert vertex.degree == 3

    assert search.vertex(type_name="person", identifier="missing") is None
    search.vertex(type_name="person", identifier="p-1", expansion_limit=10, metrics_limit=20)
    assert api.calls[-1][1]["expansion_limit"] == 10
    assert api.calls[-1][1]["metrics_limit"] == 20


def test_vertex_preview_and_async() -> None:
    search, api = _search()

    preview = search.vertex_preview(type_name="person", identifier="p 1", metrics_limit=7)
    assert preview.method == "GET"
    assert preview.url == (
        "https://example.test/svi-sand/vertices/person/p%201"
        "?expansionLimit=2000&metricsLimit=7&metricsAggregationLimit=-1"
    )
    assert preview.body_dict is None
    assert api.calls == []

    async def run() -> None:
        vertex = await search.vertex_async(type_name="person", identifier="p-1")
        assert vertex is not None and vertex.label == "Alice"
        assert await search.vertex_async(type_name="person", identifier="missing") is None

    asyncio.run(run())
    assert [name for name, _ in api.calls] == ["get_vertex_async", "get_vertex_async"]

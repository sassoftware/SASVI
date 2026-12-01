# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime
from types import SimpleNamespace
from typing import Any, cast

import pytest

from sasvi._generated.sand.models.filter_type_and import FilterTypeAnd
from sasvi._generated.sand.models.filter_type_not import FilterTypeNot
from sasvi._generated.sand.models.filter_type_query import FilterTypeQuery
from sasvi._generated.sand.models.filter_type_terms import FilterTypeTerms
from sasvi._generated.sand.models.object_identifier import ObjectIdentifier
from sasvi._generated.sand.models.object_type_fields import ObjectTypeFields
from sasvi._generated.sand.models.path_collection import PathCollection
from sasvi._generated.sand.models.query_type_and import QueryTypeAnd
from sasvi._generated.sand.models.query_type_object import QueryTypeObject
from sasvi._generated.sand.models.query_type_or import QueryTypeOr
from sasvi._generated.sand.models.query_type_text import QueryTypeText
from sasvi._generated.sand.models.search_request import SearchRequest
from sasvi._generated.sand.models.search_response import SearchResponse
from sasvi._generated.sand.models.selection import Selection
from sasvi._generated.sand.models.selection_query_and_object_references import (
    SelectionQueryAndObjectReferences,
)
from sasvi._generated.sand.models.visualization_request_order import VisualizationRequestOrder
from sasvi._generated.sand.models.visualization_response_type_facets import (
    VisualizationResponseTypeFacets,
)
from sasvi._generated.sand.models.visualization_response_type_summary import (
    VisualizationResponseTypeSummary,
)
from sasvi._generated.sand.models.visualization_response_type_table import (
    VisualizationResponseTypeTable,
)
from sasvi.errors import IncompleteListingError, SearchOperationError, SearchScopeError
from sasvi.search import (
    F,
    FieldExpr,
    FilterBooleanExpr,
    GeoNamespace,
    PathEndpoint,
    PathResults,
    PatternNodeScope,
    Q,
    QueryBooleanExpr,
    RawFilterExpr,
    RawQueryExpr,
    Search,
    SearchResponseSnapshot,
    SearchResults,
    SearchVisualization,
    SelectionSpec,
    TermsFilterExpr,
    TextQueryExpr,
    TypeFilterExpr,
)
from sasvi.search._expressions import (
    _coerce_filter_expr,
    _coerce_query_expr,
    _combine_filter,
    _combine_query,
    _lucene_escape,
)
from sasvi.search._request import (
    _coerce_visualization_request_payload,
    _compile_visualizations,
)
from sasvi.search._responses import (
    _expected_visualization_name,
    _extract_visualization,
    _normalize_path_collection,
    _normalize_search_results,
    _normalize_summary_hits,
    _normalize_table_hits,
    _summary_fields,
    _table_fields,
)
from sasvi.search._wire import (
    _apply_discriminator,
    _deepcopy_to_dict,
    _tag_filter_model,
    _tag_query_model,
    _tag_selection_model,
)
from tests.test_capabilities import FakeAlertsCapability, FakeDocumentsCapability, FakeSandAPI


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


class _VisualizationStub:
    def to_dict(self) -> dict[str, Any]:
        return {"type": "summary", "limit": 5}


class _ToDictStub:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def to_dict(self) -> dict[str, Any]:
        return dict(self._payload)


def test_search_generated_model_tagging_and_deepcopy_cover_discriminators() -> None:
    query = QueryTypeAnd(
        queries=[
            QueryTypeText(language="lucene", text="fraud"),
            QueryTypeOr(
                queries=[
                    QueryTypeText(language="lucene", text="ring"),
                    QueryTypeObject(object_ids=[ObjectIdentifier(type_="alerts", id="alert-1")]),
                ]
            ),
        ]
    )
    tagged_query = _tag_query_model(query).to_dict()
    assert tagged_query["type"] == "and"
    assert tagged_query["queries"][0]["type"] == "text"
    assert tagged_query["queries"][1]["type"] == "or"
    assert tagged_query["queries"][1]["queries"][1]["type"] == "object"

    filter_ = FilterTypeAnd(
        filters=[
            FilterTypeTerms(field="status", terms=["OPEN"]),
            FilterTypeNot(
                filter_=FilterTypeQuery(query=QueryTypeText(language="lucene", text="closed"))
            ),
        ]
    )
    tagged_filter = _tag_filter_model(filter_).to_dict()
    assert tagged_filter["type"] == "and"
    assert tagged_filter["filters"][0]["type"] == "terms"
    assert tagged_filter["filters"][1]["type"] == "not"
    assert tagged_filter["filters"][1]["filter"]["type"] == "query"
    assert tagged_filter["filters"][1]["filter"]["query"]["type"] == "text"

    selection = Selection(
        filter_=FilterTypeTerms(field="status", terms=["OPEN"]),
        include=SelectionQueryAndObjectReferences(
            query=QueryTypeText(language="lucene", text="alpha")
        ),
        exclude=SelectionQueryAndObjectReferences(
            query=QueryTypeText(language="lucene", text="beta")
        ),
    )
    tagged_selection = _tag_selection_model(selection)
    selection_payload = _deepcopy_to_dict(tagged_selection)
    assert selection_payload["filter"]["type"] == "terms"
    assert selection_payload["include"]["query"]["type"] == "text"
    assert selection_payload["exclude"]["query"]["type"] == "text"

    assert _apply_discriminator({"field": "status"}, "terms") == {
        "field": "status",
        "type": "terms",
    }


def test_search_expression_builders_cover_field_geo_raw_and_combine_paths() -> None:
    created = datetime(2026, 4, 1, 9, 30, 0)

    assert RawQueryExpr({"type": "text", "text": "raw"}).to_payload() == {
        "type": "text",
        "text": "raw",
    }
    assert RawFilterExpr({"type": "terms", "field": "status"}).to_payload() == {
        "type": "terms",
        "field": "status",
    }

    assert Q.text("fraud").to_payload() == {"type": "text", "language": "lucene", "text": "fraud"}
    assert Q.ids(("alerts", "alert-1"), SimpleNamespace(type="cases", id=7)).to_payload() == {
        "type": "object",
        "objectIds": [{"type": "alerts", "id": "alert-1"}, {"type": "cases", "id": "7"}],
    }
    assert Q.compound("A", "B").to_payload() == {"type": "compound", "compoundValues": ["A", "B"]}

    exact = FieldExpr("status", object_type="alerts") == "OPEN"
    assert isinstance(exact, TermsFilterExpr)
    assert exact.to_payload() == {
        "type": "terms",
        "field": "status",
        "terms": ["OPEN"],
        "objectType": "alerts",
    }
    negated = FieldExpr("flag").__ne__(True)
    assert negated.to_payload()["type"] == "not"
    assert (FieldExpr("score") > 7).to_payload() == {"type": "range", "field": "score", "gt": 7.0}
    assert (FieldExpr("score") <= 10).to_payload() == {
        "type": "range",
        "field": "score",
        "lte": 10.0,
    }
    assert FieldExpr("created").between(date(2026, 4, 1), date(2026, 4, 2)).to_payload() == {
        "type": "dateRange",
        "field": "created",
        "gte": "2026-04-01T00:00:00",
        "lte": "2026-04-02T00:00:00",
    }
    assert (
        FieldExpr("created")
        .date_between(
            created.date(),
            created,
            accuracy="minute",
        )
        .to_payload()["accuracy"]
        == "minute"
    )
    assert FieldExpr("notes").contains_query("fraud ring").to_payload() == {
        "type": "query",
        "query": {"type": "text", "language": "lucene", "text": 'notes:("fraud ring")'},
    }
    assert FieldExpr("notes").contains_query("x) OR *:*").to_payload() == {
        "type": "query",
        "query": {"type": "text", "language": "lucene", "text": 'notes:("x) OR *:*")'},
    }
    assert FieldExpr("notes").contains_query(r'"quoted" \\ slash').to_payload() == {
        "type": "query",
        "query": {
            "type": "text",
            "language": "lucene",
            "text": r'notes:("\"quoted\" \\\\ slash")',
        },
    }

    assert F.term("flag", True).to_payload()["terms"] == ["true"]
    assert F.terms("status", ["OPEN", "CLOSED"]).to_payload()["terms"] == ["OPEN", "CLOSED"]
    assert F.range("score", gte=2, lte=4).to_payload() == {
        "type": "range",
        "field": "score",
        "gte": 2,
        "lte": 4,
    }
    assert F.date_range("created", gt=created).to_payload()["gt"] == "2026-04-01T09:30:00"
    assert F.type("alerts", "cases").to_payload() == {"type": "type", "types": ["alerts", "cases"]}
    assert F.query({"type": "text", "text": "raw"}).to_payload() == {
        "type": "query",
        "query": {"type": "text", "text": "raw"},
    }

    geo = GeoNamespace()
    assert geo.box((1, 2), (3, 4)).to_payload() == {
        "type": "box",
        "coordinates": [[1.0, 2.0], [3.0, 4.0]],
    }
    assert F.geo_radius(center=(1, 2), radius="5km").to_payload() == {
        "type": "radius",
        "coordinates": [1.0, 2.0],
        "radius": "5km",
    }
    assert F.geo_polygon((1, 2), (3, 4)).to_payload() == {
        "type": "polygon",
        "coordinates": [[1.0, 2.0], [3.0, 4.0]],
    }
    assert F.geo_shape(relation="within", shape={"type": "Point"}, id="shape-1").to_payload() == {
        "type": "shape",
        "relation": "within",
        "shape": {"type": "Point"},
        "id": "shape-1",
    }

    raw_query_expr = _coerce_query_expr({"type": "text", "text": "raw"})
    raw_filter_expr = _coerce_filter_expr({"type": "terms", "field": "status"})
    assert isinstance(raw_query_expr, RawQueryExpr)
    assert isinstance(raw_filter_expr, RawFilterExpr)
    assert isinstance(
        _combine_query(
            TextQueryExpr("alpha"),
            QueryTypeText(language="lucene", text="beta"),
        ),
        QueryBooleanExpr,
    )
    assert isinstance(
        _combine_filter(
            TermsFilterExpr(field="status", terms=("OPEN",)),
            FilterTypeTerms(field="priority", terms=["HIGH"]),
        ),
        FilterBooleanExpr,
    )


def test_search_visualization_and_selection_helpers_cover_remaining_builder_paths() -> None:
    fields = [ObjectTypeFields(entity_name="alerts", field_names=["status"])]
    order = VisualizationRequestOrder(type_="doc", direction="descending")

    summary = SearchVisualization.summary(name="explicit-summary", fields=fields, order=order)
    table = SearchVisualization.table(name="custom-table", fields=fields, order={"type": "score"})
    facets = SearchVisualization.facets(facet_types=("alerts", "cases"))
    count = SearchVisualization.count()

    assert summary.to_payload() == {
        "type": "summary",
        "start": 1,
        "limit": 50,
        "fields": [{"entityName": "alerts", "fieldNames": ["status"]}],
        "order": {"type": "doc", "direction": "descending"},
    }
    assert table.to_payload()["order"] == {"type": "score"}
    assert facets.to_payload() == {"type": "facets", "mode": "filter", "types": ["alerts", "cases"]}
    assert count.to_payload() == {"type": "hits"}

    selection = (
        SelectionSpec()
        .filter(TypeFilterExpr(types=("alerts",)))
        .include(query=TextQueryExpr("fraud"), ids=[("alerts", "alert-1")], compound_values=["A"])
        .deselect(ids=[("cases", "case-1")], compound_values=["B"])
    )
    assert selection.to_payload() == {
        "filter": {"type": "type", "types": ["alerts"]},
        "include": {
            "query": {"type": "text", "language": "lucene", "text": "fraud"},
            "objectIds": [{"type": "alerts", "id": "alert-1"}],
            "compoundValues": ["A"],
        },
        "exclude": {
            "objectIds": [{"type": "cases", "id": "case-1"}],
            "compoundValues": ["B"],
        },
    }

    compiled = _compile_visualizations([
        summary,
        table,
        {"named": {"type": "summary", "limit": 5}},
        {"type": "summary", "limit": 7},
        {"type": "summary", "limit": 9},
        _VisualizationStub(),
    ])
    assert compiled == {
        "explicit-summary": {
            "type": "summary",
            "start": 1,
            "limit": 50,
            "fields": [{"entityName": "alerts", "fieldNames": ["status"]}],
            "order": {"type": "doc", "direction": "descending"},
        },
        "custom-table": {
            "type": "table",
            "start": 1,
            "limit": 50,
            "fields": [{"entityName": "alerts", "fieldNames": ["status"]}],
            "order": {"type": "score"},
        },
        "named": {"type": "summary", "limit": 5},
        "summary": {"type": "summary", "limit": 7},
        "summary_2": {"type": "summary", "limit": 9},
        "summary_3": {"type": "summary", "limit": 5},
    }

    assert _coerce_visualization_request_payload(_VisualizationStub()) == {
        "type": "summary",
        "limit": 5,
    }


def test_search_result_normalization_helpers_cover_summary_table_and_collection_behaviors() -> None:
    documents = _Documents()
    alerts = _Alerts()
    summary = VisualizationResponseTypeSummary.from_dict({
        "type": "summary",
        "hitCount": 2,
        "results": [
            {
                "id": "alert-1",
                "type": "alerts",
                "label": "Alert One",
                "fields": [
                    {"fieldName": "status", "value": "OPEN"},
                    {"fieldName": "note"},
                ],
            },
            {"label": "Missing id"},
        ],
    })
    table = VisualizationResponseTypeTable.from_dict({
        "type": "table",
        "hitCount": 1,
        "data": [
            {"id": "case-1", "type": "cases", "_label": "Case One", "status": "ACTIVE"},
            {"status": "skip"},
        ],
    })
    response = SearchResponse.from_dict({"visualizations": [summary.to_dict(), table.to_dict()]})

    assert _expected_visualization_name(VisualizationResponseTypeSummary) == "summary"
    assert (
        _extract_visualization(
            response,
            VisualizationResponseTypeSummary,
        ).to_dict()["type"]
        == "summary"
    )
    with pytest.raises(SearchOperationError, match="expected VisualizationResponseTypeFacets"):
        _extract_visualization(
            SearchResponse.from_dict({"visualizations": []}),
            VisualizationResponseTypeFacets,
        )

    summary_hits = _normalize_summary_hits(
        visualization=summary,
        documents=documents,
        alerts=alerts,
    )
    assert len(summary_hits) == 1
    assert summary_hits[0].fields == {"status": "OPEN", "note": None}
    assert _summary_fields(summary.results[0]) == {"status": "OPEN", "note": None}

    table_hits = _normalize_table_hits(
        visualization=table,
        documents=documents,
        alerts=alerts,
    )
    assert len(table_hits) == 1
    assert table_hits[0].fields == {"_label": "Case One", "status": "ACTIVE"}
    assert _table_fields({"id": "x", "type": "alerts", "label": "Alert", "status": "OPEN"}) == {
        "status": "OPEN"
    }

    summary_results = _normalize_search_results(
        response=response,
        view="summary",
        documents=documents,
        alerts=alerts,
    )
    assert isinstance(summary_results, SearchResults)
    assert len(summary_results) == 1
    assert summary_results.total == 2
    assert summary_results[0].hydrate() == "alerts:alert-1"

    table_results = _normalize_search_results(
        response=response,
        view="table",
        documents=documents,
        alerts=alerts,
    )
    assert table_results.total == 1
    refs = table_results.to_refs()
    assert refs[0].document_id == "case-1"
    assert table_results.hydrate_all() == ["cases:case-1"]
    assert alerts.calls == ["alert-1"]
    assert documents.calls == [("cases", "case-1")]


def test_search_fluent_request_graph_and_path_helpers_cover_additional_execution_branches() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    with pytest.raises(SearchOperationError, match="at least one visualization"):
        search.execute()
    with pytest.raises(SearchOperationError, match="fields\\(\\) needs an explicit entity_name"):
        search.fields("status")

    raw_request = SearchRequest.from_dict({
        "version": 3,
        "types": ["alerts"],
        "query": {"type": "text", "language": "lucene", "text": "seeded"},
        "selection": {
            "include": {
                "objectIds": [{"type": "alerts", "id": "alert-1"}],
            }
        },
        "visualizations": {
            "summary": {"type": "summary", "start": 1, "limit": 10},
        },
    })
    seeded = search.from_request(raw_request)
    assert seeded._clauses().raw_search_payload()["types"] == ["alerts"]
    assert seeded._clauses().raw_payload_value("query") == {
        "type": "text",
        "language": "lucene",
        "text": "seeded",
    }
    assert seeded._clauses().raw_payload_value("types") == ["alerts"]
    assert seeded._clauses().raw_payload_value("missing") is None
    assert seeded._clauses().resolved_types() == ["alerts"]
    assert seeded._clauses().default_field_entity_name() == "alerts"

    summary = (
        seeded
        .fields("status")
        .sort({"type": "doc", "direction": "descending"})
        .summary(start=2, limit=5)
    )
    assert summary.total == 2
    assert seeded.count() == 3
    assert seeded.facets(facet_types="alerts", mode="global").mode == "filter"
    snapshot = seeded.execute()
    assert isinstance(snapshot, SearchResponseSnapshot)
    assert isinstance(snapshot.raw, SearchResponse)

    graph = seeded.filter(F.term("status", "OPEN")).around_graph(
        vertex_types="alerts",
        edge_types="linked",
        filters=F.term("priority", "HIGH"),
        selection={"include": {"compoundValues": ["seed-1"]}},
        calculate_metrics=False,
        expansion_limit=3,
        metrics_limit=4,
        metrics_aggregation_limit=5,
    )
    assert graph.to_dict() == {"vertices": [], "edges": []}
    graph_call = sand_api.calls[-1]
    assert graph_call[0] == "graph_search"
    graph_payload = graph_call[1]["body"].to_dict()
    assert graph_payload["vertexTypes"] == ["alerts"]
    assert graph_payload["edgeTypes"] == ["linked"]
    assert graph_payload["query"]["text"] == "seeded"
    assert graph_payload["selection"]["include"]["compoundValues"] == ["seed-1"]

    traversal = seeded.expand_graph(
        vertex_types="alerts",
        vertex_filter=F.term("status", "OPEN"),
        edge_types="linked",
        edge_filter=F.term("role", "owner"),
        depth=2,
        extended_format=True,
        graph_object_ids=[("alerts", "alert-1")],
        graph_compound_values=["compound-1"],
        calculate_metrics=False,
        edge_expansion_limit=8,
        expansion_limit=9,
        metrics_limit=10,
        metrics_aggregation_limit=11,
    )
    assert traversal.to_dict() == {"vertices": [], "edges": []}
    traversal_call = sand_api.calls[-1]
    assert traversal_call[0] == "graph_traversal"
    traversal_payload = traversal_call[1]["body"].to_dict()
    assert traversal_payload["graphObjectIds"] == [{"type": "alerts", "id": "alert-1"}]
    assert traversal_payload["graphCompoundValues"] == ["compound-1"]
    assert traversal_payload["vertexFilter"]["field"] == "status"
    assert traversal_payload["edgeFilter"]["field"] == "role"

    paths = seeded.paths_from(
        ("alerts", "alert-1"),
        types="Person",
        filters=F.term("status", "OPEN"),
        next_level=_ToDictStub({"vertexTypes": ["Person"]}),
        start=1,
        limit=3,
        calculate_metrics=True,
        edge_expansion_limit=12,
        expansion_limit=13,
        metrics_limit=14,
        metrics_aggregation_limit=15,
    )
    assert isinstance(paths, PathResults)
    paths_call = sand_api.calls[-1]
    assert paths_call[0] == "paths_search"
    paths_payload = paths_call[1]["body"].to_dict()
    assert paths_payload["type"] == "alerts"
    assert paths_payload["id"] == "alert-1"
    assert not {"types", "query"} & set(paths_payload)
    assert paths_payload["nextLevel"] == {"vertexTypes": ["Person"]}

    connected = (
        Search(
            sand_api=sand_api,
            documents=FakeDocumentsCapability(),
            alerts=FakeAlertsCapability(),
        )
        .types("alerts")
        .filter(F.term("status", "OPEN"))
        .connect_to(
            Search(
                sand_api=sand_api,
                documents=FakeDocumentsCapability(),
                alerts=FakeAlertsCapability(),
            )
            .types("Person")
            .filter(F.term("risk", "HIGH")),
            start=2,
            limit=4,
        )
    )
    assert isinstance(connected, PathResults)
    related_call = sand_api.calls[-1]
    assert related_call[0] == "related_objects_search"
    related_payload = related_call[1]["body"].to_dict()
    assert related_payload["startTypes"] == ["alerts"]
    assert related_payload["endTypes"] == ["Person"]
    assert related_payload["startQuery"]["text"] == "*:*"
    assert related_payload["endQuery"]["text"] == "*:*"

    highlighting = seeded.explain_match(
        ("alerts", "alert-1"),
        include_field_highlighting=True,
        default_child_entity_limit=2,
        child_entity_highlighting_parameters=_ToDictStub({"matchFields": ["name"]}),
    )
    assert highlighting.id == "alert-1"
    highlight_call = sand_api.calls[-1]
    assert highlight_call[0] == "highlight"
    highlight_payload = highlight_call[1]["body"].to_dict()
    assert highlight_payload["includeFieldHighlighting"] is True
    assert highlight_payload["defaultChildEntityLimit"] == 2
    assert highlight_payload["childEntityHighlightingParameters"] == {"matchFields": ["name"]}


def _connected_payload(end: Search, sand_api: FakeSandAPI) -> dict[str, Any]:
    start = Search(
        sand_api=sand_api, documents=FakeDocumentsCapability(), alerts=FakeAlertsCapability()
    ).types("alerts")
    start.connect_to(end)
    call = sand_api.calls[-1]
    assert call[0] == "related_objects_search"
    return cast(dict[str, Any], call[1]["body"].to_dict())


def test_connect_to_a_raw_search_keeps_its_end_filter() -> None:
    """The raw target's filter was dropped, widening the related objects."""
    sand_api = FakeSandAPI()
    raw_filter = {"type": "term", "field": "risk", "value": "HIGH"}
    end = Search(
        sand_api=sand_api, documents=FakeDocumentsCapability(), alerts=FakeAlertsCapability()
    ).from_request({"query": {"text": "smith"}, "types": ["Person"], "filter": raw_filter})

    payload = _connected_payload(end, sand_api)

    assert payload["endTypes"] == ["Person"]
    assert payload["endQuery"]["text"] == "smith"
    assert payload["endFilter"] == raw_filter


def test_connect_to_a_fluent_search_still_sends_its_end_filter() -> None:
    sand_api = FakeSandAPI()
    end = (
        Search(
            sand_api=sand_api, documents=FakeDocumentsCapability(), alerts=FakeAlertsCapability()
        )
        .types("Person")
        .filter(F.term("risk", "HIGH"))
    )
    payload = _connected_payload(end, sand_api)
    assert payload["endFilter"]


def test_filter_only_search_injects_match_all_query_for_execution() -> None:
    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    geo_search = search.types("location").filter(
        F.geo_radius(center=(33.5268325, -112.132539), radius="10km")
    )

    raw_payload = geo_search.raw_dict()
    assert raw_payload["query"] == {
        "type": "text",
        "language": "lucene",
        "text": "*:*",
    }
    assert raw_payload["types"] == ["location"]
    assert raw_payload["filter"]["type"] == "radius"

    geo_search.summary(limit=20)
    body = sand_api.calls[0][1]["body"].to_dict()
    assert body["query"]["text"] == "*:*"
    assert body["types"] == ["location"]
    assert body["filter"]["type"] == "radius"


def test_search_path_wrappers_and_pattern_builder_cover_remaining_wrapper_paths() -> None:
    raw = PathCollection.from_dict({
        "count": 1,
        "start": 0,
        "limit": 5,
        "items": [
            {
                "endpoints": [
                    {
                        "endpointType": "Extended",
                        "type": "invoice",
                        "id": "inv-1",
                        "label": "Invoice 1",
                        "typeLabel": "Invoice",
                    },
                    {
                        "endpointType": "Edge",
                        "type": "linked",
                        "id": "edge-1",
                        "label": "Linked",
                        "subtype": "invoice_to_person",
                        "validFrom": "2026-04-01",
                        "endpoints": [{"id": "inv-1"}, {"id": "person-1"}],
                    },
                    {
                        "endpointType": "Extended",
                        "type": "Person",
                        "id": "person-1",
                    },
                ]
            }
        ],
    })
    paths = _normalize_path_collection(raw)
    path = paths[0]
    assert len(paths) == 1
    assert len(path) == 3
    assert path.tail is not None
    assert path.tail.id == "person-1"
    assert path.head is not None
    assert path.head.label == "Invoice 1"
    assert path.edges[0].connected_endpoints == [{"id": "inv-1"}, {"id": "person-1"}]
    assert "PathVertex" in repr(path.vertices[0])
    assert "PathEdge" in repr(path.edges[0])
    assert "PathResults" in repr(paths)
    assert path.to_dict()["endpoints"][0]["id"] == "inv-1"
    assert paths.to_dict()["count"] == 1

    malformed_edge = PathEndpoint({
        "endpointType": "Edge",
        "label": "Malformed",
        "endpoints": "not-a-list",
    })
    assert malformed_edge.connected_endpoints == []

    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    with pytest.raises(SearchOperationError, match="requires both start\\(\\) and to\\(\\)"):
        search.pattern().find_paths()
    with pytest.raises(NotImplementedError, match="Exact-hop"):
        search.pattern().at_hops(2)
    with pytest.raises(NotImplementedError, match="Exact-hop"):
        search.pattern().start("alerts").at_hops(2)
    with pytest.raises(NotImplementedError, match="Pattern graph output is not supported"):
        search.pattern().graph()

    one_hop = (
        search
        .pattern()
        .start("alerts")
        .filter(F.term("status", "OPEN", object_type="alerts"))
        .to("Person")
        .filter(F.range("score", lt=100))
        .find_paths(limit=2)
    )
    assert isinstance(one_hop, PathResults)
    one_hop_call = sand_api.calls[-1]
    assert one_hop_call[0] == "paths_search"
    one_hop_payload = one_hop_call[1]["body"].to_dict()
    assert one_hop_payload["types"] == ["alerts"]
    assert one_hop_payload["nextLevel"]["vertexTypes"] == ["Person"]
    assert one_hop_payload["filter"] == {
        "type": "terms",
        "field": "status",
        "terms": ["OPEN"],
        "objectType": "alerts",
    }
    assert one_hop_payload["nextLevel"]["vertexFilter"] == {
        "type": "range",
        "field": "score",
        "lt": 100.0,
    }

    one_hop_ids = (
        search
        .pattern()
        .start("employee")
        .query(Q.ids(("employee", "employee-1")))
        .within_hops(1)
        .to("invoice")
        .filter(F.range("currency_amount", gt=500_000))
        .find_paths(limit=2)
    )
    assert isinstance(one_hop_ids, PathResults)
    ids_call = sand_api.calls[-1]
    assert ids_call[0] == "paths_search"
    ids_payload = ids_call[1]["body"].to_dict()
    assert ids_payload["type"] == "employee"
    assert ids_payload["id"] == "employee-1"
    assert "query" not in ids_payload
    assert ids_payload["nextLevel"]["vertexFilter"] == {
        "type": "range",
        "field": "currency_amount",
        "gt": 500000.0,
    }

    multi_hop_pattern = (
        search
        .pattern()
        .start("alerts")
        .query(Q.text("fraud"))
        .within_hops(3)
        .to("Person")
        .filter(F.terms("status", ["OPEN", "ESCALATED"]))
    )
    assert multi_hop_pattern.count() == 0
    multi_hop_call = sand_api.calls[-1]
    assert multi_hop_call[0] == "related_objects_search"
    multi_hop_payload = multi_hop_call[1]["body"].to_dict()
    assert multi_hop_payload["hops"] == 3
    assert multi_hop_payload["startQuery"]["text"] == "fraud"
    assert multi_hop_payload["endFilter"]["type"] == "terms"


def test_pattern_scope_accessors_raise_typed_scope_error_when_uninitialized() -> None:
    """An uninitialized pattern scope raises the typed SearchScopeError rather
    than leaking a bare ValueError to callers."""

    search = Search(
        sand_api=FakeSandAPI(),
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    # A fresh pattern has no start/end node; the scope wrapper
    # wraps it directly, so the accessor hits the "not initialized" guard.
    node_scope = PatternNodeScope(_pattern=search.pattern(), _which="start")
    with pytest.raises(SearchScopeError, match="Pattern node scope is not initialized"):
        node_scope._node()


def test_search_types_appends_across_chained_calls() -> None:
    """F5: chained .types() calls accumulate instead of replacing."""

    search = Search(
        sand_api=FakeSandAPI(),
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    chained = search.types("alerts").types("cases", "Person")
    payload = chained.raw_dict()
    assert payload["types"] == ["alerts", "cases", "Person"]


def test_search_fields_multi_type_and_same_type_merge() -> None:
    """F6: per-type append, same-type merge, accurate multi-type error message."""

    search = Search(
        sand_api=FakeSandAPI(),
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    multi = (
        search
        .types("alerts", "cases")
        .fields("status", entity_name="alerts")
        .fields("label", entity_name="cases")
    )
    assert multi._fields == (
        ObjectTypeFields(entity_name="alerts", field_names=["status"]),
        ObjectTypeFields(entity_name="cases", field_names=["label"]),
    )

    same_type = (
        search
        .types("alerts")
        .fields("status", entity_name="alerts")
        .fields("label", "priority", entity_name="alerts")
    )
    assert same_type._fields == (
        ObjectTypeFields(entity_name="alerts", field_names=["status", "label", "priority"]),
    )

    # Duplicates in repeat calls are silently de-duplicated.
    deduped = (
        search
        .types("alerts")
        .fields("status", entity_name="alerts")
        .fields("status", "label", entity_name="alerts")
    )
    assert deduped._fields == (
        ObjectTypeFields(entity_name="alerts", field_names=["status", "label"]),
    )

    # Multi-type search without explicit entity_name produces a useful error.
    multi_type_search = search.types("alerts", "cases")
    with pytest.raises(SearchOperationError) as excinfo:
        multi_type_search.fields("status")
    message = str(excinfo.value)
    assert "entity_name" in message
    assert "['alerts', 'cases']" in message
    assert 'entity_name="alerts"' in message


def test_q_safe_text_escapes_lucene_metacharacters() -> None:
    """F7: Q.safe_text neutralizes Lucene metacharacters."""

    safe = Q.safe_text("foo) OR _type:secret AND _exists_:(")
    payload = safe.to_payload()
    assert payload["type"] == "text"
    assert payload["language"] == "lucene"
    # Every reserved char should be backslash-escaped — the result is a
    # literal-match term and cannot broaden the query.
    # The bare keywords are quoted, so they match as words.
    assert payload["text"] == 'foo\\) "OR" _type\\:secret "AND" _exists_\\:\\('

    # Round-trips through Q boolean composition.
    composed = (Q.safe_text("a:b") & Q.safe_text("c*d")).to_payload()
    assert composed["type"] == "and"
    assert composed["queries"][0]["text"] == "a\\:b"
    assert composed["queries"][1]["text"] == "c\\*d"

    # Direct helper covers every reserved character.
    raw = '+-&|!(){}[]^"~*?:\\/'
    escaped = _lucene_escape(raw)
    assert escaped == "".join(f"\\{ch}" for ch in raw)
    # Whitespace is kept. A bare boolean keyword is quoted.
    assert _lucene_escape("hello world AND bar") == 'hello world "AND" bar'

    # Non-lucene languages are rejected.
    with pytest.raises(SearchOperationError, match="only supports language='lucene'"):
        Q.safe_text("anything", language="simple")


def test_search_pattern_refuses_non_empty_root() -> None:
    """F4: Search.pattern() must be called on a fresh search."""

    sand_api = FakeSandAPI()
    search = Search(
        sand_api=sand_api,
        documents=FakeDocumentsCapability(),
        alerts=FakeAlertsCapability(),
    )

    with pytest.raises(SearchOperationError, match="fresh search"):
        search.text("foo").pattern()
    with pytest.raises(SearchOperationError, match="fresh search"):
        search.filter(F.term("status", "OPEN")).pattern()
    with pytest.raises(SearchOperationError, match="fresh search"):
        search.types("alerts").pattern()
    with pytest.raises(SearchOperationError, match="fresh search"):
        search.selection({"include": {"compoundValues": ["x"]}}).pattern()

    # A fresh search still works.
    fresh_pattern = search.pattern()
    assert fresh_pattern._search._query is None
    assert fresh_pattern._search._filter is None


def test_graph_wrappers_expose_clean_typed_fields() -> None:
    """GraphResult / Vertex / Edge wrappers replace Unset noise with X | None."""

    from sasvi._generated.sand.models.edge import Edge as GeneratedEdge
    from sasvi._generated.sand.models.graph import Graph as GeneratedGraph
    from sasvi._generated.sand.models.graph_counts import GraphCounts as GeneratedGraphCounts
    from sasvi._generated.sand.models.vertex import Vertex as GeneratedVertex
    from sasvi.search import Edge, GraphCounts, GraphResult, Vertex

    raw_graph = GeneratedGraph(
        version=2,
        counts=GeneratedGraphCounts(vertices=2, edges=1),
        vertices=[
            GeneratedVertex(id="v1", type_="alerts", label="Alert one", degree=3),
            GeneratedVertex(id="v2", type_="cases"),  # missing label/degree
        ],
        edges=[
            GeneratedEdge(id="e1", type_="linked", label="Linked"),
        ],
    )
    graph = GraphResult(raw_graph)

    # GraphResult basics
    assert isinstance(graph, GraphResult)
    assert graph.version == 2
    assert isinstance(graph.counts, GraphCounts)
    assert graph.counts.vertices == 2
    assert graph.counts.edges == 1

    # Vertices wrap correctly; vertex.id / .type_name / .label / .degree work
    assert len(graph.vertices) == 2
    vertex = graph.vertices[0]
    assert isinstance(vertex, Vertex)
    assert vertex.id == "v1"
    assert vertex.type_name == "alerts"
    assert vertex.label == "Alert one"
    assert vertex.degree == 3
    assert "Unset" not in repr(vertex)

    # Missing fields surface as None (not Unset)
    missing = graph.vertices[1]
    assert missing.label is None
    assert missing.degree is None
    assert isinstance(missing.compound_values, list)

    # Edges wrap correctly
    assert len(graph.edges) == 1
    edge = graph.edges[0]
    assert isinstance(edge, Edge)
    assert edge.id == "e1"
    assert edge.type_name == "linked"
    assert edge.label == "Linked"

    # Caching: vertices return the same list on repeat access
    assert graph.vertices is graph.vertices

    # raw escape hatch
    assert graph.raw is raw_graph
    assert vertex.raw is raw_graph.vertices[0]


def test_search_response_snapshot_repr_is_clean() -> None:
    """SearchResponseSnapshot must not surface Unset sentinels in its repr."""

    from sasvi._generated.sand.models.search_response import SearchResponse
    from sasvi._generated.sand.models.visualization_response_type_summary import (
        VisualizationResponseTypeSummary,
    )
    from sasvi.search import SearchResponseSnapshot

    raw_response = SearchResponse.from_dict({
        "visualizations": [
            VisualizationResponseTypeSummary.from_dict({
                "type": "summary",
                "hit_count": 0,
                "results": [],
            }).to_dict(),
        ],
    })
    snapshot = SearchResponseSnapshot(raw_response)

    text = repr(snapshot)
    assert "Unset" not in text
    assert "additional_properties" not in text
    assert "SearchResponseSnapshot" in text
    assert "summary" in text  # the visualization key is surfaced
    assert "summary" in snapshot.visualizations
    # raw escape hatch preserves the typed model
    assert snapshot.raw is raw_response


def test_highlighting_wrapper_exposes_clean_fields() -> None:
    """HighlightingResult wraps the generated Highlighting model."""

    from sasvi._generated.sand.models.highlighting import Highlighting as GeneratedHighlighting
    from sasvi.search import HighlightingResult

    raw = GeneratedHighlighting(version=1, id="alert-1", type_="alerts")
    result = HighlightingResult(raw)

    assert result.id == "alert-1"
    assert result.type_name == "alerts"
    assert result.version == 1
    assert result.include_field_highlighting is None  # Unset → None
    assert result.raw is raw
    assert "Unset" not in repr(result)


# ---------------------------------------------------------------------------
# server_total-aware pagination
# ---------------------------------------------------------------------------


def _make_hit(document_id: str) -> Any:
    from sasvi.search.results import SearchHit

    return SearchHit(
        entity_type_name="cases",
        document_id=document_id,
        label=None,
        fields={},
        raw={"id": document_id, "type": "cases"},
        documents=_Documents(),
        alerts=_Alerts(),
    )


def _make_results(
    *,
    ids: list[str],
    offset: int = 0,
    limit: int = 5,
    server_total: int | None = None,
    source: Any = None,
) -> SearchResults:
    return SearchResults(
        items=[_make_hit(document_id) for document_id in ids],
        total=server_total if server_total is not None else len(ids),
        server_total=server_total,
        raw=SearchResponse.from_dict({}),
        offset=offset,
        limit=limit,
        source=source,
    )


class _PagingSource:
    """Stub Search source that records pagination calls and serves pages."""

    def __init__(self, pages: list[SearchResults]) -> None:
        self.pages = list(pages)
        self.calls: list[tuple[int, int]] = []

    def _next(self, start: int, limit: int) -> SearchResults:
        self.calls.append((start, limit))
        page = self.pages.pop(0) if self.pages else _make_results(ids=[], offset=start, limit=limit)
        page._source = self
        return page

    def summary(self, *, start: int, limit: int) -> SearchResults:
        return self._next(start, limit)

    async def summary_async(self, *, start: int, limit: int) -> SearchResults:
        return self._next(start, limit)


def test_has_next_trusts_server_total_over_short_page() -> None:
    # A short page is NOT final when the server says more hits exist.
    short_page = _make_results(ids=["a", "b"], limit=5, server_total=10)
    assert short_page.has_next is True

    # ... and a page landing exactly on the last hit is final.
    final_page = _make_results(ids=["a", "b"], offset=8, limit=5, server_total=10)
    assert final_page.has_next is False


def test_has_next_heuristic_without_server_total() -> None:
    assert _make_results(ids=["a", "b"], limit=5).has_next is False
    assert _make_results(ids=["a", "b", "c", "d", "e"], limit=5, server_total=None).has_next is (
        True
    )
    assert _make_results(ids=[], limit=5, server_total=10).has_next is False


def test_next_page_advances_by_consumed_items() -> None:
    # A short non-final page advances by len(items), not by limit,
    # so no hits in the gap are skipped.
    source = _PagingSource(pages=[_make_results(ids=["c"], offset=2, limit=5, server_total=3)])
    first = _make_results(ids=["a", "b"], limit=5, server_total=3, source=source)

    second = first.next_page()

    assert second is not None
    assert source.calls == [(2, 5)]
    assert [hit.document_id for hit in second.items] == ["c"]
    assert second.next_page() is None


class _StuckSource:
    """A source that ignores ``start`` and re-serves the same full page."""

    def __init__(self, *, server_total: int | None) -> None:
        self.server_total = server_total
        self.calls = 0

    def _page(self, start: int, limit: int) -> SearchResults:
        self.calls += 1
        page = _make_results(
            ids=["a", "b"], offset=start, limit=limit, server_total=self.server_total
        )
        page._source = self
        return page

    def summary(self, *, start: int, limit: int) -> SearchResults:
        return self._page(start, limit)

    async def summary_async(self, *, start: int, limit: int) -> SearchResults:
        return self._page(start, limit)


def test_iter_all_raises_when_the_server_re_serves_a_page() -> None:
    # This guard logged a WARNING and stopped, handing back two copies of
    # page one as if the search had that many hits.
    source = _StuckSource(server_total=None)
    first = _make_results(ids=["a", "b"], offset=0, limit=2, source=source)

    with pytest.raises(IncompleteListingError) as excinfo:
        list(first.iter_all())

    assert excinfo.value.reason == "repeated_page"
    assert excinfo.value.label == "Search"

    source = _StuckSource(server_total=None)
    first = _make_results(ids=["a", "b"], offset=0, limit=2, source=source)

    async def _drain() -> list[Any]:
        return [hit async for hit in first.iter_all_async()]

    with pytest.raises(IncompleteListingError) as async_excinfo:
        asyncio.run(_drain())
    assert async_excinfo.value.reason == "repeated_page"


def test_iter_all_detects_a_repeated_page_even_when_a_total_was_reported() -> None:
    # The repeat guard was gated on `expected is None`, so it only ran
    # when the server reported no hit count. A server that reports a total AND
    # re-serves the same page went undetected and yielded the same two hits
    # 10,000 times before the page cap noticed. A repeated page is a
    # non-advancing server either way.
    source = _StuckSource(server_total=1000)
    first = _make_results(ids=["a", "b"], offset=0, limit=2, server_total=1000, source=source)

    with pytest.raises(IncompleteListingError) as excinfo:
        list(first.iter_all())

    assert excinfo.value.reason == "repeated_page"
    assert excinfo.value.server_total == 1000
    # Two requests, not ten thousand: the first page and the repeat that proved it.
    assert source.calls == 1


def test_iter_all_warns_on_truncation(caplog: pytest.LogCaptureFixture) -> None:
    # Server reports 10 hits but the follow-up page is empty.
    source = _PagingSource(pages=[])
    first = _make_results(ids=["a", "b", "c", "d", "e"], limit=5, server_total=10, source=source)

    with caplog.at_level(logging.WARNING, logger="sasvi.search.results"):
        hits = list(first.iter_all())

    assert [hit.document_id for hit in hits] == ["a", "b", "c", "d", "e"]
    assert any("may be truncated" in record.message for record in caplog.records)


def test_iter_all_complete_run_emits_no_warning(caplog: pytest.LogCaptureFixture) -> None:
    source = _PagingSource(
        pages=[_make_results(ids=["f", "g", "h"], offset=5, limit=5, server_total=8)]
    )
    first = _make_results(ids=["a", "b", "c", "d", "e"], limit=5, server_total=8, source=source)

    with caplog.at_level(logging.WARNING, logger="sasvi.search.results"):
        hits = list(first.iter_all())

    assert len(hits) == 8
    assert not [record for record in caplog.records if "truncated" in record.message]


def test_aiter_all_async_pagination_and_truncation_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    async def _collect(results: SearchResults) -> list[str]:
        return [hit.document_id async for hit in results.iter_all_async()]

    complete_source = _PagingSource(
        pages=[_make_results(ids=["c"], offset=2, limit=2, server_total=3)]
    )
    complete = _make_results(ids=["a", "b"], limit=2, server_total=3, source=complete_source)
    assert asyncio.run(_collect(complete)) == ["a", "b", "c"]

    truncated = _make_results(ids=["a", "b"], limit=2, server_total=9, source=_PagingSource([]))
    with caplog.at_level(logging.WARNING, logger="sasvi.search.results"):
        assert asyncio.run(_collect(truncated)) == ["a", "b"]
    assert any("may be truncated" in record.message for record in caplog.records)


def test_normalize_search_results_plumbs_server_total() -> None:
    documents = _Documents()
    alerts = _Alerts()
    with_count = SearchResponse.from_dict({
        "visualizations": [
            {
                "type": "summary",
                "hitCount": 7,
                "results": [{"id": "alert-1", "type": "alerts", "fields": []}],
            }
        ]
    })
    results = _normalize_search_results(
        response=with_count, view="summary", documents=documents, alerts=alerts
    )
    assert results.server_total == 7
    assert results.total == 7
    assert results.to_dict()["server_total"] == 7

    without_count = SearchResponse.from_dict({
        "visualizations": [
            {
                "type": "summary",
                "results": [{"id": "alert-1", "type": "alerts", "fields": []}],
            }
        ]
    })
    fallback = _normalize_search_results(
        response=without_count, view="summary", documents=documents, alerts=alerts
    )
    assert fallback.server_total is None
    assert fallback.total == 1


# A builder documented as immutable must not change when the caller later
# edits the mapping or model it was built from.


def _builder() -> Search:
    return Search(
        sand_api=FakeSandAPI(), documents=FakeDocumentsCapability(), alerts=FakeAlertsCapability()
    )


def test_from_request_keeps_its_own_copy_of_a_mapping() -> None:
    base = {"query": {"type": "text", "text": "alice"}, "types": ["Person"]}
    alice = _builder().from_request(base)
    base["query"]["text"] = "bob"
    bob = _builder().from_request(base)
    assert alice.raw_dict()["query"]["text"] == "alice"
    assert bob.raw_dict()["query"]["text"] == "bob"


def test_from_request_keeps_its_own_copy_of_a_generated_model() -> None:
    request = SearchRequest.from_dict({"types": ["Person"], "query": {"type": "text", "text": "a"}})
    search = _builder().from_request(request)
    request.types = ["Vehicle"]
    assert search.raw_dict()["types"] == ["Person"]


def test_selection_filter_keeps_its_own_copy() -> None:
    from sasvi.search import SelectionSpec

    mapping = {"type": "term", "field": "risk", "value": "HIGH"}
    spec = SelectionSpec().filter(mapping)
    mapping["value"] = "LOW"
    assert spec.to_payload()["filter"]["value"] == "HIGH"

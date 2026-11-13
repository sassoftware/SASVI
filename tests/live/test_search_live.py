# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live search tests over the runtime-discovered search corpus.

The search index (SAND) is not API-provisionable. At tier 2 and above the
session writes two ``sdt_person`` documents of its own (the ``search_corpus``
fixture in ``conftest.py``), waits for them to be indexed, and fails when
they never are: an unindexed fixture type is a tenant defect a live run exists
to find. A tier-1 session cannot write, so it discovers two readable
documents of any tenant type and skips with a machine-readable reason when
they never become searchable.
"""

from __future__ import annotations

from typing import Any, cast

import pytest

from sasvi._generated.sand.models.visualization_request_order import VisualizationRequestOrder
from sasvi._generated.sand.models.visualization_request_order_field import (
    VisualizationRequestOrderField,
)
from sasvi.errors import SearchOperationError, SVIError
from sasvi.search import F, Order, Q, SearchVisualization, SelectionSpec

from . import residual
from .support import eventually, is_absence

pytestmark = [pytest.mark.live, pytest.mark.live_read]

#: Bounded wait for the corpus documents to show up in the search index.
INDEXING_TIMEOUT_SECONDS = 30.0


def _summary_result_ids(results) -> set[str]:
    return {item.document_id for item in results.items}


def _first_filterable_value(document, field_infos) -> tuple[str, object] | None:
    for name in field_infos:
        value = document.fields.get(name)
        if isinstance(value, bool | int | float):
            return name, value
        if isinstance(value, str) and value:
            return name, value
    return None


def _find_working_filter(
    *,
    spec,
    document,
    field_infos,
) -> tuple[str, object] | None:
    candidates: list[tuple[str, object]] = []
    first_candidate = _first_filterable_value(document, field_infos)
    if first_candidate is not None:
        candidates.append(first_candidate)
    candidates.append(("id", document.document_id))

    for field_name, field_value in candidates:
        try:
            filtered = spec.filter(F.term(field_name, field_value)).summary(limit=5)
        except SearchOperationError:
            continue
        if document.document_id in _summary_result_ids(filtered):
            return field_name, field_value
    return None


def _response_visualization_count(response) -> int:
    visualizations = getattr(response, "visualizations", None)
    if isinstance(visualizations, list):
        return len(visualizations)
    if hasattr(visualizations, "additional_properties"):
        return len(cast(dict[str, Any], cast(Any, visualizations).additional_properties))
    payload = response.to_dict() if hasattr(response, "to_dict") else {}
    raw_visualizations = payload.get("visualizations")
    if isinstance(raw_visualizations, dict):
        return len(raw_visualizations)
    if isinstance(raw_visualizations, list):
        return len(raw_visualizations)
    return 0


def _response_visualization_names(response) -> set[str]:
    visualizations = getattr(response, "visualizations", None)
    if hasattr(visualizations, "additional_properties"):
        return {
            str(name)
            for name in cast(dict[str, Any], cast(Any, visualizations).additional_properties)
        }
    payload = response.to_dict() if hasattr(response, "to_dict") else {}
    raw_visualizations = payload.get("visualizations")
    if isinstance(raw_visualizations, dict):
        return {str(name) for name in raw_visualizations}
    if isinstance(raw_visualizations, list):
        return {
            str(item.get("name"))
            for item in raw_visualizations
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }
    return set()


def _first_compound_value(results) -> str | None:
    for hit in results.items:
        raw = hit.raw.to_dict() if hasattr(hit.raw, "to_dict") else hit.raw
        if not isinstance(raw, dict):
            continue
        values = raw.get("compoundValues") or raw.get("compound_values")
        if isinstance(values, list):
            for value in values:
                if isinstance(value, str) and value:
                    return value
    return None


# ──────────────────────────────────────────────────────────────────────────
# Corpus fixtures: resolve the residual search corpus into two loaded,
# provably indexed documents (session-scoped: the indexing wait runs once).
# ──────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def search_documents(live_client, search_corpus: residual.SearchCorpus) -> tuple[Any, Any]:
    """Two corpus documents that are confirmed present in the search index."""
    entity_type_name = search_corpus.entity_type_name
    # The session's own documents not being readable or searchable is
    # a failure, not a skip; only foreign data may be absent for its own reasons.
    fatal = residual.indexing_failure_is_fatal(search_corpus)
    documents = []
    for document_id in search_corpus.document_ids[:2]:
        document = live_client.documents.get(
            entity_type_name=entity_type_name,
            document_id=document_id,
        )
        if document is None:
            message = f"search corpus document {entity_type_name}/{document_id} disappeared"
            if fatal:
                pytest.fail(message, pytrace=False)
            pytest.skip(message)
        documents.append(document)

    spec = live_client.search.query(
        Q.ids(*[(document.document_type, document.document_id) for document in documents])
    )
    try:
        eventually(
            lambda: int(spec.count()) >= len(documents),
            timeout_seconds=INDEXING_TIMEOUT_SECONDS,
            interval_seconds=2.0,
        )
    except (AssertionError, SearchOperationError) as exc:
        message = (
            f"search corpus documents of {entity_type_name!r} are not searchable within "
            f"{INDEXING_TIMEOUT_SECONDS:g}s (SAND indexing lag or unindexed type): {exc}"
        )
        if fatal:
            pytest.fail(
                f"{message}. The session wrote these documents itself; an sdt_person "
                "that never reaches the search index is a tenant prerequisite failure.",
                pytrace=False,
            )
        pytest.skip(message)
    return documents[0], documents[1]


@pytest.fixture(scope="session")
def search_document(search_documents) -> Any:
    return search_documents[0]


@pytest.fixture(scope="session")
def secondary_search_document(search_documents) -> Any:
    return search_documents[1]


@pytest.fixture(scope="session")
def search_field_infos(search_corpus: residual.SearchCorpus) -> dict[str, Any]:
    return search_corpus.field_infos


# ──────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────


@pytest.mark.smoke
def test_live_search_find_and_count(
    search_document,
    secondary_search_document,
    live_client,
) -> None:
    spec = live_client.search.query(
        Q.ids(
            (
                search_document.document_type,
                search_document.document_id,
            ),
            (
                secondary_search_document.document_type,
                secondary_search_document.document_id,
            ),
        )
    )
    count = spec.count()
    assert spec.to_dict()["query"] is not None
    assert spec.raw_dict()["query"] is not None

    results = spec.summary()
    table = spec.table()
    hydrated = results.hydrate_all()
    refs = results.to_refs()
    summary_ids = _summary_result_ids(results)
    table_ids = _summary_result_ids(table)

    assert int(count) >= 2
    assert len(results.items) >= 2
    assert summary_ids >= {
        search_document.document_id,
        secondary_search_document.document_id,
    }
    assert table_ids >= {
        search_document.document_id,
        secondary_search_document.document_id,
    }
    assert len(refs) == len(results.items)
    first_ref = results.items[0].to_ref()
    assert first_ref.to_dict()["document_id"] == results.items[0].document_id
    assert getattr(first_ref.hydrate(), "document_id", None) == results.items[0].document_id
    assert results.to_dict()["total"] >= 2
    assert isinstance(results.raw_dict(), dict)
    assert results.items[0].to_dict()["document_id"] == results.items[0].document_id
    assert isinstance(results.items[0].raw_dict(), dict)
    assert {getattr(ref.hydrate(), "document_id", None) for ref in refs} >= {
        search_document.document_id,
        secondary_search_document.document_id,
    }
    assert {document.document_id for document in hydrated} >= {
        search_document.document_id,
        secondary_search_document.document_id,
    }


def test_live_search_graph_and_paths(search_document, live_client) -> None:
    spec = live_client.search.query(
        Q.ids(
            (
                search_document.document_type,
                search_document.document_id,
            ),
        )
    )

    facets = spec.facets(facet_types=[search_document.document_type])
    assert facets is not None

    graph = spec.around_graph(
        vertex_types=[search_document.document_type],
    )
    assert graph is not None
    assert isinstance(graph.to_dict(), dict)

    traversal = spec.expand_graph(depth=1)
    assert traversal is not None
    assert isinstance(traversal.to_dict(), dict)

    destination = live_client.search.text(search_document.document_id).types(
        search_document.document_type
    )

    try:
        paths = destination.paths_from((
            search_document.document_type,
            search_document.document_id,
        ))
    except SearchOperationError as exc:
        pytest.skip(f"tenant does not accept paths_from for this search shape: {exc}")
    assert paths is not None
    assert paths.to_dict()["count"] >= len(paths.items)
    if paths.items:
        path = paths.items[0]
        assert path.to_dict()
        assert path.vertices
        # This read ``path.start``/``path.end``, which PathResult never had,
        # so the branch raised AttributeError on the first tenant that returned a path.
        assert path.head is not None
        assert path.tail is not None


def test_live_search_pagination_walks_every_page(
    live_client, search_document, secondary_search_document
) -> None:
    """Hit and path result objects paginate end to end on a real tenant.

    No live test paginated any result object, so the envelope contract
    (``start``/``limit`` echoed or not) was only ever checked against a mock.
    """
    documents = (search_document, secondary_search_document)
    spec = live_client.search.query(
        Q.ids(*[(document.document_type, document.document_id) for document in documents])
    ).types(search_document.document_type)
    first = spec.summary(limit=1)
    assert len(first.items) == 1
    assert first.offset == 0 and first.limit == 1
    assert first.has_next is True
    second = first.next_page()
    assert second is not None
    assert second.offset == 1
    walked = [hit.document_id for hit in first.iter_all()]
    assert set(walked) == {document.document_id for document in documents}
    assert len(walked) == 2

    destination = live_client.search.types(search_document.document_type)
    try:
        paths = destination.paths_from(
            (search_document.document_type, search_document.document_id), limit=1
        )
    except SearchOperationError as exc:
        pytest.skip(f"tenant does not accept paths_from for this search shape: {exc}")
    # The requested values fill the envelope whether or not the tenant echoes them.
    assert paths.start == 0
    assert paths.limit == 1
    if paths.count is not None and paths.count >= 2:
        assert paths.has_next is True
        assert len(list(paths.iter_all())) == paths.count


@pytest.mark.smoke
def test_live_search_dsl_text_filters_and_visualizations(
    live_client,
    search_field_infos,
    search_document,
    secondary_search_document,
) -> None:
    text_spec = live_client.search.text(search_document.document_id).types(
        search_document.document_type
    )
    assert text_spec.to_dict()["types"] == [search_document.document_type]
    assert text_spec.raw_dict()["types"] == [search_document.document_type]
    count = text_spec.count()

    summary = text_spec.summary(limit=5)
    table = text_spec.table(limit=5)
    hydrated = summary.hydrate_all()
    refs = summary.to_refs()
    assert int(count) >= 1
    assert search_document.document_id in _summary_result_ids(summary)
    assert search_document.document_id in _summary_result_ids(table)
    assert any(
        getattr(document, "document_id", None) == search_document.document_id
        for document in hydrated
    )
    assert any(
        getattr(ref.hydrate(), "document_id", None) == search_document.document_id for ref in refs
    )

    filterable = _find_working_filter(
        spec=text_spec,
        document=search_document,
        field_infos=search_field_infos,
    )
    if filterable is not None:
        field_name, field_value = filterable
        filtered = text_spec.filter(F.term(field_name, field_value)).summary(limit=5)
        assert search_document.document_id in _summary_result_ids(filtered)
        if isinstance(field_value, str):
            impossible = text_spec.filter(F.term(field_name, f"missing-{field_value}"))
            assert impossible.count() == 0
        elif isinstance(field_value, int | float):
            impossible = text_spec.filter(F.term(field_name, field_value + 999999))
            assert impossible.count() == 0

    highlighted = text_spec.explain_match((
        search_document.document_type,
        search_document.document_id,
    ))
    assert getattr(highlighted, "id", None) == search_document.document_id
    assert (
        getattr(summary.items[0].to_ref().hydrate(), "document_id", None)
        == summary.items[0].document_id
    )

    selection = SelectionSpec().include(
        ids=[
            (
                search_document.document_type,
                search_document.document_id,
            ),
            (
                secondary_search_document.document_type,
                secondary_search_document.document_id,
            ),
        ]
    )
    assert selection.to_dict()
    assert selection.raw_dict()
    summary_viz = SearchVisualization.summary(limit=5)
    assert summary_viz.to_dict()["name"] == "summary"
    assert summary_viz.raw_dict()["type"] == "summary"
    multi = (
        live_client.search
        .from_request({
            "version": 3,
            "types": [search_document.document_type],
        })
        .text(search_document.document_id)
        .selection(selection)
        .execute(
            SearchVisualization.summary(limit=5),
            SearchVisualization.facets(name="selection", mode="selection"),
            SearchVisualization.table(name="tabular", limit=5),
        )
    )
    assert _response_visualization_count(multi) >= 3
    visualization_names = _response_visualization_names(multi)
    if visualization_names:
        assert {"selection", "tabular"} <= visualization_names


def test_live_search_builder_snapshots_and_related_paths(
    live_client,
    search_document,
    secondary_search_document,
) -> None:
    spec = (
        live_client.search
        .types(search_document.document_type)
        .query(
            Q.ids((
                search_document.document_type,
                search_document.document_id,
            ))
        )
        .exclude(F.term("id", "missing-id"))
    )
    builder_payload = spec.to_dict()
    raw_payload = spec.raw_dict()
    assert builder_payload["types"] == [search_document.document_type]
    assert raw_payload["types"] == [search_document.document_type]
    assert raw_payload["query"] is not None
    assert raw_payload["filter"] is not None

    # Search.pattern() requires a fresh root: per-node query/filter go on the
    # pattern's start()/to() scopes (chaining onto `spec` raises SearchScopeError).
    pattern = (
        live_client.search
        .pattern()
        .start(search_document.document_type)
        .query(
            Q.ids((
                search_document.document_type,
                search_document.document_id,
            ))
        )
        .to(secondary_search_document.document_type)
        .query(Q.text(secondary_search_document.document_id))
        .within_hops(2)
    )
    pattern_payload = pattern.to_dict()
    assert pattern_payload["start"] is not None
    assert pattern_payload["end"] is not None
    assert pattern_payload["hop_limit"] == 2

    # connect_to runs on a clean spec: SAND rejects the snapshot-only
    # ``exclude(F.term("id", ...))`` clause with "invalid field" on some types.
    source = live_client.search.query(
        Q.ids((
            search_document.document_type,
            search_document.document_id,
        ))
    )
    try:
        related = source.connect_to(
            live_client.search.query(
                Q.ids((
                    secondary_search_document.document_type,
                    secondary_search_document.document_id,
                ))
            ),
            hops=2,
        )
    except SearchOperationError as exc:
        pytest.skip(f"tenant does not accept connect_to for this search shape: {exc}")
    assert related.to_dict()["count"] >= len(related.items)


def test_live_search_dsl_compound_geo_and_raw_request(
    live_client,
    search_document,
) -> None:
    raw_response = live_client.search.from_request({
        "version": 3,
        "query": {
            "type": "text",
            "language": "lucene",
            "text": search_document.document_id,
        },
    }).execute(SearchVisualization.summary(limit=5))
    assert _response_visualization_count(raw_response) >= 1
    assert (
        live_client.search.from_request({
            "version": 3,
            "query": {
                "type": "text",
                "language": "lucene",
                "text": search_document.document_id,
            },
        }).raw_dict()["query"]["text"]
        == search_document.document_id
    )

    results = live_client.search.text(search_document.document_id).summary(limit=5)
    compound_value = _first_compound_value(results)
    if compound_value is not None:
        compound_results = live_client.search.compound(compound_value).summary(limit=5)
        assert len(compound_results.items) >= 1
    terms_search = live_client.search.text(search_document.document_id).filter(
        F.terms("id", [search_document.document_id])
    )
    # ``Search.text`` is safe by default: Lucene metacharacters (the hyphens in
    # a UUID included) are escaped, so compare against the escaped form.
    expected_text = Q.safe_text(search_document.document_id).to_payload()["text"]
    assert terms_search.raw_dict()["query"]["text"] == expected_text
    assert terms_search.raw_dict()["filter"]["type"] == "terms"

    geo_filters = [
        F.geo_box(top_left=(-180.0, 90.0), bottom_right=(180.0, -90.0)),
        F.geo_radius(center=(0.0, 0.0), radius="20000km"),
        F.geo_polygon(
            (-180.0, -90.0),
            (-180.0, 90.0),
            (180.0, 90.0),
            (180.0, -90.0),
        ),
        F.geo_shape(
            relation="intersects",
            shape={
                "type": "envelope",
                "coordinates": [[-180.0, 90.0], [180.0, -90.0]],
            },
        ),
    ]
    successful_geo_filters = 0
    for geo_filter in geo_filters:
        try:
            live_client.search.text(search_document.document_id).filter(geo_filter).summary(limit=1)
        except SearchOperationError:
            continue
        successful_geo_filters += 1
    if successful_geo_filters == 0:
        pytest.skip("tenant does not accept the generic geo filters used by the live suite")


def _first_orderable_field(live_client: Any, entity_type_name: str, field_infos: Any) -> str | None:
    """The first field this tenant will actually order results by.

    SAND rejects an order on a field it does not hold with "the field does not
    exist", which is a different refusal from the one this test is about.
    Probing with the plain string form finds a field worth testing the other
    spellings against, instead of hard-coding a name no tenant has to provide.

    Args:
        live_client: The bound live client.
        entity_type_name: The entity type the corpus documents belong to.
        field_infos: Field metadata for that entity type.

    Returns:
        A field name SAND accepted an order on, or ``None`` when none did.
    """
    for name in field_infos:
        try:
            live_client.search.types(entity_type_name).sort(f"{name}:descending").summary(limit=1)
        except SearchOperationError:
            continue
        return cast(str, name)
    return None


def test_live_search_sort_is_accepted_through_every_scope_and_input(
    live_client: Any,
    search_corpus: Any,
    search_field_infos: Any,
) -> None:
    """A sort the tenant accepts, whichever way the caller spells it.

    SAND refuses an order entry carrying no ``entityType``. Offline tests can
    only prove the SDK emits the qualification; only a tenant proves the emitted
    request is one it will run.
    Each spelling below is the same sort, so all four must be accepted through
    both ways of scoping the search.
    """
    entity_type_name = search_corpus.entity_type_name
    # A tier-1 session falls back to whatever top-level type the tenant offers,
    # and some expose no readable field metadata at all. That is a different
    # situation from "nothing here is orderable", so say which one it was.
    if not search_field_infos:
        pytest.skip(f"entity type {entity_type_name!r} exposes no field metadata to order by")
    field = _first_orderable_field(live_client, entity_type_name, search_field_infos)
    if field is None:
        pytest.skip(f"no field on {entity_type_name!r} can be used to order results on this tenant")

    generated_order = VisualizationRequestOrder(
        type_="field",
        fields=[VisualizationRequestOrderField(name=field, direction="descending")],
    )
    spellings: dict[str, Any] = {
        "string": f"{field}:descending",
        "order-expr": Order.field(field, direction="descending"),
        "mapping": {"type": "field", "fields": [{"name": field, "direction": "descending"}]},
        "generated-model": generated_order,
    }

    for label, order_input in spellings.items():
        fluent = live_client.search.types(entity_type_name).sort(order_input)
        scoped_by_request = live_client.search.from_request({
            "version": 3,
            "types": [entity_type_name],
        }).sort(order_input)

        for scope, search in (("fluent", fluent), ("from_request", scoped_by_request)):
            # A tenant rejection arrives as SearchOperationError, so completing
            # the call is the assertion. The generated-model and from_request
            # cases used to send an entry with no entityType, and SAND refused
            # the whole search.
            results = search.summary(limit=5)
            assert results.offset == 0, f"{label} via {scope}"

    # The preview is the request that was just accepted, not a subset of it.
    previewed = (
        live_client.search
        .types(entity_type_name)
        .sort(spellings["string"])
        .preview()
        .body_model.to_dict()
    )
    assert previewed["visualizations"]["summary"]["order"]["fields"] == [
        {"name": field, "direction": "descending", "entityType": entity_type_name}
    ]


def test_live_search_network_terminals(search_document, live_client) -> None:
    """``vertex`` on an indexed document, ``edges`` on its type, ``centrality`` on a toy network."""
    vertex = live_client.search.vertex(
        type_name=search_document.document_type,
        identifier=search_document.document_id,
    )
    assert vertex is not None
    assert vertex.id == search_document.document_id
    assert vertex.type_name == search_document.document_type
    assert isinstance(vertex.to_dict(), dict)
    assert (
        live_client.search.vertex(type_name=search_document.document_type, identifier="sdt-missing")
        is None
    )

    # Scope the edge walk to the fixture document: `*` over a populated type timed
    # out on a data-heavy tenant (live, 2026-09-13).
    edges = (
        live_client.search
        .types(search_document.document_type)
        .query(Q.text(search_document.document_id))
        .edges(limit=5)
    )
    assert isinstance(edges, list)
    assert len(edges) <= 5
    for edge in edges[:1]:
        assert edge.id is not None
        assert isinstance(edge.to_dict(), dict)

    metrics = live_client.search.centrality(
        edges=[("e1", "a", "b"), ("e2", "b", "c"), ("e3", "c", "a")],
    )
    assert {row.id for row in metrics} == {"a", "b", "c"}
    for row in metrics:
        assert row.degree is not None
        assert isinstance(row.to_dict(), dict)


def test_live_search_runs_for_manifest_types(
    manifest_entity: str,
    live_client,
    fixture_map,
) -> None:
    """The fluent ``Search`` builder should execute for every manifest entity."""
    entity = fixture_map.entities[manifest_entity]
    if not entity.verified:
        pytest.skip(
            f"{entity.name}: manifest entity not verified on this tenant (tier < 2 session)"
        )
    try:
        snapshot = live_client.search.types(entity.name).execute(
            SearchVisualization.summary(limit=5),
        )
    except SVIError as exc:
        if not is_absence(exc):  # Only a missing index or no access skips
            raise
        pytest.skip(f"search not supported on {entity.name}: {exc}")
    # Don't assert containment — search backends index lazily, and any given
    # document may not be indexed at probe time. Protocol assertions only.
    assert snapshot is not None
    assert _response_visualization_count(snapshot) >= 1


# ──────────────────────────────────────────────────────────────────────────
# Text-query modes (the tier-3 synonym and phonetic matches are in
# test_search_modes_live.py)
# ──────────────────────────────────────────────────────────────────────────


def test_live_search_text_sends_and_echoes_modes(live_client, search_document) -> None:
    """A text search with modes succeeds; SAND echoes the modes it received."""
    spec = live_client.search.types(search_document.document_type).text(
        search_document.document_id, modes=["synonym"]
    )
    # The SDK puts "standard" first on its own.
    assert spec.raw_dict()["query"]["modes"] == ["standard", "synonym"]
    results = spec.summary(limit=5)
    assert results.total >= 0
    echoed = results.raw_dict().get("query")
    if isinstance(echoed, dict) and "modes" in echoed:
        # SAND echoes the modes in its own order (live: ["synonym", "standard"]).
        assert sorted(echoed["modes"]) == ["standard", "synonym"]

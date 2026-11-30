# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the final-audit search fixes.

Every test drives a real ``SVIClient`` through ``httpx2.MockTransport`` and
reads the body that reached the wire, so a defect the service fakes cannot
see (a body that is not JSON, a clause that was dropped) fails here.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._generated.sand.models.filter_type_range import FilterTypeRange
from sasvi._generated.sand.models.filter_type_terms import FilterTypeTerms
from sasvi._generated.sand.models.query_type_text import QueryTypeText
from sasvi._generated.sand.models.search_request import SearchRequest
from sasvi._generated.sand.models.selection import Selection
from sasvi._generated.sand.models.visualization_request_type_summary import (
    VisualizationRequestTypeSummary,
)
from sasvi._generated.sand.types import UNSET
from sasvi.auth import StaticTokenProvider
from sasvi.search import F, SelectionSpec
from sasvi.search._wire import _copy_model

Handler = Callable[[httpx2.Request], httpx2.Response]

_SUMMARY = {"visualizations": [{"type": "summary", "hitCount": 0, "results": []}]}


def _client(handler: Handler) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://svi.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )


def _recording(bodies: list[dict[str, Any]], response: dict[str, Any] = _SUMMARY) -> Handler:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.content:
            bodies.append(json.loads(request.content))
        return httpx2.Response(200, json=response)

    return handler


# ---------------------------------------------------------------------------
# A generated model with an unset optional field is sendable
# ---------------------------------------------------------------------------


def test_copy_model_keeps_the_unset_sentinel_and_is_independent() -> None:
    # copy.deepcopy duplicated UNSET, which to_dict() compares by identity.
    model = FilterTypeTerms(field="status", terms=["OPEN"])
    copied = _copy_model(model)
    assert copied is not model
    assert copied.object_type is UNSET
    copied.terms.append("CLOSED")
    assert model.terms == ["OPEN"]
    assert copied.to_dict() == {"field": "status", "terms": ["OPEN", "CLOSED"]}


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_generated_filter_with_unset_bound_reaches_the_wire(mode: str) -> None:
    # FilterTypeRange always has an unset bound, so it always crashed.
    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("alerts")
    search = search.filter(FilterTypeRange(field="score", gte=1.0))
    if mode == "sync":
        search.summary()
    else:
        asyncio.run(search.summary_async())
    assert bodies[0]["filter"] == {"type": "range", "field": "score", "gte": 1.0}


def test_generated_query_filter_and_selection_forms_serialize() -> None:
    # Every documented generated-model input form, through the wire.
    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("alerts")

    search.query(QueryTypeText(text="fraud")).summary()
    assert bodies[-1]["query"] == {"type": "text", "text": "fraud"}

    search.filter(F.query(QueryTypeText(text="fraud"))).summary()
    assert bodies[-1]["filter"] == {"type": "query", "query": {"type": "text", "text": "fraud"}}

    search.selection(SelectionSpec().filter(FilterTypeTerms(field="s", terms=["a"]))).summary()
    assert bodies[-1]["selection"] == {"filter": {"type": "terms", "field": "s", "terms": ["a"]}}

    search.selection(Selection(filter_=FilterTypeTerms(field="s", terms=["a"]))).summary()
    assert bodies[-1]["selection"] == {"filter": {"type": "terms", "field": "s", "terms": ["a"]}}

    search.text("x").execute(VisualizationRequestTypeSummary(type_="summary", limit=5))
    assert bodies[-1]["visualizations"] == {"summary": {"type": "summary", "limit": 5}}


def test_from_request_model_keeps_nested_discriminators() -> None:
    # from_dict(to_dict()) re-typed nested members as and/and.
    bodies: list[dict[str, Any]] = []
    request = SearchRequest(
        types=["alerts"],
        filter_=FilterTypeTerms(field="s", terms=["a"]),
        query=QueryTypeText(text="q"),
    )
    _client(_recording(bodies)).search.from_request(request).summary()
    assert bodies[0]["filter"] == {"type": "terms", "field": "s", "terms": ["a"]}
    assert bodies[0]["query"] == {"type": "text", "text": "q"}
    # The caller's model is not the builder's working copy.
    assert request.filter_.additional_properties == {}


def test_preview_and_raw_dict_of_a_generated_filter_carry_no_unset() -> None:
    # raw_dict() held Unset objects and to_curl() raised TypeError.
    search = _client(_recording([])).search.types("alerts")
    search = search.filter(FilterTypeTerms(field="s", terms=["a"]))
    assert json.loads(json.dumps(search.raw_dict()))["filter"] == {
        "type": "terms",
        "field": "s",
        "terms": ["a"],
    }
    preview = search.preview()
    assert "Unset" not in preview.to_curl()
    assert "Unset" not in preview.to_httpx()


def test_from_request_parsed_model_keeps_the_payload_discriminator() -> None:
    # SearchRequest.from_dict parses a nested text query as QueryTypeAnd;
    # the payload's own ``type`` must win over the class discriminator.
    bodies: list[dict[str, Any]] = []
    request = SearchRequest.from_dict({
        "types": ["alerts"],
        "query": {"type": "text", "language": "lucene", "text": "seeded"},
        "filter": {"type": "terms", "field": "s", "terms": ["a"]},
    })
    _client(_recording(bodies)).search.from_request(request).summary()
    assert bodies[0]["query"] == {"type": "text", "language": "lucene", "text": "seeded"}
    assert bodies[0]["filter"] == {"type": "terms", "field": "s", "terms": ["a"]}


# ---------------------------------------------------------------------------
# Path pagination must not depend on the server echoing start/limit
# ---------------------------------------------------------------------------


def _path_envelope_client(
    *, echo_limit: bool, echo_start: bool, total: int, requests: list[tuple[int, int]]
) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        start = int(request.url.params["start"])
        limit = int(request.url.params["limit"])
        requests.append((start, limit))
        body: dict[str, Any] = {
            "count": total,
            "items": [
                {"endpoints": [{"endpointType": "vertex", "type": "person", "id": f"v{i}"}]}
                for i in range(start, min(start + limit, total))
            ],
        }
        if echo_limit:
            body["limit"] = limit
        if echo_start:
            body["start"] = start
        return httpx2.Response(200, json=body)

    return _client(handler)


def test_path_results_paginate_without_echoed_limit() -> None:
    # The spec leaves ``limit`` optional; the requested value fills in.
    requests: list[tuple[int, int]] = []
    client = _path_envelope_client(echo_limit=False, echo_start=True, total=3, requests=requests)
    page = client.search.text("x").paths_from(("person", "1"), limit=1)
    assert page.limit == 1
    assert page.has_next is True
    ids = [p.head.id for p in page.iter_all() if p.head is not None]
    assert ids == ["v0", "v1", "v2"]
    assert requests == [(0, 1), (1, 1), (2, 1)]


def test_path_results_paginate_without_echoed_start() -> None:
    # An envelope without ``start`` used to re-request the page just read.
    requests: list[tuple[int, int]] = []
    client = _path_envelope_client(echo_limit=True, echo_start=False, total=14, requests=requests)
    page = client.search.text("x").paths_from(("person", "1"), start=10, limit=2)
    assert page.start == 10
    ids = [p.head.id for p in page.iter_all() if p.head is not None]
    assert ids == ["v10", "v11", "v12", "v13"]
    assert requests == [(10, 2), (12, 2)]


def test_path_results_paginate_without_echo_async() -> None:
    # Async twin, envelope with neither ``start`` nor ``limit``.
    requests: list[tuple[int, int]] = []
    client = _path_envelope_client(echo_limit=False, echo_start=False, total=3, requests=requests)

    async def _collect() -> tuple[tuple[int | None, int | None], list[str | None]]:
        page = await client.search.text("x").paths_from_async(("person", "1"), limit=1)
        ids = [p.head.id async for p in page.iter_all_async() if p.head is not None]
        return (page.start, page.limit), ids

    header, ids = asyncio.run(_collect())
    assert header == (0, 1)
    assert ids == ["v0", "v1", "v2"]
    assert requests == [(0, 1), (1, 1), (2, 1)]


def test_path_results_echo_wins_over_request() -> None:
    # A server that clamps ``limit`` is believed; the request only fills a gap.
    requests: list[tuple[int, int]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        start = int(request.url.params["start"])
        requests.append((start, int(request.url.params["limit"])))
        return httpx2.Response(
            200,
            json={
                "count": 3,
                "start": start,
                "limit": 2,
                "items": [
                    {"endpoints": [{"endpointType": "vertex", "type": "person", "id": f"v{i}"}]}
                    for i in range(start, min(start + 2, 3))
                ],
            },
        )

    page = _client(handler).search.text("x").paths_from(("person", "1"), limit=5)
    assert (page.start, page.limit) == (0, 2)
    assert [p.head.id for p in page.iter_all() if p.head is not None] == ["v0", "v1", "v2"]


# ---------------------------------------------------------------------------
# Fluent clauses narrow a seeded request instead of replacing it
# ---------------------------------------------------------------------------

_SEED = {
    "version": 3,
    "types": ["alerts"],
    "query": {"type": "text", "language": "lucene", "text": "seed"},
    "filter": {"type": "terms", "field": "status", "terms": ["OPEN"]},
}
_RISK = {"type": "terms", "field": "risk", "terms": ["HIGH"]}
_MORE = {"type": "text", "language": "lucene", "text": "more"}


def test_seeded_search_ands_filter_and_query_and_appends_types() -> None:
    # The seeded clauses were overwritten and the search widened silently.
    from sasvi.search import Q

    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.from_request(_SEED)
    narrowed = search.filter(F.term("risk", "HIGH")).query(Q.text("more")).types("cases")
    narrowed.summary()
    body = bodies[0]
    assert body["filter"] == {"type": "and", "filters": [_SEED["filter"], _RISK]}
    assert body["query"] == {"type": "and", "queries": [_SEED["query"], _MORE]}
    assert body["types"] == ["alerts", "cases"]
    assert narrowed.raw_dict() == {
        key: value for key, value in body.items() if key != "visualizations"
    }


def test_seeded_search_without_fluent_clauses_is_sent_as_is() -> None:
    # A bare seeded request is unchanged.
    bodies: list[dict[str, Any]] = []
    _client(_recording(bodies)).search.from_request(_SEED).summary()
    assert bodies[0]["filter"] == _SEED["filter"]
    assert bodies[0]["query"] == _SEED["query"]
    assert bodies[0]["types"] == ["alerts"]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_seeded_graph_and_path_bodies_keep_the_seeded_filter(mode: str) -> None:
    # around_graph and paths_from sent the fluent filter alone.
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        if request.url.path.endswith("/paths"):
            return httpx2.Response(200, json={"count": 0, "start": 0, "limit": 20, "items": []})
        return httpx2.Response(200, json={"vertices": [], "edges": []})

    search = _client(handler).search.from_request(_SEED).filter(F.term("risk", "HIGH"))
    expected = {"type": "and", "filters": [_SEED["filter"], _RISK]}
    if mode == "sync":
        search.around_graph()
        search.paths_from(("alerts", "a-1"))
    else:

        async def _run() -> None:
            await search.around_graph_async()
            await search.paths_from_async(("alerts", "a-1"))

        asyncio.run(_run())
    assert bodies[0]["filter"] == expected
    assert bodies[0]["vertexTypes"] == ["alerts"]
    assert bodies[1]["filter"] == expected
    # SAND answers 400 95363 to a start object sent with types or a query.
    assert not {"types", "query"} & set(bodies[1])


@pytest.mark.parametrize("filtered", [False, True])
@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_pattern_without_a_start_id_sends_a_query_and_the_request_version(
    mode: str, filtered: bool
) -> None:
    # Without the version SAND answers 400 95330, and without a query 400 95002.
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"count": 0, "start": 0, "limit": 20, "items": []})

    start = _client(handler).search.pattern().start("person")
    pattern = (start.filter(F.term("risk", "HIGH")) if filtered else start).to("alerts")
    if mode == "sync":
        pattern.find_paths()
    else:
        asyncio.run(pattern.find_paths_async())

    body = json.loads(requests[0].content)
    assert body["types"] == ["person"]
    assert body["query"] == {"type": "text", "language": "lucene", "text": "*:*"}
    assert ("filter" in body) is filtered
    assert requests[0].headers["Content-Type"] == (
        "application/vnd.sas.sand.paths.request+json;version=3"
    )


def test_pattern_refuses_a_seeded_search() -> None:
    # pattern() on a from_request(...) search silently dropped the request.
    from sasvi.errors import SearchScopeError

    search = _client(_recording([])).search.from_request(_SEED)
    with pytest.raises(SearchScopeError, match="fresh search"):
        search.pattern()


# ---------------------------------------------------------------------------
# A missing hit count is an error, not zero matches
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_count_refuses_a_hits_visualization_without_hit_count(mode: str) -> None:
    # count() answered 0, which reads as "no matches".
    from sasvi.errors import InvalidSearchQueryError

    search = _client(_recording([], {"visualizations": [{"type": "hits"}]})).search.text("x")
    with pytest.raises(InvalidSearchQueryError, match="hitCount"):
        if mode == "sync":
            search.count()
        else:
            asyncio.run(search.count_async())


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_count_reads_the_server_total(mode: str) -> None:
    response = {"visualizations": [{"type": "hits", "hitCount": 7}]}
    search = _client(_recording([], response)).search.text("x")
    assert (search.count() if mode == "sync" else asyncio.run(search.count_async())) == 7


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_pattern_count_refuses_a_collection_without_count(mode: str) -> None:
    # A count-less PathCollection was reported as zero paths.
    from sasvi.errors import InvalidSearchQueryError

    pattern = _client(_recording([], {"items": []})).search.pattern().start("a").to("b")
    with pytest.raises(InvalidSearchQueryError, match="no count"):
        if mode == "sync":
            pattern.count()
        else:
            asyncio.run(pattern.count_async())


# ---------------------------------------------------------------------------
# One walk policy for both result objects
# ---------------------------------------------------------------------------


def _hits_client(total: int | None, requests: list[tuple[int, int]]) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        block = body["visualizations"]["summary"]
        start, limit = int(block["start"]) - 1, int(block["limit"])
        requests.append((start, limit))
        upper = min(start + limit, total if total is not None else 100)
        results = [{"id": f"c-{i}", "type": "cases", "label": "C"} for i in range(start, upper)]
        summary: dict[str, Any] = {"type": "summary", "results": results}
        if total is not None:
            summary["hitCount"] = total
        return httpx2.Response(200, json={"visualizations": [summary]})

    return _client(handler)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_walk_from_a_later_offset_does_not_warn_falsely(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    # The short-of-total check counted from the walk's first page, so
    # summary(start=50).iter_all() on 100 hits warned "50 of 100".
    requests: list[tuple[int, int]] = []
    search = _hits_client(100, requests).search.text("x")
    with caplog.at_level("WARNING", logger="sasvi.search.results"):
        if mode == "sync":
            hits = list(search.summary(start=50, limit=50).iter_all())
        else:

            async def _run() -> list[Any]:
                page = await search.summary_async(start=50, limit=50)
                return [hit async for hit in page.iter_all_async()]

            hits = asyncio.run(_run())
    assert len(hits) == 50
    assert requests == [(50, 50)]
    assert "truncated" not in caplog.text


def test_walk_that_ends_short_warns_with_the_offset_reached(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A server that stops serving rows at 70 of 100 still warns.
    def handler(request: httpx2.Request) -> httpx2.Response:
        block = json.loads(request.content)["visualizations"]["summary"]
        start = int(block["start"]) - 1
        results = [{"id": f"c-{i}", "type": "cases"} for i in range(start, min(start + 10, 70))]
        return httpx2.Response(
            200, json={"visualizations": [{"type": "summary", "hitCount": 100, "results": results}]}
        )

    with caplog.at_level("WARNING", logger="sasvi.search.results"):
        hits = list(_client(handler).search.text("x").summary(start=50, limit=10).iter_all())
    assert len(hits) == 20
    assert "ended at offset 70 of 100 server-reported hits" in caplog.text


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_hits_total_below_rows_returned_falls_back_to_the_page_rule(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    # A page of 5 rows with hitCount 3 ended the walk silently; the shared
    # paginator warns and falls back to the short-page rule on the same input.
    requests: list[tuple[int, int]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        block = json.loads(request.content)["visualizations"]["summary"]
        start = int(block["start"]) - 1
        requests.append((start, int(block["limit"])))
        results = [{"id": f"c-{i}", "type": "cases"} for i in range(start, min(start + 5, 8))]
        return httpx2.Response(
            200, json={"visualizations": [{"type": "summary", "hitCount": 3, "results": results}]}
        )

    search = _client(handler).search.text("x")
    with caplog.at_level("WARNING", logger="sasvi.search.results"):
        if mode == "sync":
            page = search.summary(limit=5)
            assert page.has_next is True
            hits = list(page.iter_all())
        else:

            async def _run() -> list[Any]:
                page = await search.summary_async(limit=5)
                assert page.has_next is True
                return [hit async for hit in page.iter_all_async()]

            hits = asyncio.run(_run())
    assert len(hits) == 8
    assert requests == [(0, 5), (5, 5)]
    assert "reported a total of 3 below the 5 rows" in caplog.text


def test_path_count_below_rows_returned_falls_back_to_the_page_rule(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The path twin trusted an implausible count the same way.
    requests: list[tuple[int, int]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        start = int(request.url.params["start"])
        requests.append((start, int(request.url.params["limit"])))
        items = [
            {"endpoints": [{"endpointType": "vertex", "type": "person", "id": f"v{i}"}]}
            for i in range(start, min(start + 5, 8))
        ]
        return httpx2.Response(200, json={"count": 3, "start": start, "limit": 5, "items": items})

    with caplog.at_level("WARNING", logger="sasvi.search.results"):
        page = _client(handler).search.text("x").paths_from(("person", "1"), limit=5)
        assert page.has_next is True
        assert len(list(page.iter_all())) == 8
    assert requests == [(0, 5), (5, 5)]
    assert "Path page reported a total of 3 below the 5 rows" in caplog.text


def test_search_results_walk_stops_at_the_shared_page_cap() -> None:
    # The result objects now share the paginator's cap; this branch had no test.
    from types import SimpleNamespace

    from sasvi._generated.sand.models.search_response import SearchResponse
    from sasvi._service_utils import _DEFAULT_PAGE_CAP
    from sasvi.errors import IncompleteListingError
    from sasvi.search import SearchHit, SearchResults

    calls = {"n": 0}

    def page_at(start: int, limit: int) -> SearchResults:
        calls["n"] += 1
        hit = SearchHit(
            entity_type_name="cases",
            document_id=f"c-{start}",
            label="C",
            fields={},
            raw={},
            documents=SimpleNamespace(),
            alerts=SimpleNamespace(),
        )
        return SearchResults(
            items=[hit],
            total=1,
            raw=SearchResponse.from_dict({}),
            offset=start,
            limit=limit,
            source=SimpleNamespace(summary=page_at),
        )

    with pytest.raises(IncompleteListingError) as excinfo:
        list(page_at(0, 1).iter_all())
    assert excinfo.value.reason == "page_cap"
    assert excinfo.value.next_start == _DEFAULT_PAGE_CAP
    assert calls["n"] == _DEFAULT_PAGE_CAP + 1


def test_path_results_walk_stops_at_the_shared_page_cap() -> None:
    # Async twin of the cap, on the path result object.
    from sasvi._generated.sand.models.path_collection import PathCollection
    from sasvi._service_utils import _DEFAULT_PAGE_CAP
    from sasvi.errors import IncompleteListingError
    from sasvi.search import PathEndpoint, PathResult, PathResults

    calls = {"n": 0}

    async def page_at(*, start: int) -> PathResults:
        calls["n"] += 1
        endpoint = PathEndpoint({"endpointType": "vertex", "type": "p", "id": f"v{start}"})
        return PathResults(
            items=[PathResult(endpoints=[endpoint], raw={})],
            count=None,
            start=start,
            limit=1,
            raw=PathCollection.from_dict({}),
            anext_fetcher=page_at,
        )

    async def _run() -> None:
        first = await page_at(start=0)
        async for _ in first.iter_all_async():
            pass

    with pytest.raises(IncompleteListingError) as excinfo:
        asyncio.run(_run())
    assert excinfo.value.reason == "page_cap"
    assert excinfo.value.next_start == _DEFAULT_PAGE_CAP
    assert calls["n"] == _DEFAULT_PAGE_CAP + 1


# ---------------------------------------------------------------------------
# None and bare strings are refused as terms
# ---------------------------------------------------------------------------


def test_terms_filters_refuse_none_bare_strings_and_empty_sequences() -> None:
    # These built filters that read right and matched nothing.
    from sasvi.errors import InvalidSearchInputError
    from sasvi.search import field

    with pytest.raises(InvalidSearchInputError, match="None"):
        F.term("x", None)
    with pytest.raises(InvalidSearchInputError, match="None"):
        _ = field("x") == None  # noqa: E711 - the operator is the API under test
    with pytest.raises(InvalidSearchInputError, match="single string"):
        field("x").in_("abc")
    with pytest.raises(InvalidSearchInputError, match="single string"):
        F.terms("x", "abc")
    with pytest.raises(InvalidSearchInputError, match="at least one value"):
        field("x").in_([])
    with pytest.raises(InvalidSearchInputError, match="at least one value"):
        F.terms("x", ())
    with pytest.raises(InvalidSearchInputError, match="None"):
        F.terms("x", ["a", None])
    assert F.terms("x", ("a", 1, True)).to_payload() == {
        "type": "terms",
        "field": "x",
        "terms": ["a", "1", "true"],
    }


# ---------------------------------------------------------------------------
# Page bounds are checked locally on every single-page terminal
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("start", "limit", "message"),
    [
        (-1, 5, "start must be 0 or greater"),
        (0, 0, "limit must be greater than 0"),
        (0, -5, "limit"),
    ],
)
def test_hit_terminals_refuse_bad_page_bounds(start: int, limit: int, message: str) -> None:
    # summary(start=-1) sent wire start 0; limit=0 and -5 went out as given.
    from sasvi.errors import InvalidSearchInputError

    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.text("x")
    with pytest.raises(InvalidSearchInputError, match=message):
        search.summary(start=start, limit=limit)
    with pytest.raises(InvalidSearchInputError, match=message):
        search.table(start=start, limit=limit)
    with pytest.raises(InvalidSearchInputError, match=message):
        asyncio.run(search.summary_async(start=start, limit=limit))
    assert bodies == []


def test_iter_refuses_a_non_positive_page_size() -> None:
    # iter(page_size=0) sent limit 0 and walked whatever SAND served.
    from sasvi.errors import InvalidSearchInputError

    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.text("x")
    with pytest.raises(InvalidSearchInputError, match="limit must be greater than 0"):
        list(search.iter(page_size=0))

    async def _run() -> None:
        async for _ in search.iter_async(page_size=-1):
            pass

    with pytest.raises(InvalidSearchInputError, match="limit must be greater than 0"):
        asyncio.run(_run())
    assert bodies == []


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_edge_and_path_terminals_refuse_bad_page_bounds(mode: str) -> None:
    # edges(start=-3, limit=0) and the path terminals were sent as given.
    from sasvi.errors import InvalidSearchInputError
    from sasvi.search import Q

    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.query(Q.text("x")).types("person")
    pattern = search._root().pattern().start("person").to("person")
    calls: list[Any] = [
        lambda: search.edges(start=-3, limit=0),
        lambda: search.paths_from(("person", "1"), start=-1),
        lambda: search.connect_to(Q.text("y"), limit=0),
        lambda: pattern.find_paths(limit=0),
    ]
    if mode == "async":
        calls = [
            lambda: asyncio.run(search.edges_async(start=-3, limit=0)),
            lambda: asyncio.run(search.paths_from_async(("person", "1"), start=-1)),
            lambda: asyncio.run(search.connect_to_async(Q.text("y"), limit=0)),
            lambda: asyncio.run(pattern.find_paths_async(limit=0)),
        ]
    for call in calls:
        with pytest.raises(InvalidSearchInputError, match="must be"):
            call()
    assert bodies == []


# ---------------------------------------------------------------------------
# One order coercer, and entityType qualification on execute()
# ---------------------------------------------------------------------------


def test_visualization_order_accepts_every_sort_input_and_is_type_qualified() -> None:
    # Order.field(...) and "x:desc" were refused here, and the entityType
    # qualification of order entries only ran through Search.sort().
    from sasvi.search import Order, SearchVisualization

    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("alerts").text("x")
    qualified = {
        "type": "field",
        "fields": [{"name": "score", "direction": "ascending", "entityType": "alerts"}],
    }

    search.execute(SearchVisualization.summary(order=Order.field("score")))
    assert bodies[-1]["visualizations"]["summary"]["order"] == qualified

    search.execute(SearchVisualization.table(order="score"))
    assert bodies[-1]["visualizations"]["table"]["order"] == qualified

    search.execute(
        SearchVisualization.summary(order={"type": "field", "fields": [{"field": "score"}]})
    )
    assert bodies[-1]["visualizations"]["summary"]["order"] == {
        "type": "field",
        "fields": [{"field": "score", "entityType": "alerts"}],
    }

    # A multi-type search leaves an unqualified entry alone: only the caller knows the type.
    bodies.clear()
    _client(_recording(bodies)).search.types("alerts", "cases").text("x").execute(
        SearchVisualization.summary(order=Order.field("score", entity_type="cases"))
    )
    assert bodies[-1]["visualizations"]["summary"]["order"]["fields"][0]["entityType"] == "cases"


# ---------------------------------------------------------------------------
# A facet bucket that cannot be snapshotted is logged, not swallowed
# ---------------------------------------------------------------------------


def test_facet_bucket_snapshot_failure_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    # The bucket's raw snapshot silently became {}.
    from sasvi.search._responses import _facet_bucket_raw

    class BrokenBucket:
        def to_dict(self) -> dict[str, Any]:
            raise ValueError("string bound")

    with caplog.at_level("WARNING", logger="sasvi.search._responses"):
        assert _facet_bucket_raw(BrokenBucket()) == {}
    assert "Facet bucket of type BrokenBucket could not be snapshotted" in caplog.text
    assert "ValueError: string bound" in caplog.text


# ---------------------------------------------------------------------------
# PathEndpoint validity is a datetime like Vertex and Edge
# ---------------------------------------------------------------------------


def test_path_endpoint_validity_is_parsed_like_a_vertex() -> None:
    # valid_from was a str on a path endpoint and a datetime on a vertex.
    from datetime import datetime, timezone

    from sasvi.errors import MalformedResponseError
    from sasvi.search import PathEndpoint

    endpoint = PathEndpoint({
        "endpointType": "vertex",
        "type": "person",
        "id": "p-1",
        "validFrom": "2024-01-01T00:00:00Z",
        "validTo": "2030-06-01T12:30:00+00:00",
    })
    assert endpoint.valid_from == datetime(2024, 1, 1, tzinfo=timezone.utc)
    assert endpoint.valid_to == datetime(2030, 6, 1, 12, 30, tzinfo=timezone.utc)
    assert PathEndpoint({"id": "p-2"}).valid_from is None
    assert PathEndpoint({"id": "p-2"}).valid_to is None
    with pytest.raises(MalformedResponseError, match="not an ISO 8601 timestamp"):
        _ = PathEndpoint({"validFrom": "yesterday"}).valid_from


def test_search_query_model_is_importable_from_the_package() -> None:
    # C6b-10: the API reference documents the alias; it was not exported.
    from sasvi.search import SearchQueryModel

    assert "SearchQueryModel" in __import__("sasvi.search", fromlist=["__all__"]).__all__
    assert SearchQueryModel is not None

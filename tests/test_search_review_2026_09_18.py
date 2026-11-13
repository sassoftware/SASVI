# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the 2026-09-18 search review.

- A one-hop ``pattern().find_paths()`` result can fetch its next page,
  ``PatternNodeScope.find_paths`` names its keywords, and ``PatternEdgeScope``
  is no longer a public name.
- The ``sasvi._document_runtime_impl`` re-export shim is deleted.
- ``Search.text`` neutralizes bare ``AND``/``OR``/``NOT``, and
  ``FieldExpr.contains_query`` refuses a field name that carries query syntax.
- A page the service refuses deep into ``iter_all`` raises
  ``IncompleteListingError`` with the offset to resume from.
"""

from __future__ import annotations

import asyncio
import importlib
import inspect
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi.search
from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import IncompleteListingError, InvalidSearchQueryError, SVIError
from sasvi.search import PatternNodeScope, Q, SearchPattern, field

Handler = Callable[[httpx2.Request], httpx2.Response]


def _search(handler: Handler) -> Any:
    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://svi.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )
    return client.search


def _path(identifier: str) -> dict[str, Any]:
    return {"endpoints": [{"type": "person", "id": identifier}]}


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_one_hop_pattern_walks_to_the_second_page(mode: str) -> None:
    """A full first page of one-hop paths is followed by a request for the next one."""
    starts: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path.endswith("/paths")
        start = int(request.url.params["start"])
        starts.append(start)
        ids = ["p0", "p1"] if start == 0 else ["p2"]
        return httpx2.Response(
            200,
            json={"count": 3, "start": start, "limit": 2, "items": [_path(i) for i in ids]},
        )

    scope = _search(handler).pattern().start("person").to("account")

    async def _walk_async() -> list[Any]:
        first = await scope.find_paths_async(limit=2)
        return [path async for path in first.iter_all_async()]

    if mode == "sync":
        paths = list(scope.find_paths(limit=2).iter_all())
    else:
        paths = asyncio.run(_walk_async())

    assert starts == [0, 2]
    assert len(paths) == 3


def test_pattern_node_scope_find_paths_names_its_keywords() -> None:
    """The scope forwards the same keywords the pattern accepts, by name."""
    expected = list(inspect.signature(SearchPattern.find_paths).parameters)
    assert expected == ["self", "start", "limit", "edge_expansion_limit", "expansion_limit"]
    for name in ("find_paths", "find_paths_async"):
        signature = inspect.signature(getattr(PatternNodeScope, name))
        assert list(signature.parameters) == expected
        assert all(
            parameter.kind is not inspect.Parameter.VAR_KEYWORD
            for parameter in signature.parameters.values()
        )


def test_pattern_node_scope_forwards_each_keyword_to_the_wire() -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.update(request.url.params)
        json.loads(request.content)
        return httpx2.Response(200, json={"count": 0, "start": 4, "limit": 3, "items": []})

    scope = _search(handler).pattern().start("person").to("account")
    scope.find_paths(start=4, limit=3, edge_expansion_limit=7, expansion_limit=9)

    assert seen["start"] == "4"
    assert seen["limit"] == "3"
    assert seen["edgeExpansionLimit"] == "7"
    assert seen["expansionLimit"] == "9"


def test_pattern_edge_scope_is_not_a_public_name() -> None:
    """Both ``edge()`` methods raised unconditionally, so the scope was unreachable."""
    assert "PatternEdgeScope" not in sasvi.search.__all__
    assert not hasattr(sasvi.search, "PatternEdgeScope")
    assert not hasattr(SearchPattern, "edge")
    assert not hasattr(PatternNodeScope, "edge")


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------


def test_document_runtime_impl_shim_is_gone() -> None:
    """Nothing in ``src`` imported the shim, and tests patched loggers through it."""
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("sasvi._document_runtime_impl")


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------


def _summary_bodies(build: Callable[[Any], Any], mode: str) -> list[dict[str, Any]]:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return httpx2.Response(
            200,
            json={
                "visualizations": {
                    "summary": {"type": "summary", "count": 0, "start": 0, "limit": 50}
                }
            },
        )

    built = build(_search(handler))
    if mode == "sync":
        built.summary()
    else:
        asyncio.run(built.summary_async())
    return bodies


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("x NOT y", 'x "NOT" y'),
        ("x AND y", 'x "AND" y'),
        ("OR", '"OR"'),
        ("a  OR\tb", 'a  "OR"\tb'),
        ("NOT x", '"NOT" x'),
        ("x and y", "x and y"),
        ("ANDROID ORDER NOTE", "ANDROID ORDER NOTE"),
        ("a:b NOT (c)", 'a\\:b "NOT" \\(c\\)'),
    ],
    ids=["not", "and", "or-alone", "whitespace-kept", "leading", "lowercase", "prefix", "mixed"],
)
def test_search_text_sends_boolean_keywords_as_literal_terms(
    text: str, expected: str, mode: str
) -> None:
    """``x NOT y`` used to exclude ``y`` although ``Search.text`` promises a literal match."""
    bodies = _summary_bodies(lambda search: search.text(text), mode)

    assert bodies[0]["query"] == {"type": "text", "language": "lucene", "text": expected}


def test_safe_text_matches_search_text() -> None:
    assert Q.safe_text("x OR y").to_payload()["text"] == 'x "OR" y'


@pytest.mark.parametrize(
    "name",
    ["name:* OR secret", "name) OR (x", "", " name", "na me", "-name", "name*", 'na"me'],
)
def test_contains_query_refuses_a_field_name_with_query_syntax(name: str) -> None:
    with pytest.raises(InvalidSearchQueryError, match="field name"):
        field(name).contains_query("x")
    with pytest.raises(InvalidSearchQueryError, match="field name"):
        field(name).contains_query(Q.text("x*"))


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("name", ["name", "priority_cd", "_type", "address.city", "risk-score"])
def test_contains_query_sends_a_plain_field_name(name: str, mode: str) -> None:
    bodies = _summary_bodies(
        lambda search: search.filter(field(name).contains_query("x OR y")), mode
    )

    assert bodies[0]["filter"]["query"]["text"] == f'{name}:("x OR y")'


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------

_WINDOW = 100
_REFUSAL = {
    "message": f"Result window is too large, from + size must be at most [{_WINDOW}]",
    "httpStatusCode": 400,
}


def _windowed_handler(starts: list[int], *, refusal_status: int = 400) -> Handler:
    """Serve 50-row pages of a 100000-row result and refuse any page past row 100."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/searches"):
            spec = json.loads(request.content)["visualizations"]["summary"]
            start, limit = spec["start"] - 1, spec["limit"]
        else:
            start, limit = int(request.url.params["start"]), int(request.url.params["limit"])
        starts.append(start)
        if start + limit > _WINDOW:
            return httpx2.Response(
                refusal_status, json={**_REFUSAL, "httpStatusCode": refusal_status}
            )
        if request.url.path.endswith("/searches"):
            rows = [
                {"id": str(i), "type": "case", "title": f"t{i}", "fields": []}
                for i in range(start, start + limit)
            ]
            summary = {
                "type": "summary",
                "start": start + 1,
                "limit": limit,
                "hitCount": 100000,
                "results": rows,
            }
            return httpx2.Response(200, json={"version": 3, "visualizations": {"summary": summary}})
        paths = [_path(str(i)) for i in range(start, start + limit)]
        return httpx2.Response(
            200, json={"count": 100000, "start": start, "limit": limit, "items": paths}
        )

    return handler


def _walk(kind: str, mode: str, handler: Handler) -> tuple[int, BaseException | None]:
    """Walk every page and return how many rows arrived and what ended the walk."""
    search = _search(handler)
    seen = 0

    async def _walk_async() -> None:
        nonlocal seen
        if kind == "hits":
            first = await search.text("x").summary_async(limit=50)
        else:
            first = await search.pattern().start("person").to("account").find_paths_async(limit=50)
        async for _ in first.iter_all_async():
            seen += 1

    def _walk_sync() -> None:
        nonlocal seen
        if kind == "hits":
            first = search.text("x").summary(limit=50)
        else:
            first = search.pattern().start("person").to("account").find_paths(limit=50)
        for _ in first.iter_all():
            seen += 1

    try:
        if mode == "sync":
            _walk_sync()
        else:
            asyncio.run(_walk_async())
    except SVIError as exc:
        return seen, exc
    return seen, None


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("kind", ["hits", "paths"])
def test_a_refused_deep_page_reports_where_the_walk_stopped(kind: str, mode: str) -> None:
    starts: list[int] = []

    seen, error = _walk(kind, mode, _windowed_handler(starts))

    assert starts == [0, 50, 100]
    assert seen == 100
    assert isinstance(error, IncompleteListingError)
    assert error.reason == "server_rejected_offset"
    assert error.next_start == 100
    assert error.pages_fetched == 2
    assert error.partial == ()
    assert error.server_total == 100000
    assert isinstance(error.__cause__, SVIError)
    assert error.__cause__.status_code == 400
    assert "Result window is too large" in str(error.__cause__)


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("kind", ["hits", "paths"])
def test_a_refused_first_page_propagates_unchanged(kind: str, mode: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(400, json={"message": "bad query", "httpStatusCode": 400})

    seen, error = _walk(kind, mode, handler)

    assert seen == 0
    assert error is not None
    assert not isinstance(error, IncompleteListingError)
    assert error.status_code == 400


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("kind", ["hits", "paths"])
def test_a_forbidden_deep_page_is_not_reported_as_an_offset_refusal(kind: str, mode: str) -> None:
    starts: list[int] = []

    seen, error = _walk(kind, mode, _windowed_handler(starts, refusal_status=403))

    assert seen == 100
    assert error is not None
    assert not isinstance(error, IncompleteListingError)
    assert error.status_code == 403

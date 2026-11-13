# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for SAND text-query modes (synonym and phonetic search).

The wire tests drive a real ``SVIClient`` through ``httpx2.MockTransport`` and
read the body that reached the server, so a ``modes`` list dropped by the
generated request models fails here.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any, get_args

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import InvalidSearchInputError
from sasvi.search import Q, SearchMode, TextQueryExpr, field
from sasvi.types import SearchMode as TypesSearchMode

Handler = Callable[[httpx2.Request], httpx2.Response]

_SUMMARY = {"visualizations": [{"type": "summary", "hitCount": 1, "results": []}]}
_HITS = {"visualizations": [{"type": "hits", "hitCount": 1}]}
_HIGHLIGHT = {"version": 1, "type": "person", "id": "p-1"}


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


def _recording(bodies: list[dict[str, Any]]) -> Handler:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.content:
            body = json.loads(request.content)
            bodies.append(body)
            if "visualizations" in body:
                kinds = [item.get("type") for item in body["visualizations"].values()]
                return httpx2.Response(200, json=_HITS if kinds == ["hits"] else _SUMMARY)
        return httpx2.Response(200, json=_HIGHLIGHT)

    return handler


# ---------------------------------------------------------------------------
# The query model
# ---------------------------------------------------------------------------


def test_search_mode_alias_lists_the_three_modes() -> None:
    assert get_args(SearchMode) == ("standard", "synonym", "phonetic")
    assert get_args(TypesSearchMode) == get_args(SearchMode)


@pytest.mark.parametrize(
    "query",
    [
        Q.text("fraud"),
        Q.safe_text("fraud"),
        Q.text("fraud", modes=None),
        TextQueryExpr("fraud"),
    ],
)
def test_payload_has_no_modes_key_by_default(query: Any) -> None:
    assert query.to_payload() == {"type": "text", "language": "lucene", "text": "fraud"}
    assert "modes" not in query.to_dict()


def test_modes_put_standard_first_then_keep_order_without_duplicates() -> None:
    query = Q.text("fraud", modes=["synonym", "standard", "synonym", "phonetic"])
    assert query.to_payload() == {
        "type": "text",
        "language": "lucene",
        "text": "fraud",
        "modes": ["standard", "synonym", "phonetic"],
    }
    assert query.to_dict()["modes"] == ("standard", "synonym", "phonetic")


@pytest.mark.parametrize(
    ("modes", "expected"),
    [
        (["synonym"], ["standard", "synonym"]),
        (["phonetic"], ["standard", "phonetic"]),
        (["standard"], ["standard"]),
        (["phonetic", "synonym"], ["standard", "phonetic", "synonym"]),
        (["standard", "synonym", "phonetic"], ["standard", "synonym", "phonetic"]),
    ],
)
@pytest.mark.parametrize("builder", ["text", "safe_text"])
def test_standard_is_always_included(builder: str, modes: list[str], expected: list[str]) -> None:
    # Without "standard", SAND searched only the fields carrying the synonym or
    # phonetic feature, and phonetic-only lost stemming and wildcards (live,
    # 2026-10-20), so the SDK always sends it.
    assert getattr(Q, builder)("x", modes=modes).to_payload()["modes"] == expected


def test_modes_accept_any_iterable() -> None:
    query = Q.text("x", modes=(mode for mode in ["phonetic", "phonetic"]))
    assert query.to_payload()["modes"] == ["standard", "phonetic"]


def test_safe_text_escapes_and_keeps_modes() -> None:
    payload = Q.safe_text("a:b", modes=["synonym"]).to_payload()
    assert payload["text"] == "a\\:b"
    assert payload["modes"] == ["standard", "synonym"]


@pytest.mark.parametrize(
    "modes",
    [["bogus"], ["synonym", "bogus"], [], (), "synonym", [None], ["SYNONYM"]],
)
@pytest.mark.parametrize("builder", ["text", "safe_text"])
def test_unknown_empty_or_bare_string_modes_are_rejected(builder: str, modes: Any) -> None:
    with pytest.raises(InvalidSearchInputError):
        getattr(Q, builder)("x", modes=modes)


def test_search_text_rejects_bad_modes_before_any_request() -> None:
    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("person")
    with pytest.raises(InvalidSearchInputError):
        search.text("x", modes=["bogus"])
    with pytest.raises(InvalidSearchInputError):
        search.text("x", modes=[])
    assert bodies == []


def test_direct_construction_validates_modes() -> None:
    assert TextQueryExpr("x", modes=("synonym", "synonym")).modes == ("standard", "synonym")
    with pytest.raises(InvalidSearchInputError):
        TextQueryExpr("x", modes=("bogus",))  # type: ignore[arg-type]
    with pytest.raises(InvalidSearchInputError):
        TextQueryExpr("x", modes=[])  # type: ignore[arg-type]


def test_contains_query_keeps_modes_and_language() -> None:
    query = Q.text("smyth", modes=["standard", "phonetic"])
    assert isinstance(query, TextQueryExpr)
    payload = field("bio").contains_query(query).to_payload()
    assert payload == {
        "type": "query",
        "query": {
            "type": "text",
            "language": "lucene",
            "text": "bio:(smyth)",
            "modes": ["standard", "phonetic"],
        },
    }
    # A plain string still sends no modes.
    assert "modes" not in field("bio").contains_query("smyth").to_payload()["query"]


def test_compound_query_keeps_each_childs_modes() -> None:
    query = Q.text("zqxbeta", modes=["synonym"]) & Q.text("smyth", modes=["phonetic"])
    query = query & Q.text("plain")
    payload = query.to_payload()
    children = payload["queries"]
    flat: list[dict[str, Any]] = []
    for child in children:
        flat.extend(child["queries"] if child["type"] == "and" else [child])
    by_text = {child["text"]: child for child in flat}
    assert by_text["zqxbeta"]["modes"] == ["standard", "synonym"]
    assert by_text["smyth"]["modes"] == ["standard", "phonetic"]
    assert "modes" not in by_text["plain"]


# ---------------------------------------------------------------------------
# The wire
# ---------------------------------------------------------------------------


def test_count_and_summary_send_the_modes() -> None:
    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("person").text("y", modes=["synonym"])
    assert search.count() == 1
    search.summary()
    assert len(bodies) == 2
    for body in bodies:
        assert body["query"] == {
            "type": "text",
            "language": "lucene",
            "text": "y",
            "modes": ["standard", "synonym"],
        }


def test_async_summary_sends_the_modes() -> None:
    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("person").text("y", modes=["phonetic"])
    asyncio.run(search.summary_async())
    assert bodies[0]["query"]["modes"] == ["standard", "phonetic"]


def test_search_without_modes_sends_the_old_wire_shape() -> None:
    bodies: list[dict[str, Any]] = []
    _client(_recording(bodies)).search.types("person").text("y").summary()
    assert bodies[0]["query"] == {"type": "text", "language": "lucene", "text": "y"}


def test_preview_carries_the_modes() -> None:
    search = _client(_recording([])).search.types("person").text("y", modes=["synonym"])
    assert search.raw_dict()["query"]["modes"] == ["standard", "synonym"]
    assert '"modes"' in search.preview().to_curl()


def test_highlighting_body_carries_the_modes() -> None:
    bodies: list[dict[str, Any]] = []
    search = _client(_recording(bodies)).search.types("person")
    search = search.query(Q.text("zqxbeta", modes=["standard", "synonym"]))
    search.explain_match(("person", "p-1"))
    assert bodies[-1]["query"]["modes"] == ["standard", "synonym"]
    preview = search.explain_match_preview(
        ("person", "p-1"), query=Q.text("smyth", modes=["phonetic"])
    )
    assert preview.body_dict is not None
    assert preview.body_dict["query"]["modes"] == ["standard", "phonetic"]

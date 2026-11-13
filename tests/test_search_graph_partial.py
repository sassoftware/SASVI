# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A graph SAND answers with 206 is still a graph.

SAND answers ``POST /graphs`` with 206 when it builds the graph but cancels the
metrics calculation because the graph is too large (error 95232). The body holds
every vertex and edge plus an ``errors`` list. Seen on SAS Viya Stable 2026.10.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import httpx2

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider

Handler = Callable[[httpx2.Request], httpx2.Response]

_CANCELLED = {
    "errorCode": 95232,
    "message": (
        "The graph metrics calculation was cancelled because there were too many objects "
        "to process."
    ),
    "id": "7da9bd00-6976-44f4-a4a3-58a4ed2a1770",
    "links": [],
    "version": 2,
    "httpStatusCode": 206,
}
_PARTIAL_GRAPH = {
    "counts": {"vertices": 1, "edges": 0},
    "vertices": [
        {
            "vertexType": "Extended",
            "type": "supplier",
            "id": "S-1",
            "typeLabel": "Supplier",
            "label": "Example Supplier",
            "fields": [],
            "selected": False,
        }
    ],
    "edges": [],
    "expansionLimit": 2000,
    "errors": [_CANCELLED],
}


def _client(status: int, payload: dict[str, object]) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            status,
            json=payload,
            headers={"Content-Type": "application/vnd.sas.sand.graph+json;version=2"},
        )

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


def test_a_206_graph_returns_the_vertices_and_the_cancelled_work() -> None:
    graph = _client(206, _PARTIAL_GRAPH).search.types("supplier").text("Example").around_graph()

    assert [vertex.id for vertex in graph.vertices] == ["S-1"]
    assert [error.error_code for error in graph.errors] == [95232]


def test_a_206_traversal_returns_the_graph() -> None:
    search = _client(206, _PARTIAL_GRAPH).search.types("supplier").text("Example")

    graph = asyncio.run(search.expand_graph_async(depth=2))

    assert [vertex.id for vertex in graph.vertices] == ["S-1"]
    assert len(graph.errors) == 1


def test_a_complete_graph_has_no_errors() -> None:
    complete = {key: value for key, value in _PARTIAL_GRAPH.items() if key != "errors"}

    graph = _client(200, complete).search.types("supplier").text("Example").around_graph()

    assert graph.errors == []

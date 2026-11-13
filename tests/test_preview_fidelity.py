# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A preview shows the request the SDK would send, and its snippet runs.

Three gaps: the httpx2 snippet wrote JSON ``true``/``null`` into Python, so it
compiled and then raised ``NameError``; only a dict body was captured, so a JSON
Patch array or a raw ``content=`` body vanished; and the query string of the URL
was dropped while a list parameter became one value.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._preview import RequestPreview
from sasvi.auth import StaticTokenProvider


@pytest.fixture
def client() -> SVIClient:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={}))
    return SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("t"),
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _run_snippet(snippet: str) -> dict[str, Any]:
    recorded: dict[str, Any] = {}

    def post(url: str, **kwargs: Any) -> Any:
        recorded.update(url=url, **kwargs)
        return type("R", (), {"raise_for_status": lambda self: None, "json": lambda self: {}})()

    fake_httpx = type("FakeHttpx", (), {"post": staticmethod(post)})
    exec(  # noqa: S102 - running the rendered snippet is the point of the test
        snippet.replace("import httpx2\n", "").replace("import os\n", ""),
        {"httpx2": fake_httpx, "os": type("O", (), {"environ": {"SASVI_ACCESS_TOKEN": "t"}})},
    )
    return recorded


def test_the_httpx_snippet_runs_with_booleans_and_null(client: SVIClient) -> None:
    body = {"a": True, "b": None, "c": [1, {"d": False}]}
    preview = client.preview(client.custom.post, "/x", json=body, params={"flag": True})
    recorded = _run_snippet(preview.to_httpx())
    assert recorded["json"] == body


def test_a_json_array_body_is_captured_and_rendered(client: SVIClient) -> None:
    patch = [{"op": "replace", "path": "/fieldValues/a", "value": 1}]
    preview = client.preview(client.custom.patch, "/x", json=patch)
    assert preview.body_json == patch
    assert preview.body_dict is None
    assert json.loads(preview.to_curl().split("<<'JSON'\n")[1].rsplit("\nJSON", 1)[0]) == patch


def test_a_raw_content_body_is_captured(client: SVIClient) -> None:
    preview = client.preview(
        client.custom.post, "/x", content=b"a,b\n1,2", headers={"Content-Type": "text/csv"}
    )
    assert preview.body_content == b"a,b\n1,2"
    assert "a,b\n1,2" in preview.to_curl()


def test_a_json_content_body_is_read_as_json(client: SVIClient) -> None:
    preview = client.preview(
        client.custom.post,
        "/x",
        content=b'{"a": 1}',
        headers={"Content-Type": "application/json"},
    )
    assert preview.body_json == {"a": 1}


@pytest.mark.parametrize(
    ("url", "params"),
    [
        ("/x?a=1&b=2", None),
        ("/x", {"c": [1, 2]}),
        # HTTPX replaces the URL's own query when params are given.
        ("/x?a=1", {"c": [1, 2]}),
    ],
)
def test_the_preview_query_is_the_query_httpx_sends(url: str, params: Any) -> None:
    sent: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return httpx2.Response(200, json={})

    with SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("t"),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    ) as client:
        preview = client.preview(client.custom.get, url, params=params)
        client.custom.get(url, params=params)
    assert preview.url == str(sent[0].url)


def test_a_preview_built_with_only_body_dict_still_renders_it() -> None:
    preview = RequestPreview(method="POST", base_url="https://h", path="/x", body_dict={"a": 1})
    assert preview.body_json == {"a": 1}
    assert '"a": 1' in preview.to_curl()


# ---------------------------------------------------------------------------
# The preview carries the client's own headers and every body kind
# ---------------------------------------------------------------------------


class _Recorder:
    """Keeps the last request that reached the transport."""

    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return httpx2.Response(200, json={})


def _recording_client(recorder: _Recorder) -> SVIClient:
    transport = httpx2.MockTransport(recorder)
    return SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("t"),
        default_headers={"X-Tenant": "acme"},
        user_agent="fidelity/1.0",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _lower(headers: Any) -> dict[str, str]:
    return {str(key).lower(): str(value) for key, value in dict(headers).items()}


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_preview_carries_the_clients_default_headers_and_user_agent(mode: str) -> None:
    """A pasted curl without the tenant header is a different request."""
    recorder = _Recorder()
    client = _recording_client(recorder)
    if mode == "sync":
        preview = client.preview(client.alerts.list, limit=3)
        client.alerts.list(limit=3)
    else:

        async def scenario() -> RequestPreview:
            with client.preview_next() as capture:
                await client.alerts.list_async(limit=3)
            await client.alerts.list_async(limit=3)
            assert capture.captured is not None
            return capture.captured

        preview = asyncio.run(scenario())

    (real,) = recorder.requests
    previewed = _lower(preview.headers)
    assert previewed["x-tenant"] == "acme"
    assert previewed["user-agent"] == "fidelity/1.0"
    assert previewed["accept"] == real.headers["accept"]
    assert "authorization" not in previewed
    for name, value in previewed.items():
        assert real.headers[name] == value
    # curl must not advertise an encoding it cannot decode, nor a hop-by-hop header.
    assert not {"accept-encoding", "connection", "host", "content-length"} & previewed.keys()
    curl = preview.to_curl()
    assert "X-Tenant: acme" in curl or "x-tenant: acme" in curl
    assert "fidelity/1.0" in curl


def test_a_form_body_is_captured(client: SVIClient) -> None:
    """``data=`` sent ``a=1`` while the preview showed no body."""
    preview = client.preview(client.custom.post, "/x", data={"a": "1", "b": "two words"})
    assert preview.body_content == b"a=1&b=two+words"
    assert preview.body_json is None
    assert _lower(preview.headers)["content-type"] == "application/x-www-form-urlencoded"
    assert "a=1&b=two+words" in preview.to_curl()


def test_a_multipart_body_is_captured(client: SVIClient) -> None:
    """``files=`` sent a multipart body while the preview showed none."""
    preview = client.preview(
        client.custom.post, "/x", files={"f": ("report.csv", b"a,b\n1,2", "text/csv")}
    )
    assert preview.body_content is not None
    assert b'name="f"; filename="report.csv"' in preview.body_content
    assert b"a,b\n1,2" in preview.body_content
    assert _lower(preview.headers)["content-type"].startswith("multipart/form-data; boundary=")


def test_a_streamed_body_is_reported_as_no_body(client: SVIClient) -> None:
    def chunks() -> Any:
        yield b"a"

    preview = client.preview(client.custom.post, "/x", content=chunks())
    assert preview.body_content is None
    assert preview.body_json is None

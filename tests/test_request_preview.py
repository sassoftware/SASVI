# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the cross-domain `RequestPreview` + `build_preview`.

Covers the factory and curl renderer in isolation (no SDK plumbing), plus
a per-op integration check that wiring each `Search.*_preview()` through
`build_preview` produces the same `{method, url, headers, params, json}`
that the generated `_get_kwargs(...)` would emit directly. That single
assertion is the only "drift sentinel" we need — if the generator ever
changes its `_get_kwargs` signature or output shape, this test fails.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from sasvi import api as sasvi_api
from sasvi._generated.sand.api.network import (
    graph_search as _graph_search_op,
)
from sasvi._generated.sand.api.network import (
    graph_traversal as _graph_traversal_op,
)
from sasvi._generated.sand.api.network import (
    paths_search as _paths_search_op,
)
from sasvi._generated.sand.api.network import (
    related_objects_search as _related_objects_op,
)
from sasvi._generated.sand.api.search import (
    highlight as _highlight_op,
)
from sasvi._generated.sand.api.search import (
    search as _search_op,
)
from sasvi._generated.sand.models.search_request import SearchRequest
from sasvi._preview import OpModule, RequestPreview, build_preview
from sasvi._preview_runtime import PreviewMultiCallError
from sasvi.errors import SVIError
from sasvi.search import F, Q, Search


class _StubClient:
    """Minimal stand-in for the generated AuthenticatedClient."""

    _base_url = "https://example.test/svi-sand"


class _StubAlternateClient:
    """Stand-in that exposes only the public ``base_url`` alias."""

    base_url = "https://alt.example.test/svi-sand"


class _StubSandAPI:
    def __init__(self, client: Any = None) -> None:
        self._client = client if client is not None else _StubClient()


class _Stub:
    def get(self, *a: Any, **k: Any) -> Any:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Factory + base-url resolution
# ---------------------------------------------------------------------------


def test_build_preview_forwards_get_kwargs_fields() -> None:
    body = SearchRequest.from_dict({
        "version": 3,
        "query": {"type": "text", "language": "lucene", "text": "alpha"},
        "visualizations": {"summary": {"type": "summary", "limit": 5}},
    })
    preview = build_preview(
        op_module=_search_op,
        client=_StubClient(),
        body=body,
    )

    assert isinstance(preview, RequestPreview)
    assert preview.method == "POST"
    assert preview.path == "/searches"
    assert preview.base_url == "https://example.test/svi-sand"
    assert preview.url == "https://example.test/svi-sand/searches"
    assert preview.headers["Accept"] == "application/vnd.sas.sand.search.response+json"
    assert preview.headers["Content-Type"] == "application/vnd.sas.sand.search.request+json"
    assert preview.body_model is body
    assert preview.body_dict is not None
    assert preview.body_dict["query"]["text"] == "alpha"


def test_build_preview_forwards_query_params() -> None:
    preview = build_preview(
        op_module=_graph_search_op,
        client=_StubClient(),
        calculate_metrics=False,
        expansion_limit=3,
        metrics_limit=4,
        metrics_aggregation_limit=5,
    )
    assert preview.query_params == {
        "calculateMetrics": False,
        "expansionLimit": 3,
        "metricsLimit": 4,
        "metricsAggregationLimit": 5,
    }
    # URL renders booleans as lower-case and includes the full query string.
    assert "calculateMetrics=false" in preview.url
    assert "expansionLimit=3" in preview.url


def test_base_url_falls_back_to_public_alias() -> None:
    preview = build_preview(
        op_module=_search_op,
        client=_StubAlternateClient(),
    )
    assert preview.base_url == "https://alt.example.test/svi-sand"


def test_build_preview_rejects_non_generated_modules() -> None:
    class _Bogus:
        pass

    with pytest.raises(SVIError, match="does not expose _get_kwargs"):
        build_preview(op_module=_Bogus, client=_StubClient())  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Curl renderer
# ---------------------------------------------------------------------------


def _make_simple_preview() -> RequestPreview:
    return RequestPreview(
        method="POST",
        base_url="https://example.test/svi-sand",
        path="/searches",
        query_params={"a": 1, "b": True},
        headers={"Content-Type": "application/vnd.sas.sand.search.request+json"},
        body_dict={"hello": "world"},
        body_model=None,
    )


def test_to_curl_multiline_uses_heredoc_and_placeholder_auth() -> None:
    text = _make_simple_preview().to_curl()
    # Heredoc encloses the body — no shell escaping inside JSON.
    assert "<<'JSON'" in text
    assert text.rstrip().endswith("JSON")
    # Default placeholder auth.
    assert "Bearer $SASVI_ACCESS_TOKEN" in text
    # First line is the canonical curl invocation.
    assert text.splitlines()[0].startswith("curl -X POST ")
    # Backslash-continuations between flags.
    assert " \\\n" in text
    # Query string is in the URL.
    assert "a=1" in text
    assert "b=true" in text


def test_to_curl_inline_form_omits_heredoc() -> None:
    text = _make_simple_preview().to_curl(multiline=False)
    assert "\\\n" not in text
    assert "<<'JSON'" not in text
    assert "--data-raw" in text
    assert "curl -X POST" in text


def test_to_curl_with_explicit_token_substitutes_literal() -> None:
    text = _make_simple_preview().to_curl(token="abc.def.ghi")
    assert "Bearer abc.def.ghi" in text
    assert "$SASVI_ACCESS_TOKEN" not in text


def test_to_curl_include_auth_without_token_raises() -> None:
    with pytest.raises(SVIError, match="token=<bearer>"):
        _make_simple_preview().to_curl(include_auth=True)


def test_to_curl_omits_data_section_for_bodyless_request() -> None:
    bodyless = RequestPreview(
        method="GET",
        base_url="https://example.test/svi-sand",
        path="/healthcheck",
        query_params={},
        headers={"Accept": "application/json"},
        body_dict=None,
        body_model=None,
    )
    text = bodyless.to_curl()
    assert "--data" not in text
    assert "<<'JSON'" not in text


def test_request_preview_to_dict_is_json_serializable() -> None:
    preview = _make_simple_preview()
    snapshot = preview.to_dict()
    json.dumps(snapshot)  # must not raise
    assert snapshot["method"] == "POST"
    assert snapshot["body"] == {"hello": "world"}


def test_request_preview_views_agree_on_path_and_absent_parameters() -> None:
    """``url`` dropped ``None`` and prefixed the slash; ``to_dict()`` did neither."""
    preview = RequestPreview(
        method="GET",
        base_url="https://h",
        path="x",
        query_params={"a": None, "b": [1, None], "c": "keep"},
    )
    assert preview.url == "https://h/x?b=1&c=keep"
    assert preview.path == "/x"
    assert preview.query_params == {"b": [1], "c": "keep"}
    snapshot = preview.to_dict()
    assert snapshot["path"] == "/x"
    assert snapshot["query_params"] == {"b": [1], "c": "keep"}
    assert '"a"' not in preview.to_httpx()


def test_request_preview_repr_is_clean() -> None:
    preview = _make_simple_preview()
    text = repr(preview)
    assert text.startswith("RequestPreview(POST /searches")
    assert "Unset" not in text
    assert "additional_properties" not in text


# ---------------------------------------------------------------------------
# Per-op integration: Search.*_preview() builds via _get_kwargs(...)
# ---------------------------------------------------------------------------


def _build_search() -> Search:
    return Search(  # type: ignore[arg-type]
        sand_api=_StubSandAPI(),
        documents=_Stub(),
        alerts=_Stub(),
    )


def _assert_matches_get_kwargs(preview: RequestPreview, op_module: Any, **op_kwargs: Any) -> None:
    """Assert that ``preview`` matches what ``_get_kwargs(**op_kwargs)`` emits."""

    expected = op_module._get_kwargs(**op_kwargs)
    assert preview.method == str(expected.get("method", "GET")).upper()
    assert preview.path == expected["url"]
    assert dict(preview.query_params) == dict(expected.get("params") or {})
    # Headers from build_preview are a superset (we strip Authorization
    # from the rendered output, but it's never present in _get_kwargs).
    for header, value in (expected.get("headers") or {}).items():
        assert preview.headers.get(header) == value


def test_search_dry_run_matches_generated_search_get_kwargs() -> None:
    search = _build_search()
    preview = search.text("hello").preview()
    _assert_matches_get_kwargs(preview, _search_op, body=preview.body_model)


def test_around_graph_preview_matches_generated_graph_search_get_kwargs() -> None:
    search = _build_search()
    preview = search.types("alerts").around_graph_preview(
        calculate_metrics=False,
        expansion_limit=999,
        metrics_limit=10,
        metrics_aggregation_limit=20,
    )
    _assert_matches_get_kwargs(
        preview,
        _graph_search_op,
        body=preview.body_model,
        calculate_metrics=False,
        expansion_limit=999,
        metrics_limit=10,
        metrics_aggregation_limit=20,
    )


def test_expand_graph_preview_matches_generated_get_kwargs() -> None:
    search = _build_search()
    preview = search.types("alerts").expand_graph_preview(
        depth=3,
        edge_expansion_limit=42,
    )
    _assert_matches_get_kwargs(
        preview,
        _graph_traversal_op,
        body=preview.body_model,
        calculate_metrics=True,
        edge_expansion_limit=42,
        expansion_limit=2000,
        metrics_limit=5000,
        metrics_aggregation_limit=-1,
    )


def test_expand_graph_preview_sends_the_extended_format_by_default() -> None:
    search = _build_search().types("alerts")
    assert search.expand_graph_preview().body_model.to_dict()["extendedFormat"] is True
    narrow = search.expand_graph_preview(extended_format=False)
    assert narrow.body_model.to_dict()["extendedFormat"] is False


def test_paths_from_preview_matches_generated_get_kwargs() -> None:
    search = _build_search()
    preview = search.paths_from_preview(
        ("alerts", "alert-1"),
        start=10,
        limit=5,
    )
    _assert_matches_get_kwargs(
        preview,
        _paths_search_op,
        body=preview.body_model,
        start=10,
        limit=5,
        calculate_metrics=False,
        edge_expansion_limit=10000,
        expansion_limit=2000,
        metrics_limit=5000,
        metrics_aggregation_limit=-1,
    )


def test_connect_to_preview_matches_generated_get_kwargs() -> None:
    search = _build_search()
    other = _build_search().types("Person").filter(F.term("role", "owner"))
    preview = search.types("alerts").connect_to_preview(
        other,
        hops=2,
        start=4,
        limit=8,
    )
    _assert_matches_get_kwargs(
        preview,
        _related_objects_op,
        body=preview.body_model,
        start=4,
        limit=8,
        edge_expansion_limit=10000,
        expansion_limit=2000,
    )


def test_explain_match_preview_matches_generated_get_kwargs() -> None:
    search = _build_search()
    preview = search.query(Q.safe_text("alpha")).explain_match_preview(
        ("alerts", "alert-1"),
        include_field_highlighting=True,
    )
    _assert_matches_get_kwargs(preview, _highlight_op, body=preview.body_model)


def test_pattern_dry_run_returns_request_preview() -> None:
    search = _build_search()
    pattern = (
        search
        .pattern()
        .start("alerts")
        .filter(F.term("status", "OPEN", object_type="alerts"))
        .to("Person")
        .filter(F.range("score", lt=100))
    )
    preview = pattern.preview()
    assert isinstance(preview, RequestPreview)
    assert preview.path == "/paths"  # one-hop dispatches to /paths

    multi_hop = search.pattern().start("alerts").query(Q.text("fraud")).within_hops(3).to("Person")
    multi_preview = multi_hop.preview()
    assert multi_preview.path == "/relatedObjects"


# ---------------------------------------------------------------------------
# httpx2 renderer
# ---------------------------------------------------------------------------


def _httpx_preview() -> RequestPreview:
    return RequestPreview(
        method="POST",
        base_url="https://example.test/svi-sand",
        path="/searches",
        query_params={"foo": 1},
        headers={"Content-Type": "application/vnd.sas.sand.search.request+json"},
        body_dict={"version": 3, "query": {"text": "alpha"}},
        body_model=None,
    )


def test_to_httpx_sync_default_form_is_runnable() -> None:
    snippet = _httpx_preview().to_httpx()
    # Imports + boilerplate.
    assert "import os" in snippet
    assert "import httpx2" in snippet
    assert "response = httpx2.post(" in snippet
    assert "response.raise_for_status()" in snippet
    assert "data = response.json()" in snippet
    # URL is the resolved full URL with query string.
    assert "https://example.test/svi-sand/searches" in snippet
    # Default auth uses the env-var placeholder (single-quoted dict key
    # to stay valid on Python < 3.12).
    assert "f\"Bearer {os.environ['SASVI_ACCESS_TOKEN']}\"" in snippet
    # Headers + body + params present.
    assert '"Content-Type": "application/vnd.sas.sand.search.request+json"' in snippet
    assert '"version": 3' in snippet
    assert "params=" in snippet
    # Snippet compiles as valid Python.
    compile(snippet, "<sync-httpx>", "exec")


def test_to_httpx_async_form_uses_asyncclient() -> None:
    snippet = _httpx_preview().to_httpx(async_=True)
    assert "async def fetch():" in snippet
    assert "async with httpx2.AsyncClient() as client:" in snippet
    assert "response = await client.post(" in snippet
    assert "return response.json()" in snippet
    compile(snippet, "<async-httpx>", "exec")


def test_to_httpx_token_substitutes_literal_bearer() -> None:
    snippet = _httpx_preview().to_httpx(token="abc.def.ghi")
    assert '"Bearer abc.def.ghi"' in snippet
    # No env-var indirection when a literal token is supplied.
    assert "os.environ" not in snippet
    assert "import os" not in snippet


def test_to_httpx_custom_env_var() -> None:
    snippet = _httpx_preview().to_httpx(env_var="MY_BEARER")
    assert "os.environ['MY_BEARER']" in snippet
    assert "SASVI_ACCESS_TOKEN" not in snippet


def test_to_httpx_include_imports_false_omits_boilerplate() -> None:
    snippet = _httpx_preview().to_httpx(include_imports=False)
    assert "import httpx2" not in snippet
    assert "import os" not in snippet
    assert "response.raise_for_status()" not in snippet
    assert "data = response.json()" not in snippet
    # The inline call is still present.
    assert "response = httpx2.post(" in snippet


def test_to_httpx_omits_json_kwarg_for_bodyless_request() -> None:
    bodyless = RequestPreview(
        method="GET",
        base_url="https://example.test/svi-sand",
        path="/healthcheck",
        query_params={},
        headers={"Accept": "application/json"},
        body_dict=None,
        body_model=None,
    )
    snippet = bodyless.to_httpx()
    assert "json=" not in snippet
    assert "params=" not in snippet
    assert "response = httpx2.get(" in snippet
    compile(snippet, "<bodyless>", "exec")


def test_to_httpx_token_with_special_characters_escapes_safely() -> None:
    # Token with quotes / backslash — must produce a valid Python string literal.
    snippet = _httpx_preview().to_httpx(token='abc"with\\back')
    # Must still compile.
    compile(snippet, "<escaping>", "exec")
    # Single-line representation: the embedded token survived round-trip.
    namespace: dict[str, str] = {}
    # Extract just the Authorization line and eval it to confirm escaping.
    for line in snippet.splitlines():
        line = line.strip()
        if line.startswith('"Authorization"'):
            value_expr = line.split(":", 1)[1].rstrip(",").strip()
            namespace["auth"] = eval(value_expr)  # noqa: S307 — test-only
            break
    assert namespace["auth"] == 'Bearer abc"with\\back'


# ---------------------------------------------------------------------------
# Op-module seam: sasvi.api.op_module(...) feeds build_preview
# ---------------------------------------------------------------------------


def test_op_module_seam_returns_generated_module() -> None:
    op = sasvi_api.op_module("search")
    # The seam hands back the very generated endpoint module the preview
    # subsystem builds against — no reaching into sasvi._generated at the
    # call site.
    assert op is _search_op


def test_op_module_seam_previews_single_call() -> None:
    body = SearchRequest.from_dict({
        "version": 3,
        "query": {"type": "text", "language": "lucene", "text": "seam"},
        "visualizations": {"summary": {"type": "summary", "limit": 5}},
    })
    # Obtain the op-module through the sasvi.api seam (typed as OpModule),
    # then build a preview from it — the whole point of the seam.
    op: OpModule = sasvi_api.op_module("search")
    preview = build_preview(op_module=op, client=_StubClient(), body=body)

    assert isinstance(preview, RequestPreview)
    assert preview.method == "POST"
    assert preview.path == "/searches"
    assert preview.url == "https://example.test/svi-sand/searches"
    assert preview.body_dict is not None
    assert preview.body_dict["query"]["text"] == "seam"


def test_op_module_seam_rejects_unknown_name() -> None:
    with pytest.raises(SVIError, match="No generated op-module registered"):
        sasvi_api.op_module("does_not_exist")


# ---------------------------------------------------------------------------
# preview_next() multi-call detection
# ---------------------------------------------------------------------------


@pytest.fixture
def svi_client(monkeypatch: pytest.MonkeyPatch) -> Any:
    """A real SVIClient pointed at a stub host. No network is ever touched."""
    from sasvi import SVIClient

    env = {
        "SASVI_BASE_URL": "https://stub.example.test",
        "SASVI_USERNAME": "u",
        "SASVI_PASSWORD": "p",
        "SASVI_VERIFY_SSL": "0",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return SVIClient.from_env()


def _search_body() -> SearchRequest:
    return SearchRequest.from_dict({
        "version": 3,
        "query": {"type": "text", "language": "lucene", "text": "multi"},
        "visualizations": {"summary": {"type": "summary", "limit": 1}},
    })


def test_preview_next_multi_call_raises(svi_client: Any) -> None:
    # A method that fires two HTTP requests must raise
    # PreviewMultiCallError from preview_next() — the first capture no
    # longer unwinds the call, so the second request is observed.
    body = _search_body()

    def _two_calls() -> None:
        svi_client.api.sand.search(body=body)
        svi_client.api.sand.search(body=body)

    with pytest.raises(PreviewMultiCallError, match="tried to fire a second"):
        with svi_client.preview_next():
            _two_calls()


def test_preview_next_multi_call_raises_async(svi_client: Any) -> None:
    # The async capture path mirrors the sync one — a second async
    # request is observed and escalated to PreviewMultiCallError.
    body = _search_body()

    async def _two_calls() -> None:
        await svi_client.api.sand.search_async(body=body)
        await svi_client.api.sand.search_async(body=body)

    with pytest.raises(PreviewMultiCallError, match="tried to fire a second"):
        with svi_client.preview_next():
            asyncio.run(_two_calls())


def test_preview_next_single_call_still_captures(svi_client: Any) -> None:
    # A genuine single-call op previews cleanly through the same machinery.
    with svi_client.preview_next() as capture:
        svi_client.api.sand.search(body=_search_body())
    preview = capture.captured
    assert isinstance(preview, RequestPreview)
    assert preview.method == "POST"
    assert "/searches" in preview.path


def test_the_preview_errors_are_importable_from_sasvi_errors() -> None:
    """The FAQ named ``PreviewMultiCallError`` next to ``from sasvi import errors``.

    The class lived only in the private ``_preview_runtime`` module, so the
    import a reader wrote from the FAQ raised ``ImportError``.
    """
    import sasvi._preview_runtime as runtime
    from sasvi import errors

    assert errors.PreviewMultiCallError is runtime.PreviewMultiCallError
    assert errors.PreviewNotCapturedError is runtime.PreviewNotCapturedError
    assert {"PreviewMultiCallError", "PreviewNotCapturedError"} <= set(errors.__all__)
    assert issubclass(errors.PreviewMultiCallError, errors.SVIError)

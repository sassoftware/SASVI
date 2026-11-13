# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the second-batch security/reliability hardening.

Covers:
- SASLogon response-body blanket redaction.
- ``InsightsError`` is now an ``SVIError`` subclass.
- A hostile entity type name reaches the wire only as a JSON
  string value, on the entry points callers use.
- Extended body redaction allowlist.
- ``<a href="javascript:...">`` is neutralized in insight markdown.
- ``RetryingClient`` raises ``SVIError`` (not bare ``RuntimeError``).
- 408 is in the default ``retry_statuses``.
- ``SVIConfig`` is the only owner of the retry defaults.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from sasvi.config import SVIConfig
from sasvi.documents._insight_markdown import _HTMLToMarkdownParser, _validate_href
from sasvi.errors import InsightsError, SVIError

# ---------------------------------------------------------------------------
# SASLogon response-body blanket redaction
# ---------------------------------------------------------------------------


def test_render_response_body_blanket_redacts_saslogon() -> None:
    """SASLogon response bodies must always render as ``<redacted auth body>``."""

    import httpx2

    from sasvi._logging import render_response_body

    response = httpx2.Response(
        200,
        json={
            "access_token": "ACCESS_SENTINEL",
            "id_token": "IDTOKEN_SENTINEL",
            "jti": "JTI_SENTINEL",
        },
    )
    body = render_response_body(
        response,
        limit=4096,
        service_name="saslogon",
        url="https://viya.example/SASLogon/oauth/token",
    )
    assert body == "<redacted auth body>"
    assert "ACCESS_SENTINEL" not in str(body)
    assert "IDTOKEN_SENTINEL" not in str(body)


def test_render_response_body_redacts_by_url_when_service_unknown() -> None:
    """Even without ``service_name``, ``/oauth/token`` URLs must blanket-redact."""

    import httpx2

    from sasvi._logging import render_response_body

    response = httpx2.Response(200, json={"id_token": "X"})
    body = render_response_body(
        response,
        limit=4096,
        url="https://other.example/oauth/token",
    )
    assert body == "<redacted auth body>"


# ---------------------------------------------------------------------------
# InsightsError under SVIError
# ---------------------------------------------------------------------------


def test_insights_error_subclasses_svi_error() -> None:
    """Downstream ``except SVIError`` blocks must catch ``InsightsError``."""

    assert issubclass(InsightsError, SVIError)


def test_sasvi_errors_module_exports_insights_error() -> None:
    """``InsightsError`` must be importable from ``sasvi.errors``."""

    from sasvi import errors as errors_module

    assert "InsightsError" in errors_module.__all__
    assert errors_module.InsightsError is InsightsError


# ---------------------------------------------------------------------------
# A hostile entity type name stays a JSON string value
# ---------------------------------------------------------------------------

_HOSTILE_TYPE = 'a" OR _type:secret) \\ * OR (b'


def _strings_outside_type_lists(node: object, *, key: str | None = None) -> list[str]:
    """Collect every string in a request body that is not an entity type list member."""
    if isinstance(node, dict):
        found: list[str] = []
        for child_key, child in node.items():
            found.extend(_strings_outside_type_lists(child, key=child_key))
        return found
    if isinstance(node, list):
        if key in _TYPE_LIST_KEYS:
            return []
        return [text for item in node for text in _strings_outside_type_lists(item, key=key)]
    return [node] if isinstance(node, str) else []


_TYPE_LIST_KEYS = frozenset({"types", "vertexTypes", "startTypes", "endTypes"})


def _type_list_members(node: object) -> list[object]:
    """Collect the members of every entity type list in a request body."""
    if isinstance(node, dict):
        members: list[object] = []
        for key, child in node.items():
            if key in _TYPE_LIST_KEYS and isinstance(child, list):
                members.extend(child)
            else:
                members.extend(_type_list_members(child))
        return members
    if isinstance(node, list):
        return [member for item in node for member in _type_list_members(item)]
    return []


def _search_with_capture() -> tuple[Any, list[dict[str, object]]]:
    import json

    import httpx2

    from sasvi import SVIClient, SVIConfig
    from sasvi.auth import StaticTokenProvider

    bodies: list[dict[str, object]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content or b"{}"))
        if request.url.path.endswith("/searches"):
            return httpx2.Response(
                200,
                json={
                    "visualizations": {
                        "summary": {"type": "summary", "count": 0, "start": 0, "limit": 50}
                    }
                },
            )
        return httpx2.Response(200, json={"count": 0, "items": [], "start": 0, "limit": 20})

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
    return client.search, bodies


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize(
    "entry",
    ["search_types", "type_filter", "pattern_one_hop", "pattern_two_hops"],
)
def test_hostile_type_name_travels_only_as_a_json_string_value(entry: str, mode: str) -> None:
    """The live search path sends type names as list members, never inside query text.

    The type-name guard used to be proven against a Lucene compiler that no
    entry point called. This drives the public entry points and reads the wire
    body.
    """
    import asyncio

    from sasvi.search import F

    search, bodies = _search_with_capture()
    builders = {
        "search_types": lambda: search.types(_HOSTILE_TYPE),
        "type_filter": lambda: search.filter(F.type(_HOSTILE_TYPE)),
        "pattern_one_hop": lambda: search.pattern().start(_HOSTILE_TYPE).to(_HOSTILE_TYPE),
        "pattern_two_hops": lambda: (
            search.pattern().start(_HOSTILE_TYPE).to(_HOSTILE_TYPE).within_hops(2)
        ),
    }
    built = builders[entry]()
    terminal = "summary" if entry in {"search_types", "type_filter"} else "find_paths"
    if mode == "sync":
        getattr(built, terminal)()
    else:
        asyncio.run(getattr(built, f"{terminal}_async")())

    assert len(bodies) == 1
    body = bodies[0]
    assert _HOSTILE_TYPE in _type_list_members(body)
    for text in _strings_outside_type_lists(body):
        assert "secret" not in text, text


# ---------------------------------------------------------------------------
# Extended body redaction
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "key",
    ["api_key", "apikey", "jwt", "id_token", "private_key", "session_id"],
)
def test_extended_body_redaction_covers_cross_platform_secret_keys(key: str) -> None:
    """Each cross-platform secret key must be in ``_SENSITIVE_BODY_KEYS``."""

    from sasvi._logging import _SENSITIVE_BODY_KEYS

    assert key.lower() in _SENSITIVE_BODY_KEYS


# ---------------------------------------------------------------------------
# Markdown href XSS guard
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "href",
    [
        "javascript:alert(1)",
        "JAVASCRIPT:alert(1)",
        "data:text/html,<script>x</script>",
        "vbscript:msgbox",
        "file:///etc/passwd",
    ],
)
def test_validate_href_rejects_unsafe_scheme(href: str) -> None:
    assert _validate_href(href) is None


def test_html_to_markdown_drops_javascript_href() -> None:
    parser = _HTMLToMarkdownParser()
    parser.feed('<a href="javascript:alert(1)">click</a>')
    output = "".join(parser._parts)
    assert "javascript" not in output
    # The link text survives even when the target is dropped.
    assert "click" in output


def test_html_to_markdown_preserves_http_href() -> None:
    parser = _HTMLToMarkdownParser()
    parser.feed('<a href="https://example.com">x</a>')
    output = "".join(parser._parts)
    assert "[x](https://example.com)" in output


def test_html_to_markdown_preserves_relative_href() -> None:
    parser = _HTMLToMarkdownParser()
    parser.feed('<a href="/relative">x</a>')
    output = "".join(parser._parts)
    assert "[x](/relative)" in output


def test_validate_href_caps_length() -> None:
    very_long = "https://example.com/" + ("a" * 4096)
    result = _validate_href(very_long)
    assert result is not None
    assert len(result) <= 2200  # 2048 cap plus percent-encoding overhead


# ---------------------------------------------------------------------------
# RetryingClient raises SVIError
# ---------------------------------------------------------------------------


def test_retrying_client_runtime_guard_raises_svi_error() -> None:
    """The fall-through ``retry loop exited unexpectedly`` path must raise ``SVIError``."""

    import httpx2

    from sasvi._runtime import RetryingClient

    client = RetryingClient(
        transport=httpx2.MockTransport(lambda request: httpx2.Response(200, request=request)),
        max_retries=-1,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0,
    )
    with pytest.raises(SVIError, match="retry loop exited unexpectedly"):
        client.request("GET", "https://example.test/x")
    client.close()


# ---------------------------------------------------------------------------
# 408 retryable by default
# ---------------------------------------------------------------------------


def test_default_retry_statuses_include_408() -> None:
    assert 408 in SVIConfig(base_url="https://viya.example").retry_statuses


# ---------------------------------------------------------------------------
# SVIConfig is the only owner of the retry defaults
# ---------------------------------------------------------------------------


def _client_retry_config(**kwargs: object) -> SVIConfig:
    """Build a client off a throwaway URL and hand back its resolved config."""
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider

    client = SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider(token="t"),
        **kwargs,  # type: ignore[arg-type]
    )
    try:
        return client.runtime_config
    finally:
        client.close()


def test_convenience_construction_keeps_the_configured_retry_defaults() -> None:
    # SVIClient.__init__ restated the retry defaults with its own literal
    # and used `or` to choose them. The copy never picked up 408 when it became
    # retryable by default, so SVIClient(base_url=...) retried strictly less
    # than the equivalent SVIClient(config=SVIConfig(...)) for no reason a
    # caller could see.
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider

    convenience = _client_retry_config()
    explicit = SVIClient(
        config=SVIConfig(base_url="https://viya.example"),
        auth=StaticTokenProvider(token="t"),
    )
    try:
        assert convenience.retry_statuses == explicit.runtime_config.retry_statuses
        assert convenience.retry_methods == explicit.runtime_config.retry_methods
    finally:
        explicit.close()
    assert 408 in convenience.retry_statuses


def test_an_explicitly_empty_retry_set_is_not_replaced_by_the_default() -> None:
    # `retry_statuses or <default>` cannot tell an omitted argument from
    # an empty one, and frozenset() is falsy. Passing an empty set is the only
    # way to say "retry nothing", and it silently turned retries back on.
    assert _client_retry_config(retry_statuses=frozenset()).retry_statuses == frozenset()
    assert _client_retry_config(retry_methods=frozenset()).retry_methods == frozenset()

    # A non-empty override still replaces the default outright.
    assert _client_retry_config(retry_statuses=frozenset({599})).retry_statuses == frozenset({599})


def test_an_empty_retry_status_set_stops_the_client_retrying_a_408() -> None:
    # The config assertions above describe intent; this one describes behavior.
    # A 408 with retries disabled must cost exactly one request.
    import httpx2

    from sasvi._runtime import RetryingClient

    attempts = {"n": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["n"] += 1
        return httpx2.Response(408, json={})

    config = _client_retry_config(retry_statuses=frozenset())
    client = RetryingClient(
        transport=httpx2.MockTransport(handler),
        max_retries=config.max_retries,
        retry_statuses=config.retry_statuses,
        retry_methods=config.retry_methods,
        retry_backoff_seconds=0,
    )
    try:
        assert client.request("GET", "https://viya.example/x").status_code == 408
    finally:
        client.close()
    assert attempts["n"] == 1

    # With the shipped defaults the same 408 is retried.
    attempts["n"] = 0
    default_config = _client_retry_config()
    retrying = RetryingClient(
        transport=httpx2.MockTransport(handler),
        max_retries=2,
        retry_statuses=default_config.retry_statuses,
        retry_methods=default_config.retry_methods,
        retry_backoff_seconds=0,
    )
    try:
        assert retrying.request("GET", "https://viya.example/x").status_code == 408
    finally:
        retrying.close()
    assert attempts["n"] == 3


# ---------------------------------------------------------------------------
# One redaction vocabulary, used by every diagnostic channel
# ---------------------------------------------------------------------------


def test_provider_redaction_covers_the_http_logging_vocabulary() -> None:
    """A name HTTP logging redacts must not print in cleartext from a provider.

    The provider set held six names of its own, so a field called
    ``api_key``, ``jwt``, ``secret`` or ``session_id`` was redacted in header
    and body logs and printed cleartext by ``repr(provider)``.
    """
    from sasvi._logging import _SENSITIVE_BODY_KEYS, DEFAULT_REDACTED_HEADERS
    from sasvi.auth import _SENSITIVE_PROVIDER_FIELDS

    for name in set(_SENSITIVE_BODY_KEYS) | set(DEFAULT_REDACTED_HEADERS):
        assert name in _SENSITIVE_PROVIDER_FIELDS, (
            f"{name!r} is redacted in HTTP logging but not in provider diagnostics"
        )


@pytest.mark.parametrize(
    "field_name",
    ["api_key", "apikey", "jwt", "id_token", "secret", "session_id", "x_api_key", "bearer"],
)
def test_provider_secrets_are_redacted_in_every_channel(field_name: str) -> None:
    """repr(), to_dict() and the mapping path all hide the same names."""
    from dataclasses import make_dataclass

    from sasvi.auth import _provider_dict, _provider_repr

    provider_cls = make_dataclass("_Probe", [(field_name, str), ("nested", dict)])
    provider = provider_cls("s3cr3t-value", {field_name: "s3cr3t-value", "ok": "visible"})

    rendered = _provider_repr(provider)
    payload = _provider_dict(provider)

    assert "s3cr3t-value" not in rendered, rendered
    assert payload[field_name] == "<redacted>"
    assert payload["nested"][field_name] == "<redacted>"
    assert payload["nested"]["ok"] == "visible"


# ---------------------------------------------------------------------------
# from_env honours the base_url it documents
# ---------------------------------------------------------------------------


def test_from_env_accepts_an_explicit_base_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``from_env(base_url=...)`` used to raise TypeError.

    ``_resolve_base_url`` read the override with ``.get`` where every
    sibling resolver uses ``.pop``, so ``base_url`` survived in ``overrides``
    and collided with the explicit argument when the two were splatted
    together. The docstring promised "passed values win over environment
    variables"; the parameter could not be passed at all.
    """
    import sasvi

    monkeypatch.delenv("SASVI_BASE_URL", raising=False)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "token")

    with sasvi.SVIClient.from_env(base_url="https://viya.example.test") as client:
        assert client.runtime_config.base_url == "https://viya.example.test"


def test_an_explicit_base_url_beats_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The documented precedence, now that the argument is reachable."""
    import sasvi

    monkeypatch.setenv("SASVI_BASE_URL", "https://from-env.example.test")
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "token")

    with sasvi.SVIClient.from_env(base_url="https://explicit.example.test") as client:
        assert client.runtime_config.base_url == "https://explicit.example.test"

    with sasvi.SVIClient.from_env() as client:
        assert client.runtime_config.base_url == "https://from-env.example.test"


# ---------------------------------------------------------------------------
# One owner for every configuration default
# ---------------------------------------------------------------------------


def test_no_default_is_written_in_both_places() -> None:
    """A default restated in the constructor is a copy waiting to drift.

    The retry pair was fixed first, after its copy missed 408 becoming retryable
    by default. Thirteen more defaults were still written twice, agreeing at the
    time -- which is exactly the state the retry pair was in before it drifted.
    Every one of them is now ``None`` in the constructor, so ``SVIConfig`` is the
    only place a default value appears.
    """
    import inspect

    import sasvi
    from sasvi.config import SVIConfig

    config_defaults = {
        field.name: field.default
        for field in dataclasses.fields(SVIConfig)
        if field.default is not dataclasses.MISSING
    }
    signature = inspect.signature(sasvi.SVIClient.__init__)

    restated = {
        name: parameter.default
        for name, parameter in signature.parameters.items()
        if name in config_defaults
        and parameter.default is not inspect.Parameter.empty
        and parameter.default is not None
        # These are normalized to {} on the way through, not defaulted here.
        and name not in {"service_urls", "default_headers", "sync_httpx_args", "async_httpx_args"}
    }
    assert not restated, (
        "SVIConfig owns these defaults; the constructor must forward only what "
        f"the caller supplied: {restated}"
    )


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("request_deadline_seconds", 12.5),
        ("max_response_bytes", 4096),
        ("user_agent", "probe/1.0"),
    ],
)
def test_previously_unreachable_config_fields_are_reachable(field_name: str, value: object) -> None:
    """Both construction paths must be able to express the same configuration.

    These three lived on ``SVIConfig`` with no constructor argument, so
    the deadline, the response guard and the user agent
    could not be set without building a config object.
    """
    import sasvi

    with sasvi.SVIClient(base_url="https://viya.example.test", **{field_name: value}) as client:
        assert getattr(client.runtime_config, field_name) == value


def test_verify_ssl_accepts_an_ssl_context() -> None:
    """``verify_ssl`` was narrowed to ``bool`` in the constructor alone.

    ``SVIConfig`` accepts ``bool | str | ssl.SSLContext``, so a custom
    trust store could only be configured through the config object.
    """
    import ssl

    import sasvi

    context = ssl.create_default_context()
    with sasvi.SVIClient(base_url="https://viya.example.test", verify_ssl=context) as client:
        assert client.runtime_config.verify_ssl is context


def test_the_two_construction_paths_agree() -> None:
    """Equivalent construction must produce equivalent configuration."""
    import dataclasses as dc

    import sasvi
    from sasvi.config import SVIConfig

    with sasvi.SVIClient(base_url="https://viya.example.test") as convenience:
        with sasvi.SVIClient(config=SVIConfig(base_url="https://viya.example.test")) as explicit:
            assert dc.asdict(convenience.runtime_config) == dc.asdict(explicit.runtime_config)


def test_list_valued_provider_fields_are_redacted() -> None:
    """_provider_dict's Sequence branch skipped redaction entirely.

    ``elif isinstance(value, Sequence) ...: payload[name] = list(value)`` never
    called the redactor, so a list-valued field printed raw however sensitive
    its name was, and mappings nested inside one were never walked. Only
    ``scopes`` reaches that branch today, which is why nothing leaked -- the
    next list-valued field would have inherited the hole.
    """
    from dataclasses import make_dataclass

    from sasvi.auth import _provider_dict, _provider_repr

    provider_cls = make_dataclass(
        "_Probe",
        [("authorization", list), ("options", list), ("scopes", tuple), ("blob", bytes)],
    )
    provider = provider_cls(
        ["Bearer s3cr3t-value"],
        [{"x-api-key": "s3cr3t-value"}, {"harmless": "visible"}],
        ("openid", "profile"),
        b"\x00\x01",
    )

    payload = _provider_dict(provider)
    rendered = _provider_repr(provider)

    # A sensitive field name hides its list wholesale.
    assert payload["authorization"] == "<redacted>"
    # A mapping nested inside a list is walked.
    assert payload["options"] == [{"x-api-key": "<redacted>"}, {"harmless": "visible"}]
    assert "s3cr3t-value" not in rendered
    # Benign diagnostic content stays useful.
    assert payload["scopes"] == ["openid", "profile"]
    assert "harmless" in rendered
    # The old branch turned bytes into a list of integers.
    assert payload["blob"] == b"\x00\x01"


def test_scopes_still_render_for_every_oauth_provider() -> None:
    """The field that actually reaches the sequence path is unchanged."""
    from sasvi.auth import ClientCredentialsTokenProvider

    provider = ClientCredentialsTokenProvider(
        client_id="probe",
        client_secret="s3cr3t-value",
        base_url="https://trusted.example",
        scopes=("openid", "profile"),
    )

    assert provider.to_dict()["scopes"] == ["openid", "profile"]
    assert "openid" in repr(provider)
    assert "s3cr3t-value" not in repr(provider)

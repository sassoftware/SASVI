# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import inspect
import io
import logging
import os
import ssl
from types import SimpleNamespace
from typing import Any, cast
from urllib.parse import parse_qs, urlparse

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig, configure_logging
from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.models.sheet_cell_type import check_sheet_cell_type
from sasvi._generated.workflows.models.participant_rep_type import check_participant_rep_type
from sasvi._logging import HTTPLoggingConfig
from sasvi._runtime import RetryingAsyncClient, RetryingClient
from sasvi.api import (
    AlertsAPI,
    DatahubAPI,
    FilesAPI,
    FoldersAPI,
    SandAPI,
    TransportAPI,
    WorkflowsAPI,
)
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    UsernamePasswordTokenProvider,
)
from sasvi.custom import CustomEndpointClient
from sasvi.errors import AuthConfigurationError, SVIConfigurationError, TLSError, TransientError
from tests.detailed_fakes import mirror_detailed


def test_sync_client_retries_and_uses_service_override() -> None:
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        assert request.headers["Authorization"] == "Bearer static-token"
        assert request.url.path == "/custom/"
        assert request.url.params["start"] == "0"
        assert request.url.params["limit"] == "10"
        if attempts["count"] == 1:
            return httpx2.Response(503, json={"message": "retry"})
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        service_urls={"workflows": "https://workflow.example.test/custom"},
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    client = SVIClient(config=config, auth=StaticTokenProvider("static-token"))
    response = client.api.workflows.get_workflows_detailed()

    assert attempts["count"] == 2
    assert response.parsed is not None
    assert response.parsed.count == 0


def test_async_client_applies_bearer_auth() -> None:
    seen = {"authorization": None}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen["authorization"] = request.headers.get("Authorization")
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = SVIClient(config=config, auth=StaticTokenProvider("async-token"))

    response = asyncio.run(client.api.workflows.get_workflows_detailed_async())

    assert seen["authorization"] == "Bearer async-token"
    assert response.parsed is not None
    assert response.parsed.count == 0


def _tls_connect_error(request: httpx2.Request) -> httpx2.ConnectError:
    """Build the httpx2 0.28 TLS failure shape: SSLError attached via __context__.

    A certificate verification failure surfaces as
    ``httpx2.ConnectError -> httpcore2.ConnectError -> ssl.SSLError`` where the
    final link rides on ``__context__`` (implicit chaining), *not* ``__cause__``.
    This is the exact case the old single-level ``__cause__`` guard missed.
    """

    err = httpx2.ConnectError("tls handshake failed", request=request)
    ctx = ssl.SSLError("CERTIFICATE_VERIFY_FAILED")
    err.__context__ = ctx
    return err


def test_sync_client_refuses_to_retry_tls_errors(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A TLS failure must be surfaced, never buried under retries.
    caplog.set_level(logging.WARNING, logger="sasvi")
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        raise _tls_connect_error(request)

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = SVIClient(config=config, auth=StaticTokenProvider("token"))

    # The TLS failure surfaces as a typed SDK error, chained to httpx2.
    with pytest.raises(TLSError) as tls_error:
        client.api.workflows.get_workflows_detailed()
    assert isinstance(tls_error.value.__cause__, httpx2.ConnectError)
    assert not isinstance(tls_error.value, TransientError)

    assert attempts["count"] == 1  # no retry after the TLS failure
    assert any(
        "TLS error during" in record.getMessage() and record.levelno == logging.WARNING
        for record in caplog.records
    )


def test_async_client_refuses_to_retry_tls_errors(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Same guarantee on the async retry loop.
    caplog.set_level(logging.WARNING, logger="sasvi")
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        raise _tls_connect_error(request)

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = SVIClient(config=config, auth=StaticTokenProvider("token"))

    # Async parity for the typed TLS failure.
    with pytest.raises(TLSError) as tls_error:
        asyncio.run(client.api.workflows.get_workflows_detailed_async())
    assert isinstance(tls_error.value.__cause__, httpx2.ConnectError)
    assert not isinstance(tls_error.value, TransientError)

    assert attempts["count"] == 1  # no retry after the TLS failure
    assert any(
        "TLS error during" in record.getMessage() and record.levelno == logging.WARNING
        for record in caplog.records
    )


def _ok_handler(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(200, json={"ok": True})


def _counting_retrying_client(*, enabled: bool) -> tuple[RetryingClient, dict[str, int]]:
    calls = {"count": 0}
    client = RetryingClient(
        base_url="https://viya.example.test",
        max_retries=0,
        retry_statuses=frozenset({503}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0.0,
        http_logging_config=HTTPLoggingConfig(enabled=enabled),
        transport=httpx2.MockTransport(_ok_handler),
    )
    original = client._request_headers

    def spy(kwargs: Any) -> dict[str, str]:
        calls["count"] += 1
        return original(kwargs)

    client._request_headers = spy  # type: ignore[method-assign]
    return client, calls


def _counting_retrying_async_client(*, enabled: bool) -> tuple[RetryingAsyncClient, dict[str, int]]:
    calls = {"count": 0}
    client = RetryingAsyncClient(
        base_url="https://viya.example.test",
        max_retries=0,
        retry_statuses=frozenset({503}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0.0,
        http_logging_config=HTTPLoggingConfig(enabled=enabled),
        transport=httpx2.MockTransport(_ok_handler),
    )
    original = client._request_headers

    def spy(kwargs: Any) -> dict[str, str]:
        calls["count"] += 1
        return original(kwargs)

    client._request_headers = spy  # type: ignore[method-assign]
    return client, calls


def test_sync_request_skips_header_snapshot_when_logging_disabled() -> None:
    # The per-attempt header snapshot + case-insensitive Authorization
    # scan must not run at all when HTTP logging is disabled.
    client, calls = _counting_retrying_client(enabled=False)
    try:
        assert client.request("GET", "/thing").status_code == 200
    finally:
        client.close()
    assert calls["count"] == 0


def test_sync_request_builds_header_snapshot_when_logging_enabled() -> None:
    # With logging on, the snapshot must still be built (unchanged path).
    client, calls = _counting_retrying_client(enabled=True)
    try:
        assert client.request("GET", "/thing").status_code == 200
    finally:
        client.close()
    assert calls["count"] == 1


def test_async_request_skips_header_snapshot_when_logging_disabled() -> None:
    # Async parity for the logging-off short-circuit.
    client, calls = _counting_retrying_async_client(enabled=False)

    async def run() -> httpx2.Response:
        try:
            return await client.request("GET", "/thing")
        finally:
            await client.aclose()

    assert asyncio.run(run()).status_code == 200
    assert calls["count"] == 0


def test_async_request_builds_header_snapshot_when_logging_enabled() -> None:
    # Async parity for the logging-on path.
    client, calls = _counting_retrying_async_client(enabled=True)

    async def run() -> httpx2.Response:
        try:
            return await client.request("GET", "/thing")
        finally:
            await client.aclose()

    assert asyncio.run(run()).status_code == 200
    assert calls["count"] == 1


def test_client_exposes_files_and_folders_raw_apis_but_not_saslogon() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={}))
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )

    assert client.api.files is not None
    assert client.api.folders is not None
    with pytest.raises(AttributeError):
        _ = cast(Any, client.api).saslogon


def test_client_api_namespaces_are_concrete_facades() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={}))
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )

    assert isinstance(client.api.alerts, AlertsAPI)
    assert isinstance(client.api.datahub, DatahubAPI)
    assert isinstance(client.api.files, FilesAPI)
    assert isinstance(client.api.folders, FoldersAPI)
    assert isinstance(client.api.sand, SandAPI)
    assert isinstance(client.api.transport, TransportAPI)
    assert isinstance(client.api.workflows, WorkflowsAPI)


def test_custom_endpoint_client_reuses_auth_retries_and_root_base_url(
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests: list[httpx2.Request] = []
    caplog.set_level(logging.DEBUG, logger="sasvi")

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        assert request.headers["Authorization"] == "Bearer custom-token"
        assert request.headers["X-Test"] == "true"
        assert "User-Agent" in request.headers
        if len(requests) == 1:
            return httpx2.Response(503, json={"message": "retry"})
        return httpx2.Response(200, json={"ok": True})

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test/root",
            service_urls={"workflows": "https://workflow.example.test/custom"},
            default_headers={"X-Test": "true"},
            retry_backoff_seconds=0.0,
            log_http=True,
            log_http_response_body=True,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("custom-token"),
    )

    response = client.custom.get("/extension/ping", params={"start": "0"})

    assert response.json() == {"ok": True}
    assert len(requests) == 2
    assert str(requests[-1].url) == "https://viya.example.test/root/extension/ping?start=0"
    rendered_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "custom endpoint request GET https://viya.example.test/root/extension/ping" in (
        rendered_logs
    )
    assert "HTTP request GET https://viya.example.test/root/extension/ping" in rendered_logs
    assert "HTTP response GET https://viya.example.test/root/extension/ping" in rendered_logs
    assert "Retrying GET https://viya.example.test/root/extension/ping" in rendered_logs
    assert "start=0" not in rendered_logs
    assert "custom-token" not in rendered_logs
    assert "Authorization" not in rendered_logs


def test_custom_endpoint_client_blocks_external_auth_by_default_and_allows_opt_in() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"url": str(request.url)})

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("custom-token"),
    )

    with pytest.raises(AuthConfigurationError, match="allow_external_auth"):
        client.custom.get("http://custom.example.test/direct")
    with pytest.raises(AuthConfigurationError, match="allow_external_auth"):
        client.custom.post("items", base_url="custom.example.test/extension")

    same_origin = client.custom.get("https://viya.example.test/direct")
    external = client.custom.get("http://custom.example.test/direct", allow_external_auth=True)
    explicit_base = client.custom.post(
        "items",
        base_url="custom.example.test/extension",
        json={"name": "Example"},
        allow_external_auth=True,
    )
    async_response = asyncio.run(
        client.custom.post_async(
            "/async",
            base_url="custom.example.test/extension",
            allow_external_auth=True,
        )
    )

    assert same_origin.json()["url"] == "https://viya.example.test/direct"
    assert external.json()["url"] == "http://custom.example.test/direct"
    assert explicit_base.json()["url"] == "https://custom.example.test/extension/items"
    assert async_response.json()["url"] == "https://custom.example.test/extension/async"
    assert all(request.headers["Authorization"] == "Bearer custom-token" for request in requests)
    assert requests[2].content == b'{"name":"Example"}'
    client.close()
    assert client.custom._client.is_closed
    asyncio.run(client.close_async())
    assert client.custom._async_client.is_closed


def test_custom_endpoint_convenience_signatures_expose_common_request_parameters() -> None:
    post_signature = inspect.signature(CustomEndpointClient.post)
    aget_signature = inspect.signature(CustomEndpointClient.get_async)

    for parameter_name in (
        "base_url",
        "headers",
        "params",
        "json",
        "data",
        "files",
        "content",
        "cookies",
        "follow_redirects",
        "timeout",
        "extensions",
        "allow_external_auth",
    ):
        assert parameter_name in post_signature.parameters

    assert not any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD
        for parameter in post_signature.parameters.values()
    )
    assert "params" in aget_signature.parameters
    assert "timeout" in aget_signature.parameters


def test_custom_endpoint_client_exercises_sync_and_async_method_wrappers() -> None:
    sync_requests: list[httpx2.Request] = []
    async_requests: list[httpx2.Request] = []

    def sync_handler(request: httpx2.Request) -> httpx2.Response:
        sync_requests.append(request)
        return httpx2.Response(200, json={"method": request.method, "url": str(request.url)})

    def async_handler(request: httpx2.Request) -> httpx2.Response:
        async_requests.append(request)
        return httpx2.Response(200, json={"method": request.method, "url": str(request.url)})

    custom = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://viya.example.test:443/root",
            sync_httpx_args={"transport": httpx2.MockTransport(sync_handler)},
            async_httpx_args={"transport": httpx2.MockTransport(async_handler)},
        ),
        token_provider=StaticTokenProvider("token"),
    )

    assert (
        custom.put(
            "items/1",
            headers={"X-Request": "put"},
            params={"version": "1"},
            json={"name": "updated"},
            cookies={"session": "sync"},
            follow_redirects=False,
            timeout=5.0,
            extensions={"trace": {"sync": True}},
        ).json()["method"]
        == "PUT"
    )
    assert (
        custom.patch(
            "/items/1",
            data={"status": "active"},
            files={"attachment": ("note.txt", b"hello")},
            allow_external_auth=False,
        ).json()["method"]
        == "PATCH"
    )
    assert (
        custom.delete(
            httpx2.URL("https://viya.example.test/items/1"),
            content=b"delete-body",
            allow_external_auth=False,
        ).json()["method"]
        == "DELETE"
    )

    async def run_async_wrappers() -> list[httpx2.Response]:
        return [
            await custom.get_async(
                "async/read",
                headers={"X-Request": "get"},
                params={"view": "summary"},
            ),
            await custom.put_async(
                "async/1",
                json={"name": "async"},
                cookies={"session": "async"},
                follow_redirects=False,
                timeout=httpx2.Timeout(5.0),
                extensions={"trace": {"async": "put"}},
            ),
            await custom.patch_async(
                "async/1",
                content="patch-body",
                headers={"X-Request": "patch"},
            ),
            await custom.delete_async(
                "async/1",
                data=b"delete-body",
                params={"hard": "true"},
            ),
        ]

    async_responses = asyncio.run(run_async_wrappers())

    assert [response.json()["method"] for response in async_responses] == [
        "GET",
        "PUT",
        "PATCH",
        "DELETE",
    ]
    assert [request.method for request in sync_requests] == ["PUT", "PATCH", "DELETE"]
    assert [request.method for request in async_requests] == ["GET", "PUT", "PATCH", "DELETE"]
    assert str(sync_requests[0].url) == "https://viya.example.test/root/items/1?version=1"
    assert sync_requests[0].headers["X-Request"] == "put"
    assert sync_requests[0].headers["Authorization"] == "Bearer token"
    assert sync_requests[1].headers["Content-Type"].startswith("multipart/form-data")
    assert sync_requests[2].content == b"delete-body"
    assert str(async_requests[0].url) == "https://viya.example.test/root/async/read?view=summary"
    assert async_requests[0].headers["X-Request"] == "get"
    assert str(async_requests[3].url) == "https://viya.example.test/root/async/1?hard=true"
    assert async_requests[3].content == b"delete-body"


def test_custom_endpoint_client_requires_base_url_for_relative_paths_and_closes() -> None:
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={"ok": True}))
    custom = CustomEndpointClient(
        config=SVIConfig(
            base_url=None,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        token_provider=None,
    )

    with pytest.raises(AuthConfigurationError, match="base_url"):
        custom.get("/extension/ping")
    assert custom.get("http://custom.example.test/direct").json() == {"ok": True}

    authenticated_custom = CustomEndpointClient(
        config=SVIConfig(
            base_url=None,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        token_provider=StaticTokenProvider("token"),
    )
    with pytest.raises(AuthConfigurationError, match="trusted origin"):
        authenticated_custom.get("http://custom.example.test/direct")
    assert authenticated_custom.get(
        "http://custom.example.test/direct",
        allow_external_auth=True,
    ).json() == {"ok": True}
    authenticated_custom.close()
    asyncio.run(authenticated_custom.close_async())

    custom.close()
    assert custom._client.is_closed
    asyncio.run(custom.close_async())
    assert custom._async_client.is_closed


def test_client_credentials_token_provider_caches_and_refreshes() -> None:
    issued_tokens: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        token_value = f"token-{len(issued_tokens) + 1}"
        issued_tokens.append(token_value)
        assert str(request.url) == "https://viya.example.test/SASLogon/oauth/token"
        assert request.headers["Authorization"].startswith("Basic ")
        return httpx2.Response(200, json={"access_token": token_value, "expires_in": 60})

    transport = httpx2.MockTransport(handler)
    provider = ClientCredentialsTokenProvider(
        client_id="sdk-client",
        client_secret="sdk-secret",
        base_url="https://viya.example.test",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert provider.get_token() == "token-1"
    assert provider.get_token() == "token-1"

    provider.invalidate()

    assert asyncio.run(provider.get_token_async()) == "token-2"
    assert issued_tokens == ["token-1", "token-2"]


def test_username_password_token_provider_caches_and_refreshes() -> None:
    issued_tokens: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        token_value = f"token-{len(issued_tokens) + 1}"
        issued_tokens.append(token_value)
        assert str(request.url) == "https://viya.example.test/SASLogon/oauth/token"
        assert request.headers["Authorization"].startswith("Basic ")
        body = request.content.decode("utf-8")
        if "grant_type=password" in body:
            assert "username=analyst" in body
            assert "password=secret" in body
            return httpx2.Response(
                200,
                json={
                    "access_token": token_value,
                    "refresh_token": "refresh-1",
                    "expires_in": 0,
                },
            )
        assert "grant_type=refresh_token" in body
        return httpx2.Response(200, json={"access_token": token_value, "expires_in": 60})

    transport = httpx2.MockTransport(handler)
    provider = UsernamePasswordTokenProvider(
        username="analyst",
        password="secret",
        base_url="https://viya.example.test",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert provider.get_token() == "token-1"
    assert provider.get_token() == "token-2"
    provider.invalidate()
    assert asyncio.run(provider.get_token_async()) == "token-3"
    assert issued_tokens == ["token-1", "token-2", "token-3"]


def test_authorization_code_token_provider_prompts_and_refreshes() -> None:
    seen_urls: list[str] = []
    requests: list[tuple[str, str]] = []

    def prompt(url: str) -> str:
        seen_urls.append(url)
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        assert parsed.scheme == "https"
        assert parsed.netloc == "viya.example.test"
        assert parsed.path == "/SASLogon/oauth/authorize"
        assert params["client_id"] == ["sdk-client"]
        assert params["response_type"] == ["code"]
        assert params["code_challenge_method"] == ["S256"]
        assert params["redirect_uri"] == ["urn:ietf:wg:oauth:2.0:oob"]
        assert params["scope"] == ["openid"]
        assert params["code_challenge"][0]
        return "auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = request.content.decode("utf-8")
        requests.append((request.url.path, body))
        assert request.url.path == "/SASLogon/oauth/token"
        if "grant_type=authorization_code" in body:
            assert "code=auth-code" in body
            assert "code_verifier=" in body
            return httpx2.Response(
                200,
                json={
                    "access_token": "token-1",
                    "refresh_token": "refresh-1",
                    "expires_in": 0,
                },
            )
        assert "grant_type=refresh_token" in body
        assert "refresh_token=refresh-1" in body
        return httpx2.Response(
            200,
            json={
                "access_token": "token-2",
                "refresh_token": "refresh-2",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        client_id="sdk-client",
        client_secret="sdk-secret",
        base_url="https://viya.example.test",
        scopes=("openid",),
        prompt_for_code=prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert provider.get_token() == "token-1"
    assert provider.get_token() == "token-2"
    assert len(seen_urls) == 1
    assert len(requests) == 2


def test_authorization_code_token_provider_async_path() -> None:
    prompted_urls: list[str] = []

    def prompt(url: str) -> str:
        prompted_urls.append(url)
        return "async-auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            json={
                "access_token": "async-token",
                "refresh_token": "refresh-token",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        client_id="sdk-client",
        base_url="https://viya.example.test",
        prompt_for_code=prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert asyncio.run(provider.get_token_async()) == "async-token"
    assert len(prompted_urls) == 1


def test_authorization_code_token_provider_reuses_pending_pkce_pair_until_success() -> None:
    prompted_urls: list[str] = []
    attempts = 0

    def prompt(url: str) -> str:
        prompted_urls.append(url)
        return "auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx2.Response(400, json={"error": "invalid_grant"})
        body = request.content.decode("utf-8")
        assert "grant_type=authorization_code" in body
        return httpx2.Response(
            200,
            json={
                "access_token": "token-1",
                "refresh_token": "refresh-1",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        base_url="https://viya.example.test",
        prompt_for_code=prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    # A non-2xx token POST surfaces as a credential-redacted
    # AuthConfigurationError, not a raw httpx2.HTTPStatusError.
    with pytest.raises(AuthConfigurationError) as excinfo:
        provider.get_token()
    assert "auth-code" not in str(excinfo.value)

    assert provider.get_token() == "token-1"
    assert len(prompted_urls) == 2
    assert prompted_urls[0] == prompted_urls[1]


def test_authorization_code_token_provider_accepts_full_redirect_url() -> None:
    seen_bodies: list[str] = []

    def prompt(authorize_url: str) -> str:
        # The callback carries the state of the authorize URL it answers.
        from urllib.parse import parse_qs, urlparse

        state = parse_qs(urlparse(authorize_url).query)["state"][0]
        return f"https://viya.example.test/callback?code=redirect-code&state={state}"

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = request.content.decode("utf-8")
        seen_bodies.append(body)
        assert "code=redirect-code" in body
        return httpx2.Response(
            200,
            json={
                "access_token": "token-1",
                "refresh_token": "refresh-1",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        base_url="https://viya.example.test",
        prompt_for_code=prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert provider.get_token() == "token-1"
    assert len(seen_bodies) == 1


def test_authorization_code_token_provider_defaults_client_id_to_sas_cli() -> None:
    prompted_urls: list[str] = []

    def prompt(url: str) -> str:
        prompted_urls.append(url)
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        assert params["client_id"] == ["sas.cli"]
        return "auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = request.content.decode("utf-8")
        assert "grant_type=authorization_code" in body
        assert "client_id=sas.cli" in body
        return httpx2.Response(
            200,
            json={
                "access_token": "token-1",
                "refresh_token": "refresh-1",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        base_url="https://viya.example.test",
        prompt_for_code=prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert provider.get_token() == "token-1"
    assert len(prompted_urls) == 1


def test_client_injects_base_url_into_authorization_code_provider() -> None:
    prompted_urls: list[str] = []

    def prompt(url: str) -> str:
        prompted_urls.append(url)
        parsed = urlparse(url)
        assert parsed.netloc == "viya.example.test"
        return "auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/SASLogon/oauth/token":
            assert str(request.url) == "https://viya.example.test/SASLogon/oauth/token"
            return httpx2.Response(
                200,
                json={
                    "access_token": "token-1",
                    "refresh_token": "refresh-1",
                    "expires_in": 3600,
                },
            )
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        prompt_for_code=prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    client = SVIClient(
        base_url="https://viya.example.test",
        auth=provider,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    # The SDK now builds a *new* provider via dataclasses.replace
    # instead of mutating the caller-supplied one. Assert against client.auth.
    assert provider.base_url is None
    assert isinstance(client.auth, AuthorizationCodeTokenProvider)
    assert client.auth.base_url == "https://viya.example.test"
    assert prompted_urls == []
    assert client.auth.get_token() == "token-1"
    assert len(prompted_urls) == 1


def test_client_injects_verify_ssl_and_httpx_args_into_authorization_code_provider() -> None:
    prompted_urls: list[str] = []

    def prompt(url: str) -> str:
        prompted_urls.append(url)
        return "auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/SASLogon/oauth/token"
        return httpx2.Response(
            200,
            json={
                "access_token": "token-1",
                "refresh_token": "refresh-1",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        prompt_for_code=prompt,
    )

    client = SVIClient(
        base_url="https://viya.example.test",
        auth=provider,
        verify_ssl=False,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    # Caller's provider remains untouched; client.auth carries the
    # replaced configuration.
    assert provider.verify_ssl is True
    assert isinstance(client.auth, AuthorizationCodeTokenProvider)
    assert client.auth.verify_ssl is False
    assert client.auth.sync_httpx_args == {"transport": transport}
    assert client.auth.async_httpx_args == {"transport": transport}
    assert prompted_urls == []
    assert client.auth.get_token() == "token-1"
    assert len(prompted_urls) == 1


def test_client_inherits_verify_ssl_from_authorization_code_provider(caplog) -> None:
    prompted_urls: list[str] = []

    def prompt(_: str) -> str:
        prompted_urls.append("prompted")
        return "auth-code"

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            json={
                "access_token": "token-1",
                "refresh_token": "refresh-1",
                "expires_in": 3600,
            },
        )

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        prompt_for_code=prompt,
        verify_ssl=False,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    import logging as _logging

    with caplog.at_level(_logging.WARNING, logger="sasvi._client"):
        client = SVIClient(
            base_url="https://viya.example.test",
            auth=provider,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        )

    # Data-plane verify_ssl is NO LONGER silently downgraded from a
    # weaker auth-provider value. The runtime keeps verify_ssl=True and the
    # SDK emits a WARNING so the misconfiguration is visible.
    assert client.runtime_config.verify_ssl is True
    assert any(
        "differs from SVIClient verify_ssl" in record.message for record in caplog.records
    ), "Expected a warning on cross-plane verify_ssl divergence"
    assert prompted_urls == []
    assert client.auth.get_token() == "token-1"
    assert len(prompted_urls) == 1


def test_client_injects_base_url_into_client_credentials_provider() -> None:
    seen_paths: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen_paths.append(request.url.path)
        if request.url.path == "/SASLogon/oauth/token":
            return httpx2.Response(
                200,
                json={"access_token": "token-1", "expires_in": 3600},
            )
        assert request.headers["Authorization"] == "Bearer token-1"
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    provider = ClientCredentialsTokenProvider(
        client_id="sdk-client",
        client_secret="sdk-secret",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    client = SVIClient(
        base_url="https://viya.example.test",
        auth=provider,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    # Original provider is untouched; client.auth holds the bound copy.
    assert provider.base_url is None
    assert isinstance(client.auth, ClientCredentialsTokenProvider)
    assert client.auth.base_url == "https://viya.example.test"
    assert seen_paths == []
    response = client.api.workflows.get_workflows_detailed()
    assert seen_paths[0] == "/SASLogon/oauth/token"
    assert response.parsed is not None
    assert response.parsed.count == 0


def test_constructor_uses_static_token_from_env_when_auth_not_provided() -> None:
    original = dict(os.environ)
    os.environ["SASVI_ACCESS_TOKEN"] = "env-token"
    try:
        client = SVIClient(base_url="https://viya.example.test")
    finally:
        os.environ.clear()
        os.environ.update(original)

    assert isinstance(client.auth, StaticTokenProvider)
    assert client.auth.token == "env-token"


def test_constructor_uses_client_credentials_from_env_when_auth_not_provided() -> None:
    original = dict(os.environ)
    requests: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.path)
        if request.url.path == "/SASLogon/oauth/token":
            return httpx2.Response(200, json={"access_token": "env-token", "expires_in": 3600})
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    os.environ["SASVI_CLIENT_ID"] = "env-client"
    os.environ["SASVI_CLIENT_SECRET"] = "env-secret"
    try:
        client = SVIClient(
            base_url="https://viya.example.test",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        )
    finally:
        os.environ.clear()
        os.environ.update(original)

    assert isinstance(client.auth, ClientCredentialsTokenProvider)
    assert requests == []
    response = client.api.workflows.get_workflows_detailed()
    assert response.parsed is not None
    assert requests[0] == "/SASLogon/oauth/token"


def test_constructor_uses_password_auth_from_env_when_auth_not_provided() -> None:
    original = dict(os.environ)
    requests: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.path)
        if request.url.path == "/SASLogon/oauth/token":
            return httpx2.Response(200, json={"access_token": "env-token", "expires_in": 3600})
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    os.environ["SASVI_USERNAME"] = "analyst"
    os.environ["SASVI_PASSWORD"] = "secret"
    try:
        client = SVIClient(
            base_url="https://viya.example.test",
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        )
    finally:
        os.environ.clear()
        os.environ.update(original)

    assert isinstance(client.auth, UsernamePasswordTokenProvider)
    assert requests == []
    response = client.api.workflows.get_workflows_detailed()
    assert response.parsed is not None
    assert requests == ["/SASLogon/oauth/token", "/svi-datahub/workflows/"]


def test_from_env_prefers_static_token() -> None:
    original = dict(os.environ)
    os.environ["SASVI_BASE_URL"] = "viya.example.test"
    os.environ["SASVI_ACCESS_TOKEN"] = "env-token"
    try:
        client = SVIClient.from_env()
    finally:
        os.environ.clear()
        os.environ.update(original)

    assert isinstance(client.auth, StaticTokenProvider)
    assert client.runtime_config.base_url == "https://viya.example.test"


def test_package_logging_can_be_configured_from_helper_client_and_env() -> None:
    sdk_logger = logging.getLogger("sasvi")
    root_logger = logging.getLogger()
    original_sdk_level = sdk_logger.level
    original_root_level = root_logger.level
    original = dict(os.environ)

    try:
        configure_logging("INFO")
        assert sdk_logger.level == logging.INFO
        assert root_logger.level == original_root_level

        client = SVIClient(
            base_url="https://viya.example.test",
            auth=StaticTokenProvider("token"),
            log_level="DEBUG",
        )
        assert client.runtime_config.log_level == logging.DEBUG
        assert client.runtime_config.to_dict()["log_level"] == "DEBUG"
        assert sdk_logger.level == logging.DEBUG
        client.close()

        # Config= used to win over a sibling log_level without a word.
        with pytest.raises(SVIConfigurationError, match="log_level"):
            SVIClient(
                config=SVIConfig(base_url="https://viya.example.test", log_level="ERROR"),
                auth=StaticTokenProvider("token"),
                log_level="DEBUG",
            )
        config_client = SVIClient(
            config=SVIConfig(base_url="https://viya.example.test", log_level="ERROR"),
            auth=StaticTokenProvider("token"),
        )
        assert config_client.runtime_config.log_level == logging.ERROR
        assert sdk_logger.level == logging.ERROR
        config_client.close()

        os.environ["SASVI_BASE_URL"] = "https://viya.example.test"
        os.environ["SASVI_ACCESS_TOKEN"] = "env-token"
        os.environ["SASVI_LOG_LEVEL"] = "warning"
        os.environ["SASVI_LOG_HTTP"] = "true"
        os.environ["SASVI_LOG_HTTP_LEVEL"] = "info"
        os.environ["SASVI_LOG_HTTP_RESPONSE_BODY"] = "true"
        os.environ["SASVI_LOG_HTTP_BODY_LIMIT"] = "32"
        env_client = SVIClient.from_env()
        assert env_client.runtime_config.log_level == logging.WARNING
        assert env_client.runtime_config.log_http is True
        assert env_client.runtime_config.log_http_level == logging.INFO
        assert env_client.runtime_config.log_http_response_body is True
        assert env_client.runtime_config.log_http_body_limit == 32
        assert sdk_logger.level == logging.WARNING
        env_client.close()

        os.environ["SASVI_LOG_LEVEL"] = "chatty"
        # A bad level name is a configuration error, not a bare ValueError.
        with pytest.raises(SVIConfigurationError, match="log_level"):
            SVIClient.from_env()
    finally:
        sdk_logger.setLevel(original_sdk_level)
        root_logger.setLevel(original_root_level)
        os.environ.clear()
        os.environ.update(original)


def test_from_env_uses_client_credentials_when_no_access_token() -> None:
    original = dict(os.environ)
    requests: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.path)
        if request.url.path == "/SASLogon/oauth/token":
            return httpx2.Response(200, json={"access_token": "token-1", "expires_in": 3600})
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    os.environ["SASVI_BASE_URL"] = "https://viya.example.test"
    os.environ["SASVI_CLIENT_ID"] = "client-id"
    os.environ["SASVI_CLIENT_SECRET"] = "client-secret"
    os.environ["SASVI_SCOPES"] = "scope-a,scope-b"
    try:
        client = SVIClient.from_env(
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        )
    finally:
        os.environ.clear()
        os.environ.update(original)

    assert isinstance(client.auth, ClientCredentialsTokenProvider)
    assert tuple(client.auth.scopes) == ("scope-a", "scope-b")
    assert requests == []
    response = client.api.workflows.get_workflows_detailed()
    assert response.parsed is not None
    assert requests == ["/SASLogon/oauth/token", "/svi-datahub/workflows/"]


def test_from_env_uses_password_auth_when_no_token_or_client_credentials() -> None:
    original = dict(os.environ)
    requests: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.path)
        if request.url.path == "/SASLogon/oauth/token":
            return httpx2.Response(200, json={"access_token": "token-1", "expires_in": 3600})
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    os.environ["SASVI_BASE_URL"] = "https://viya.example.test"
    os.environ["SASVI_USERNAME"] = "analyst"
    os.environ["SASVI_PASSWORD"] = "secret"
    try:
        client = SVIClient.from_env(
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        )
    finally:
        os.environ.clear()
        os.environ.update(original)

    assert isinstance(client.auth, UsernamePasswordTokenProvider)
    assert requests == []
    response = client.api.workflows.get_workflows_detailed()
    assert response.parsed is not None
    assert requests == ["/SASLogon/oauth/token", "/svi-datahub/workflows/"]


def test_from_env_requires_base_url() -> None:
    original = dict(os.environ)
    os.environ.pop("SASVI_BASE_URL", None)
    try:
        try:
            SVIClient.from_env()
        except AuthConfigurationError as exc:
            assert "SASVI_BASE_URL" in str(exc)
        else:
            raise AssertionError("Expected AuthConfigurationError")
    finally:
        os.environ.clear()
        os.environ.update(original)


def test_from_env_requires_supported_auth_configuration() -> None:
    original = dict(os.environ)
    os.environ["SASVI_BASE_URL"] = "https://viya.example.test"
    for name in (
        "SASVI_ACCESS_TOKEN",
        "SASVI_CLIENT_ID",
        "SASVI_CLIENT_SECRET",
        "SASVI_USERNAME",
        "SASVI_PASSWORD",
    ):
        os.environ.pop(name, None)
    try:
        try:
            SVIClient.from_env()
        except AuthConfigurationError as exc:
            assert "Set SASVI_ACCESS_TOKEN" in str(exc)
        else:
            raise AssertionError("Expected AuthConfigurationError")
    finally:
        os.environ.clear()
        os.environ.update(original)


@pytest.mark.parametrize("provider_env", ["password", "client_credentials"])
def test_from_env_builds_its_own_provider_with_the_explicit_verify_ssl(
    provider_env: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The SDK-built provider started with the environment value, then the
    client-level override was inherited with a WARNING that blamed a provider the
    caller never passed and told them to pass verify_ssl, which they had."""
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.test")
    monkeypatch.delenv("SASVI_VERIFY_SSL", raising=False)
    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)
    if provider_env == "password":
        monkeypatch.setenv("SASVI_USERNAME", "analyst")
        monkeypatch.setenv("SASVI_PASSWORD", "secret")
        monkeypatch.delenv("SASVI_CLIENT_ID", raising=False)
        monkeypatch.delenv("SASVI_CLIENT_SECRET", raising=False)
    else:
        monkeypatch.setenv("SASVI_CLIENT_ID", "app")
        monkeypatch.setenv("SASVI_CLIENT_SECRET", "secret")
        monkeypatch.delenv("SASVI_USERNAME", raising=False)
        monkeypatch.delenv("SASVI_PASSWORD", raising=False)
    caplog.set_level(logging.WARNING, logger="sasvi")

    client = SVIClient.from_env(verify_ssl=False)

    assert client.runtime_config.verify_ssl is False
    assert client.auth is not None
    assert client.auth.verify_ssl is False
    assert not [r for r in caplog.records if "inheriting the SVIClient" in r.getMessage()]


def test_from_env_rejects_invalid_verify_ssl_value() -> None:
    from sasvi.errors import SVIConfigurationError

    original = dict(os.environ)
    os.environ["SASVI_BASE_URL"] = "https://viya.example.test"
    os.environ["SASVI_ACCESS_TOKEN"] = "env-token"
    os.environ["SASVI_VERIFY_SSL"] = "maybe"
    try:
        try:
            SVIClient.from_env()
        except SVIConfigurationError as exc:
            assert "SASVI_VERIFY_SSL" in str(exc)
        else:
            raise AssertionError("Expected SVIConfigurationError")
    finally:
        os.environ.clear()
        os.environ.update(original)


def test_runtime_can_build_non_workflow_clients() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.headers["Authorization"] == "Bearer alerts-token"
        return httpx2.Response(200, json={"alertId": "alert-1"})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    client = SVIClient(config=config, auth=StaticTokenProvider("alerts-token"))
    response = client.api.alerts.get_alerts()

    assert response is not None
    assert response.alert_id == "alert-1"
    client.close()


def test_aclose_closes_async_client_without_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = SVIClient(config=config, auth=StaticTokenProvider("alerts-token"))

    asyncio.run(client.api.workflows.get_workflows_async())
    asyncio.run(client.close_async())


def test_raw_methods_live_under_api_namespace() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/svi-datahub/workflows/":
            return httpx2.Response(200, json={"count": 0, "items": []})
        if request.url.path == "/svi-alert/alerts":
            return httpx2.Response(200, json={"alertId": "alert-1"})
        if request.url.path == "/svi-datahub/admin/lists":
            return httpx2.Response(
                200,
                json={
                    "name": "referenceLists",
                    "count": 1,
                    "items": [
                        {
                            "name": "Priority",
                            "label": "Priority",
                            "description": "",
                        }
                    ],
                },
            )
        if request.url.path == "/svi-sand/admin/config/types":
            return httpx2.Response(200, json={"count": 0, "items": []})
        raise AssertionError(f"Unexpected request: {request.url}")

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = SVIClient(config=config, auth=StaticTokenProvider("token"))

    assert client.api.workflows.get_workflows() is not None
    assert client.api.alerts.get_alerts() is not None
    assert client.api.datahub.get_reference_list_or_lists() is not None
    assert client.api.sand.get_types() is not None


def test_client_exposes_capability_modules_alongside_api_namespace() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    assert hasattr(client.api, "alerts")
    assert hasattr(client.api, "datahub")
    assert hasattr(client.api, "sand")
    assert hasattr(client.api, "workflows")
    assert client.admin is not None
    assert client.documents is not None
    assert client.alerts is not None
    assert client.search is not None
    assert client.workflows is not None
    assert client.admin.reference_lists is not None
    assert client.admin.entity_types is not None
    assert not hasattr(client, "reference_lists")
    assert not hasattr(client, "entities")


def test_generated_enum_checks_accept_common_case_variants() -> None:
    assert check_sheet_cell_type("Live") == "LIVE"
    assert check_participant_rep_type("group") == "GROUP"


def test_extended_scenario_fired_event_accepts_scalar_or_list_value_payloads() -> None:
    scalar = ExtendedScenarioFiredEventRep.from_dict({
        "scenarioFiredEventId": "sfe-1",
        "value": "abc",
        "valueType": "TEXT",
    })
    sequence = ExtendedScenarioFiredEventRep.from_dict({
        "scenarioFiredEventId": "sfe-2",
        "value": ["a", "b"],
        "valueType": "TEXT",
    })

    assert scalar.value == "abc"
    assert sequence.value == ["a", "b"]


def test_config_domain_entity_types_use_datahub_api_namespace() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    entity_type = EntityType(name="Person", label="Person")
    calls: list[tuple[str, dict[str, object]]] = []

    def fake_list(**kwargs: object) -> list[EntityType]:
        calls.append(("list", dict(kwargs)))
        return [entity_type]

    def fake_get(**kwargs: object) -> EntityType:
        calls.append(("get", dict(kwargs)))
        return entity_type

    datahub_api = cast(Any, client.api.datahub)
    datahub_api.get_all_stored_objects = fake_list
    datahub_api.get_stored_object_by_name = fake_get

    listed = client.admin.entity_types.list(exclude_unauthorized=True)
    fetched = client.admin.entity_types.get(name="Person")

    assert len(listed) == 1
    assert listed[0].name == "Person"
    assert listed[0].raw == entity_type
    assert fetched is not None
    assert fetched.name == "Person"
    assert fetched.raw == entity_type
    assert calls == [
        ("list", {"exclude_unauthorized": True}),
        ("get", {"name": "Person", "exclude_unauthorized": False}),
    ]


def test_config_domain_reference_lists_and_admin_services_dispatch() -> None:
    search_type_paths: list[str] = []

    def sand(request: httpx2.Request) -> httpx2.Response:
        # The search-type read goes over the wire; the facade seam that
        # let a test patch it is gone.
        if "/admin/config/types/" in request.url.path:
            search_type_paths.append(request.url.path)
            return httpx2.Response(200, json={"name": "account"})
        return httpx2.Response(500)

    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(sand)},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    calls: list[tuple[str, dict[str, object]]] = []

    datahub_api = cast(Any, client.api.datahub)
    alerts_api = cast(Any, client.api.alerts)

    def fake_reference_lists(**kwargs: object) -> dict[str, object]:
        calls.append(("reference_lists", dict(kwargs)))
        return {"items": []}

    def fake_data_stores(**kwargs: object) -> list[dict[str, object]]:
        calls.append(("data_stores", dict(kwargs)))
        return []

    def fake_create_data_store(**kwargs: object) -> dict[str, object]:
        calls.append(("create_data_store", dict(kwargs)))
        return {"id": "store-1"}

    def fake_get_data_store(**kwargs: object) -> dict[str, object]:
        calls.append(("get_data_store", dict(kwargs)))
        return {"id": "store-1", "name": "Warehouse"}

    def fake_get_data_store_by_name(**kwargs: object) -> dict[str, object]:
        calls.append(("get_data_store_by_name", dict(kwargs)))
        return {"id": "store-1", "name": "Warehouse"}

    def fake_update_data_store(**kwargs: object) -> dict[str, object]:
        calls.append(("update_data_store", dict(kwargs)))
        return {"id": "store-1", "name": "Warehouse Updated"}

    def fake_delete_data_store(**kwargs: object) -> dict[str, object]:
        calls.append(("delete_data_store", dict(kwargs)))
        return {"deleted": True}

    def fake_create_connection_test(**kwargs: object) -> dict[str, object]:
        calls.append(("create_connection_test", dict(kwargs)))
        return {"status": "ok"}

    def fake_repair_data_store(**kwargs: object) -> dict[str, object]:
        calls.append(("repair_data_store", dict(kwargs)))
        return {"status": "repairing"}

    def fake_get_default_data_store(**kwargs: object) -> dict[str, object]:
        calls.append(("get_default_data_store", dict(kwargs)))
        return {"id": "default-store", "name": "Default Warehouse"}

    def fake_get_supported_database_types(**kwargs: object) -> dict[str, object]:
        calls.append(("get_supported_database_types", dict(kwargs)))
        return {"items": [{"name": "postgres"}]}

    def fake_get_data_store_credentials(**kwargs: object) -> dict[str, object]:
        calls.append(("get_data_store_credentials", dict(kwargs)))
        return {"username": "sdk-user"}

    def fake_get_table_names(**kwargs: object) -> dict[str, object]:
        calls.append(("get_table_names", dict(kwargs)))
        return {"items": ["accounts"]}

    def fake_get_table_details_default_schema(**kwargs: object) -> dict[str, object]:
        calls.append(("get_table_details_default_schema", dict(kwargs)))
        return {"tableName": "accounts"}

    def fake_create_queue(**kwargs: object) -> dict[str, object]:
        calls.append(("create_queue", dict(kwargs)))
        return {"id": "queue-1"}

    datahub_api.get_reference_list_or_lists = fake_reference_lists
    datahub_api.get_all_data_stores = fake_data_stores
    datahub_api.create_data_store = fake_create_data_store
    datahub_api.get_data_store = fake_get_data_store
    datahub_api.get_data_store_by_name = fake_get_data_store_by_name
    datahub_api.update_data_store = fake_update_data_store
    datahub_api.delete_data_store = fake_delete_data_store
    datahub_api.create_connection_test = fake_create_connection_test
    datahub_api.repair_data_store = fake_repair_data_store
    datahub_api.get_default_data_store = fake_get_default_data_store
    datahub_api.get_supported_database_types = fake_get_supported_database_types
    datahub_api.get_data_store_credentials = fake_get_data_store_credentials
    datahub_api.get_table_names = fake_get_table_names
    datahub_api.get_table_details_default_schema = fake_get_table_details_default_schema
    alerts_api.create_queue = fake_create_queue
    # Data-store `get` and `update` read `get_data_store_detailed` for the ETag.
    mirror_detailed(datahub_api)

    assert client.admin.reference_lists.list() == []
    assert client.admin.data_stores.list(include_internal=True) == []
    created_store = client.admin.data_stores.create(body={"name": "Warehouse"})
    assert created_store is not None
    assert created_store.id == "store-1"
    fetched_store = client.admin.data_stores.get(data_store_id="store-1")
    assert fetched_store is not None
    assert fetched_store.id == "store-1"
    assert fetched_store.name == "Warehouse"
    fetched_by_name = client.admin.data_stores.get_by_name(name="Warehouse")
    assert fetched_by_name is not None
    assert fetched_by_name.id == "store-1"
    updated_store = client.admin.data_stores.update(
        data_store_id="store-1",
        body={"name": "Warehouse Updated"},
        if_match="etag-1",
    )
    assert updated_store is not None
    assert updated_store.name == "Warehouse Updated"
    assert updated_store.to_dict()["name"] == "Warehouse Updated"
    assert client.admin.data_stores.delete(data_store_id="store-1") is None
    assert client.admin.data_stores.test_connection(body={"name": "Warehouse"}) == {"status": "ok"}
    assert client.admin.data_stores.repair(
        data_store_name="Warehouse",
        body={"mode": "soft"},
    ) == {"status": "repairing"}
    default_store = client.admin.data_stores.default()
    assert default_store is not None
    assert default_store.id == "default-store"
    assert client.admin.data_stores.supported_database_types(include_all=True) == {
        "items": [{"name": "postgres"}]
    }
    assert client.admin.data_stores.credentials(data_store_id="store-1") == {"username": "sdk-user"}
    assert client.admin.data_stores.table_names(data_store_id="store-1") == {"items": ["accounts"]}
    assert client.admin.data_stores.table_details(
        data_store_id="store-1",
        table_name="accounts",
    ) == {"tableName": "accounts"}
    created_queue = client.admin.queues.create(body={"name": "Ops"})
    assert created_queue is not None
    assert created_queue.id == "queue-1"
    search_type = client.admin.search_types.get(name="account")
    assert search_type is not None
    assert search_type.id == "account"
    assert search_type.name == "account"
    assert calls == [
        ("reference_lists", {"start": 0, "limit": 1000}),
        ("data_stores", {"include_internal": "true"}),
        ("create_data_store", {"body": {"name": "Warehouse"}}),
        ("get_data_store", {"data_store_id": "store-1"}),
        ("get_data_store_by_name", {"name": "Warehouse"}),
        # The update checks the caller's ETag against the record before the PUT.
        ("get_data_store", {"data_store_id": "store-1"}),
        (
            "update_data_store",
            {
                "data_store_id": "store-1",
                "body": {"name": "Warehouse Updated"},
                "if_match": "etag-1",
            },
        ),
        ("delete_data_store", {"data_store_id": "store-1"}),
        ("create_connection_test", {"body": {"name": "Warehouse"}}),
        ("repair_data_store", {"data_store_name": "Warehouse", "body": {"mode": "soft"}}),
        ("get_default_data_store", {}),
        ("get_supported_database_types", {"include_all": True}),
        ("get_data_store_credentials", {"data_store_id": "store-1"}),
        ("get_table_names", {"data_store_id": "store-1"}),
        (
            "get_table_details_default_schema",
            {"data_store_id": "store-1", "table_name": "accounts"},
        ),
        ("create_queue", {"body": {"name": "Ops"}}),
    ]
    assert [path.rsplit("/", 1)[-1] for path in search_type_paths] == ["account"]


def test_config_data_stores_missing_get_returns_none_on_404() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    datahub_api = cast(Any, client.api.datahub)
    datahub_api.get_data_store = lambda **kwargs: SasError(
        message="Not found",
        http_status_code=404,
    )
    mirror_detailed(datahub_api)

    assert client.admin.data_stores.get(data_store_id="missing-store") is None


def test_config_domain_alert_admin_wrappers_dispatch() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    calls: list[tuple[str, dict[str, object]]] = []
    datahub_api = cast(Any, client.api.datahub)
    alerts_api = cast(Any, client.api.alerts)

    def record(name: str, payload: dict[str, object]) -> None:
        calls.append((name, payload))

    def datahub_call(name: str, response: object):
        def _handler(**kwargs: object) -> object:
            record(name, dict(kwargs))
            return response

        return _handler

    def alerts_call(name: str, response: object):
        def _handler(**kwargs: object) -> object:
            record(name, dict(kwargs))
            return response

        return _handler

    datahub_api.create_condition_evaluations = datahub_call(
        "create_condition_evaluations",
        {"result": "ok"},
    )
    datahub_api.get_all_transaction_types = datahub_call(
        "get_all_transaction_types",
        [{"transactionTypeId": "txn-1", "transactionTypeName": "Wire"}],
    )
    datahub_api.get_transaction_type = datahub_call(
        "get_transaction_type",
        {"transactionTypeId": "txn-1", "transactionTypeName": "Wire"},
    )
    datahub_api.get_transaction_type_by_name = datahub_call(
        "get_transaction_type_by_name",
        {"transactionTypeId": "txn-1", "transactionTypeName": "Wire"},
    )
    datahub_api.reconstruct_transaction = datahub_call(
        "reconstruct_transaction",
        {"transactionTypeId": "txn-2", "transactionTypeName": "ACH"},
    )

    alerts_api.get_queues = alerts_call(
        "get_queues",
        [{"queueId": "queue-1", "queueName": "Ops"}],
    )
    alerts_api.get_queue = alerts_call(
        "get_queue",
        {"queueId": "queue-1", "queueName": "Ops"},
    )
    alerts_api.create_queue = alerts_call(
        "create_queue",
        {"queueId": "queue-2", "queueName": "Fraud Ops"},
    )
    alerts_api.update_queue = alerts_call(
        "update_queue",
        {"queueId": "queue-1", "queueName": "Ops Updated"},
    )
    alerts_api.delete_queue = alerts_call("delete_queue", {"deleted": True})

    alerts_api.get_domains = alerts_call(
        "get_domains",
        [{"domainId": "domain-1", "domainName": "Fraud"}],
    )
    alerts_api.get_domain = alerts_call(
        "get_domain",
        {"domainId": "domain-1", "domainName": "Fraud"},
    )
    alerts_api.create_domains = alerts_call(
        "create_domains",
        {"domainId": "domain-2", "domainName": "Risk"},
    )
    alerts_api.update_domain = alerts_call(
        "update_domain",
        {"domainId": "domain-1", "domainName": "Fraud Updated"},
    )
    alerts_api.delete_domain = alerts_call("delete_domain", {"deleted": True})
    alerts_api.get_domain_queues = alerts_call(
        "get_domain_queues",
        [{"queueId": "queue-3", "queueName": "Domain Queue"}],
    )
    alerts_api.get_tags = alerts_call(
        "get_tags",
        [{"scenarioTagId": "tag-1", "scenarioTagName": "Fraud"}],
    )

    alerts_api.get_all_strategies = alerts_call(
        "get_all_strategies",
        [{"strategyId": "strategy-1", "strategyName": "Escalation"}],
    )
    alerts_api.create_strategy = alerts_call(
        "create_strategy",
        {"strategyId": "strategy-2", "strategyName": "New Escalation"},
    )
    # `strategies.update` reads the strategy's ETag before the PUT.
    alerts_api.get_strategies = alerts_call(
        "get_strategies",
        {"strategyId": "strategy-1", "strategyName": "Escalation"},
    )
    alerts_api.update_strategy = alerts_call(
        "update_strategy",
        {"strategyId": "strategy-1", "strategyName": "Escalation Updated"},
    )
    alerts_api.delete_strategy = alerts_call("delete_strategy", {"deleted": True})
    alerts_api.get_alerts_by_strategy = alerts_call(
        "get_alerts_by_strategy",
        {"items": [{"id": "alert-1"}]},
    )
    alerts_api.get_extended_alerts_by_strategy = alerts_call(
        "get_extended_alerts_by_strategy",
        {"items": [{"alertId": "alert-1"}]},
    )
    alerts_api.get_active_scenario_fired_events_by_strategy = alerts_call(
        "get_active_scenario_fired_events_by_strategy",
        {"items": [{"scenarioFiredEventId": "sfe-1"}]},
    )
    alerts_api.get_scenarios_by_strategy = alerts_call(
        "get_scenarios_by_strategy",
        {"items": [{"scenarioId": "scenario-1"}]},
    )

    alerts_api.get_scenario_tags = alerts_call(
        "get_scenario_tags",
        [{"scenarioTagId": "tag-2", "scenarioTagName": "Payments"}],
    )
    alerts_api.get_scenario_tag = alerts_call(
        "get_scenario_tag",
        {"scenarioTagId": "tag-2", "scenarioTagName": "Payments"},
    )
    alerts_api.create_scenario_tags = alerts_call(
        "create_scenario_tags",
        {"scenarioTagId": "tag-3", "scenarioTagName": "Cyber"},
    )
    alerts_api.update_scenario_tags = alerts_call(
        "update_scenario_tags",
        {"scenarioTagId": "tag-2", "scenarioTagName": "Payments Updated"},
    )
    alerts_api.delete_scenario_tag = alerts_call("delete_scenario_tag", {"deleted": True})

    alerts_api.get_triage_definitions = alerts_call(
        "get_triage_definitions",
        [{"triageDefinitionId": "triage-1", "triageDefinitionName": "Default"}],
    )
    alerts_api.get_triage_definition = alerts_call(
        "get_triage_definition",
        {"triageDefinitionId": "triage-1", "triageDefinitionName": "Default"},
    )
    alerts_api.create_triage_definitions = alerts_call(
        "create_triage_definitions",
        {"triageDefinitionId": "triage-2", "triageDefinitionName": "Escalated"},
    )
    alerts_api.update_triage_definitions = alerts_call(
        "update_triage_definitions",
        {"triageDefinitionId": "triage-1", "triageDefinitionName": "Default Updated"},
    )

    alerts_api.get_collection_routing_rules = alerts_call(
        "get_collection_routing_rules",
        [{"routingRuleId": "route-1", "routingRuleName": "Fraud Route"}],
    )
    alerts_api.get_routing_rule = alerts_call(
        "get_routing_rule",
        {"routingRuleId": "route-1", "routingRuleName": "Fraud Route"},
    )
    alerts_api.create_routing_rules = alerts_call(
        "create_routing_rules",
        {"routingRuleId": "route-2", "routingRuleName": "Risk Route"},
    )
    alerts_api.update_routing_rules = alerts_call(
        "update_routing_rules",
        {"routingRuleId": "route-1", "routingRuleName": "Fraud Route Updated"},
    )
    alerts_api.get_config = alerts_call(
        "get_config", SimpleNamespace(payload=io.BytesIO(b"PK-package"))
    )
    alerts_api.create_handle_import = alerts_call(
        "create_handle_import",
        {"status": "imported"},
    )
    alerts_api.create_handle_import_async = alerts_call(
        "create_handle_import_async",
        {"jobId": "job-1", "taskId": "task-1"},
    )
    alerts_api.get_alert_fields = alerts_call(
        "get_alert_fields",
        {"items": [{"name": "score"}]},
    )
    alerts_api.get_stored_object_rep = alerts_call(
        "get_stored_object_rep",
        {"objectType": "Alert"},
    )
    alerts_api.get_alerting_event_metadata_fields = alerts_call(
        "get_alerting_event_metadata_fields",
        {"items": [{"name": "eventType"}]},
    )
    alerts_api.create_summaries = alerts_call(
        "create_summaries",
        {"items": [{"scenarioId": "scenario-1", "count": 2}]},
    )
    alerts_api.get_all_scenario_dispositions = alerts_call(
        "get_all_scenario_dispositions",
        {"items": [{"scenarioId": "scenario-1", "dispositionId": "disp-1"}]},
    )
    alerts_api.get_scenario_disposition = alerts_call(
        "get_scenario_disposition",
        {"scenarioId": "scenario-1", "dispositionId": "disp-1"},
    )
    alerts_api.create_perform_actions = alerts_call(
        "create_perform_actions",
        {"performed": 1},
    )
    alerts_api.get_enrichment_fields = alerts_call(
        "get_enrichment_fields",
        [{"enrichmentFieldId": "enrich-1", "enrichmentFieldName": "Country"}],
    )
    alerts_api.get_enrichment_field = alerts_call(
        "get_enrichment_field",
        {"enrichmentFieldId": "enrich-1", "enrichmentFieldName": "Country"},
    )
    alerts_api.create_enrichment_field = alerts_call(
        "create_enrichment_field",
        {"enrichmentFieldId": "enrich-2", "enrichmentFieldName": "Severity"},
    )
    alerts_api.update_enrichment_fields = alerts_call(
        "update_enrichment_fields",
        {"enrichmentFieldId": "enrich-1", "enrichmentFieldName": "Country Updated"},
    )
    alerts_api.get_dispositions_all = alerts_call(
        "get_dispositions_all",
        [
            {
                "alertDispositionId": "disp-1",
                "alertDispositionName": "Escalate",
                "resolutionCode": "PRODUCTIVE",
            }
        ],
    )
    alerts_api.get_alert_disposition = alerts_call(
        "get_alert_disposition",
        {
            "alertDispositionId": "disp-1",
            "alertDispositionName": "Escalate",
            "resolutionCode": "PRODUCTIVE",
        },
    )
    alerts_api.create_disposition = alerts_call(
        "create_disposition",
        {
            "alertDispositionId": "disp-2",
            "alertDispositionName": "Close",
            "resolutionCode": "NON_PRODUCTIVE",
        },
    )
    alerts_api.update_alert_dispositions = alerts_call(
        "update_alert_dispositions",
        {
            "alertDispositionId": "disp-1",
            "alertDispositionName": "Escalate Updated",
            "resolutionCode": "PRODUCTIVE",
        },
    )
    alerts_api.delete_alert_disposition = alerts_call(
        "delete_alert_disposition",
        {"deleted": True},
    )
    alerts_api.get_dispositions_for_alert = alerts_call(
        "get_dispositions_for_alert",
        [
            {
                "alertDispositionId": "disp-1",
                "alertDispositionName": "Escalate",
                "resolutionCode": "PRODUCTIVE",
            }
        ],
    )
    alerts_api.get_dispositions_for_strategy = alerts_call(
        "get_dispositions_for_strategy",
        [
            {
                "alertDispositionId": "disp-2",
                "alertDispositionName": "Close",
                "resolutionCode": "NON_PRODUCTIVE",
            }
        ],
    )
    alerts_api.create_perform_dispositions = alerts_call(
        "create_perform_dispositions",
        {"status": "performed"},
    )
    alerts_api.get_alert_disposition_request = alerts_call(
        "get_alert_disposition_request",
        {"requestType": "single-alert"},
    )
    alerts_api.create_for_alert_disposition_request = alerts_call(
        "create_for_alert_disposition_request",
        {"requestId": "request-1"},
    )

    mirror_detailed(alerts_api)
    assert client.admin.conditions.evaluate(body={"condition": "status == OPEN"}) == {
        "result": "ok"
    }
    assert client.admin.transaction_types.list()[0].id == "txn-1"
    transaction_type = client.admin.transaction_types.get(transaction_type_id="txn-1")
    assert transaction_type is not None
    assert transaction_type.id == "txn-1"
    transaction_type_by_name = client.admin.transaction_types.get_by_name(name="Wire")
    assert transaction_type_by_name is not None
    assert transaction_type_by_name.name == "Wire"
    reconstructed = client.admin.transaction_types.reconstruct(transaction_type_id="txn-1")
    assert reconstructed is not None
    assert reconstructed.name == "ACH"

    assert (
        client.admin.queues.list(
            user_id="analyst",
            start=0,
            limit=25,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "queue-1"
    )
    queue = client.admin.queues.get(queue_id="queue-1")
    assert queue is not None
    assert queue.id == "queue-1"
    created_queue = client.admin.queues.create(body={"name": "Fraud Ops"})
    assert created_queue is not None
    assert created_queue.id == "queue-2"
    updated_queue = client.admin.queues.update(queue_id="queue-1", body={"name": "Ops Updated"})
    assert updated_queue is not None
    assert updated_queue.queue_name == "Ops Updated"
    assert client.admin.queues.delete(queue_id="queue-1") is None

    assert (
        client.admin.domains.list(
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="enabled eq true",
            accept_item="application/json",
        )[0].id
        == "domain-1"
    )
    domain = client.admin.domains.get(domain_id="domain-1")
    assert domain is not None
    assert domain.id == "domain-1"
    created_domain = client.admin.domains.create(body={"name": "Risk"})
    assert created_domain is not None
    assert created_domain.id == "domain-2"
    updated_domain = client.admin.domains.update(
        domain_id="domain-1",
        body={"name": "Fraud Updated"},
    )
    assert updated_domain is not None
    assert updated_domain.domain_name == "Fraud Updated"
    assert client.admin.domains.delete(domain_id="domain-1") is None
    assert (
        client.admin.domains.queues(
            domain_id="domain-1",
            start=0,
            limit=5,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "queue-3"
    )
    assert (
        client.admin.domains.tags(
            domain_id="domain-1",
            start=0,
            limit=5,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "tag-1"
    )

    assert (
        client.admin.strategies.list(
            user_id="analyst",
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "strategy-1"
    )
    assert client.admin.strategies.list_all(user_id="analyst")[0].id == "strategy-1"
    created_strategy = client.admin.strategies.create(body={"name": "New Escalation"})
    assert created_strategy is not None
    assert created_strategy.id == "strategy-2"
    updated_strategy = client.admin.strategies.update(
        strategy_id="strategy-1",
        body={"name": "Escalation Updated"},
        if_match="etag-1",
        if_unmodified_since="yesterday",
    )
    assert updated_strategy is not None
    assert updated_strategy.strategy_name == "Escalation Updated"
    assert client.admin.strategies.delete(strategy_id="strategy-1") is None
    assert client.admin.strategies.alerts(
        strategy_id="strategy-1",
        user_id="analyst",
        start=0,
        limit=5,
        sort_by="score:descending",
        filter_="active eq true",
    ) == {"items": [{"id": "alert-1"}]}
    assert client.admin.strategies.extended_alerts(
        strategy_id="strategy-1",
        body={"include": "extended"},
    ) == {"items": [{"alertId": "alert-1"}]}
    assert client.admin.strategies.scenario_fired_events(
        strategy_id="strategy-1",
        start=0,
        limit=5,
        sort_by="score:descending",
        filter_="active eq true",
    ) == {"items": [{"scenarioFiredEventId": "sfe-1"}]}
    scenarios = client.admin.strategies.scenarios(strategy_id="strategy-1", start=0, limit=5)
    assert [scenario.scenario_id for scenario in scenarios.items] == ["scenario-1"]

    assert (
        client.admin.scenario_tags.list(
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "tag-2"
    )
    scenario_tag = client.admin.scenario_tags.get(scenario_tag_id="tag-2")
    assert scenario_tag is not None
    assert scenario_tag.id == "tag-2"
    created_tag = client.admin.scenario_tags.create(body={"name": "Cyber"})
    assert created_tag is not None
    assert created_tag.id == "tag-3"
    updated_tag = client.admin.scenario_tags.update(
        scenario_tag_id="tag-2",
        body={"name": "Payments Updated"},
    )
    assert updated_tag is not None
    assert updated_tag.name == "Payments Updated"
    assert client.admin.scenario_tags.delete(scenario_tag_id="tag-2") is None

    assert (
        client.admin.triage_definitions.list(
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "triage-1"
    )
    triage = client.admin.triage_definitions.get(triage_definition_id="triage-1")
    assert triage is not None
    assert triage.id == "triage-1"
    created_triage = client.admin.triage_definitions.create(body={"name": "Escalated"})
    assert created_triage is not None
    assert created_triage.id == "triage-2"
    updated_triage = client.admin.triage_definitions.update(
        triage_definition_id="triage-1",
        body={"name": "Default Updated"},
    )
    assert updated_triage is not None
    assert updated_triage.name == "Default Updated"

    assert (
        client.admin.routing_rules.list(
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "route-1"
    )
    routing_rule = client.admin.routing_rules.get(routing_rule_id="route-1")
    assert routing_rule is not None
    assert routing_rule.id == "route-1"
    created_routing_rule = client.admin.routing_rules.create(body={"name": "Risk Route"})
    assert created_routing_rule is not None
    assert created_routing_rule.id == "route-2"
    updated_routing_rule = client.admin.routing_rules.update(
        routing_rule_id="route-1",
        body={"name": "Fraud Route Updated"},
    )
    assert updated_routing_rule is not None
    assert updated_routing_rule.name == "Fraud Route Updated"

    # The package is its own type on the way out and ZIP bytes on the way in.
    assert client.admin.alerts_package.export_package().raw_bytes() == b"PK-package"
    assert client.admin.alerts_package.import_package(body=b"PK-sync") == {"status": "imported"}
    assert client.admin.alerts_package.import_package_job(
        body=b"PK-async",
        job_id="job-1",
        task_id="task-1",
    ) == {"jobId": "job-1", "taskId": "task-1"}
    assert client.admin.alert_metadata.fields() == {"items": [{"name": "score"}]}
    assert client.admin.alert_metadata.stored_object() == {"objectType": "Alert"}
    assert client.admin.alerting_event_metadata.fields() == {"items": [{"name": "eventType"}]}
    assert client.admin.scenarios.summaries(body={"scenarioIds": ["scenario-1"]}) == {
        "items": [{"scenarioId": "scenario-1", "count": 2}]
    }
    assert client.admin.scenarios.list_dispositions(
        start=0,
        limit=10,
        sort_by="name:ascending",
        filter_="active eq true",
        accept_item="application/json",
    ) == {"items": [{"scenarioId": "scenario-1", "dispositionId": "disp-1"}]}
    assert client.admin.scenarios.get_disposition(scenario_id="scenario-1") == {
        "scenarioId": "scenario-1",
        "dispositionId": "disp-1",
    }
    assert client.admin.alert_actions.perform(
        action_type="ASSIGNMENT", body={"items": [{"alertIds": ["a-1"]}]}
    ) == {"performed": 1}

    assert (
        client.admin.enrichment_fields.list(
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "enrich-1"
    )
    enrichment_field = client.admin.enrichment_fields.get(enrichment_field_id="enrich-1")
    assert enrichment_field is not None
    assert enrichment_field.id == "enrich-1"
    created_enrichment_field = client.admin.enrichment_fields.create(body={"name": "Severity"})
    assert created_enrichment_field is not None
    assert created_enrichment_field.id == "enrich-2"
    updated_enrichment_field = client.admin.enrichment_fields.update(
        enrichment_field_id="enrich-1",
        body={"name": "Country Updated"},
    )
    assert updated_enrichment_field is not None
    assert updated_enrichment_field.name == "Country Updated"

    assert (
        client.admin.alert_dispositions.list(
            start=0,
            limit=10,
            sort_by="name:ascending",
            filter_="active eq true",
            accept_item="application/json",
        )[0].id
        == "disp-1"
    )
    alert_disposition = client.admin.alert_dispositions.get(disposition_id="disp-1")
    assert alert_disposition is not None
    assert alert_disposition.id == "disp-1"
    created_disposition = client.admin.alert_dispositions.create(body={"name": "Close"})
    assert created_disposition is not None
    assert created_disposition.id == "disp-2"
    updated_disposition = client.admin.alert_dispositions.update(
        disposition_id="disp-1",
        body={"name": "Escalate Updated"},
    )
    assert updated_disposition is not None
    assert updated_disposition.name == "Escalate Updated"
    assert client.admin.alert_dispositions.delete(disposition_id="disp-1") is None
    assert (
        client.admin.alert_dispositions.for_alert(
            alert_id="alert-1",
            user_id="analyst",
            start=0,
            limit=5,
            sort_by="name:ascending",
            filter_="enabled eq true",
            accept_item="application/json",
        )[0].id
        == "disp-1"
    )
    assert (
        client.admin.alert_dispositions.for_strategy(
            strategy_id="strategy-1",
            user_id="analyst",
            start=0,
            limit=5,
            sort_by="name:ascending",
            filter_="enabled eq true",
            accept_item="application/json",
        )[0].id
        == "disp-2"
    )
    assert client.admin.alert_dispositions.perform(
        disposition_id="disp-1",
        body={"alertId": "alert-1"},
    ) == {"status": "performed"}
    assert client.admin.alert_dispositions.request(
        disposition_id="disp-1",
        alert_id="alert-1",
        domain_id="domain-1",
        alert_id_multiple="alert-1,alert-2",
    ) == {"requestType": "single-alert"}
    assert client.admin.alert_dispositions.create_request(
        disposition_id="disp-1",
        domain_id="domain-1",
        body={"fields": ["queueId"]},
    ) == {"requestId": "request-1"}

    assert len(calls) >= 63
    assert ("create_condition_evaluations", {"body": {"condition": "status == OPEN"}}) in calls
    assert ("get_all_transaction_types", {}) in calls
    assert ("get_queue", {"queue_id": "queue-1"}) in calls
    assert ("get_domain", {"domain_id": "domain-1"}) in calls
    assert ("create_strategy", {"body": {"name": "New Escalation"}}) in calls
    assert ("get_scenario_tag", {"scenario_tag_id": "tag-2"}) in calls
    assert ("get_routing_rule", {"routing_rule_id": "route-1"}) in calls
    assert ("create_summaries", {"body": {"scenarioIds": ["scenario-1"]}}) in calls
    assert ("get_enrichment_field", {"enrichment_field_id": "enrich-1"}) in calls
    assert ("create_disposition", {"body": {"name": "Close"}}) in calls
    assert (
        "get_alert_disposition_request",
        {
            "disposition_id": "disp-1",
            "alert_id": "alert-1",
            "domain_id": "domain-1",
            "alert_id_multiple": ["alert-1,alert-2"],
        },
    ) in calls


def test_client_repr_exposes_environment_and_ssl_settings() -> None:
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        verify_ssl=False,
        echo_connection=False,
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )

    rendered = repr(client)

    assert "https://viya.example.test" in rendered
    assert "verify_ssl=False" in rendered


def test_constructor_echo_connection_does_not_trigger_network_requests() -> None:
    requests: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.path)
        return httpx2.Response(200, json={"count": 0, "items": []})

    transport = httpx2.MockTransport(handler)

    SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        echo_connection=True,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    assert requests == []

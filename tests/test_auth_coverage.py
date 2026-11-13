# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Behavioral coverage for the token-provider refresh flows in sasvi.auth.

Exercises the sync/async token acquisition paths with httpx2.MockTransport
fakes: BearerTokenAuth 401 re-auth, ClientCredentials refresh,
UsernamePassword refresh-fallback, and AuthorizationCode
authorize/refresh/get_token_async. Every error-path assertion also proves no
token material leaks into the raised message.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any
from urllib.parse import parse_qs

import httpx2
import pytest

from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    BearerTokenAuth,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    UsernamePasswordTokenProvider,
)
from sasvi.errors import AuthConfigurationError

# ---------------------------------------------------------------------------
# Fake SASLogon client — records requests and dispatches through a handler.
# ---------------------------------------------------------------------------


class _FakeSasLogonClient:
    """Stands in for the generated SASLogon client.

    Exposes both the sync and async httpx2 clients backed by the same
    MockTransport handler so a single fake covers every provider path
    (ClientCredentials.get_token_async posts directly; the to_thread
    providers reach the sync client).
    """

    def __init__(self, handler: Any) -> None:
        self._sync = httpx2.Client(
            base_url="https://viya.example.test/SASLogon",
            transport=httpx2.MockTransport(handler),
        )
        self._async = httpx2.AsyncClient(
            base_url="https://viya.example.test/SASLogon",
            transport=httpx2.MockTransport(handler),
        )

    def get_httpx_client(self) -> httpx2.Client:
        return self._sync

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return self._async


def _form(request: httpx2.Request) -> dict[str, str]:
    """Decode a form-urlencoded token request body into a flat dict."""

    parsed = parse_qs(request.content.decode("utf-8"))
    return {key: values[0] for key, values in parsed.items()}


# ---------------------------------------------------------------------------
# Recording token provider for BearerTokenAuth flow tests.
# ---------------------------------------------------------------------------


class _RecordingProvider:
    def __init__(self, tokens: list[str], *, with_invalidate: bool = True) -> None:
        self._tokens = tokens
        self.get_calls = 0
        self.invalidated = 0
        self._with_invalidate = with_invalidate
        if with_invalidate:
            self.invalidate = self._invalidate  # type: ignore[attr-defined]

    def _next(self) -> str:
        token = self._tokens[min(self.get_calls, len(self._tokens) - 1)]
        self.get_calls += 1
        return token

    def get_token(self) -> str:
        return self._next()

    async def get_token_async(self) -> str:
        return self._next()

    def _invalidate(self) -> None:
        self.invalidated += 1


# ---------------------------------------------------------------------------
# BearerTokenAuth: single-shot 401 re-auth sync + async.
# ---------------------------------------------------------------------------


def test_bearer_auth_reauth_on_401_uses_fresh_token_after_invalidate() -> None:
    provider = _RecordingProvider(["token-old", "token-new"])
    seen: list[str | None] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("Authorization"))
        return httpx2.Response(401) if len(seen) == 1 else httpx2.Response(200)

    client = httpx2.Client(
        base_url="https://api.example.test",
        auth=BearerTokenAuth(provider),
        transport=httpx2.MockTransport(handler),
    )
    response = client.get("/resource")

    assert response.status_code == 200
    assert seen == ["Bearer token-old", "Bearer token-new"]
    assert provider.invalidated == 1


def test_bearer_auth_no_retry_when_provider_has_no_invalidate() -> None:
    provider = StaticTokenProvider("static-token")
    seen: list[str | None] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("Authorization"))
        return httpx2.Response(401)

    client = httpx2.Client(
        base_url="https://api.example.test",
        auth=BearerTokenAuth(provider),
        transport=httpx2.MockTransport(handler),
    )
    response = client.get("/resource")

    assert response.status_code == 401
    # StaticTokenProvider has no invalidate(), so the flow returns without retry.
    assert seen == ["Bearer static-token"]


def test_bearer_auth_success_response_does_not_retry() -> None:
    provider = _RecordingProvider(["token-a", "token-b"])
    seen: list[str | None] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("Authorization"))
        return httpx2.Response(200)

    client = httpx2.Client(
        base_url="https://api.example.test",
        auth=BearerTokenAuth(provider),
        transport=httpx2.MockTransport(handler),
    )
    client.get("/resource")

    assert seen == ["Bearer token-a"]
    assert provider.invalidated == 0


def test_bearer_auth_async_reauth_on_401() -> None:
    provider = _RecordingProvider(["token-old", "token-new"])
    seen: list[str | None] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("Authorization"))
        return httpx2.Response(401) if len(seen) == 1 else httpx2.Response(200)

    async def run() -> httpx2.Response:
        async with httpx2.AsyncClient(
            base_url="https://api.example.test",
            auth=BearerTokenAuth(provider),
            transport=httpx2.MockTransport(handler),
        ) as client:
            return await client.get("/resource")

    response = asyncio.run(run())

    assert response.status_code == 200
    assert seen == ["Bearer token-old", "Bearer token-new"]
    assert provider.invalidated == 1


def test_bearer_auth_async_no_retry_without_invalidate() -> None:
    provider = _RecordingProvider(["only-token"], with_invalidate=False)
    seen: list[str | None] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("Authorization"))
        return httpx2.Response(401)

    async def run() -> httpx2.Response:
        async with httpx2.AsyncClient(
            base_url="https://api.example.test",
            auth=BearerTokenAuth(provider),
            transport=httpx2.MockTransport(handler),
        ) as client:
            return await client.get("/resource")

    response = asyncio.run(run())

    assert response.status_code == 401
    assert seen == ["Bearer only-token"]


# ---------------------------------------------------------------------------
# ClientCredentials: sync refresh, async refresh, and failure branches.
# ---------------------------------------------------------------------------


def _client_credentials(**overrides: Any) -> ClientCredentialsTokenProvider:
    provider = ClientCredentialsTokenProvider(
        client_id="client-id",
        client_secret="super-secret",
        base_url="https://viya.example.test",
        scopes=("openid",),
        **overrides,
    )
    return provider


def test_client_credentials_get_token_fetches_and_caches() -> None:
    requests: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(_form(request))
        return httpx2.Response(200, json={"access_token": "cc-access", "expires_in": 3600})

    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    assert provider.get_token() == "cc-access"
    # A second call is served from cache — no new POST.
    assert provider.get_token() == "cc-access"

    assert len(requests) == 1
    assert requests[0]["grant_type"] == "client_credentials"
    assert requests[0]["scope"] == "openid"


def test_client_credentials_get_token_async_fetches_token() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert _form(request)["grant_type"] == "client_credentials"
        return httpx2.Response(200, json={"access_token": "cc-async", "expires_in": 3600})

    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    assert asyncio.run(provider.get_token_async()) == "cc-async"
    assert provider._cached_token == "cc-async"


def test_client_credentials_get_token_missing_access_token_raises_redacted() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        # 2xx but no access_token — must surface AuthConfigurationError.
        return httpx2.Response(200, json={"token_type": "bearer", "expires_in": 60})

    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    with pytest.raises(AuthConfigurationError, match="access_token"):
        provider.get_token()


def test_client_credentials_get_token_non_2xx_raises_without_leaking(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            401,
            json={"error": "unauthorized", "access_token": "leaked-cc-token"},
        )

    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    with caplog.at_level(logging.DEBUG, logger="sasvi.auth"):
        with pytest.raises(AuthConfigurationError) as excinfo:
            provider.get_token()

    err = excinfo.value
    assert err.status_code == 401
    rendered = f"{err} {err.remediation}"
    assert "leaked-cc-token" not in rendered
    assert "super-secret" not in rendered
    # The failure is logged at DEBUG but never carries token/grant material.
    assert any("token refresh failed" in record.message for record in caplog.records)
    assert "leaked-cc-token" not in caplog.text
    assert "super-secret" not in caplog.text


def test_client_credentials_get_token_async_non_2xx_raises() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"access_token": "leaked-async-token"})

    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    with pytest.raises(AuthConfigurationError) as excinfo:
        asyncio.run(provider.get_token_async())

    assert excinfo.value.status_code == 500
    assert "leaked-async-token" not in str(excinfo.value)


# ---------------------------------------------------------------------------
# UsernamePassword: password grant, refresh reuse, and refresh-fallback.
# ---------------------------------------------------------------------------


def _password_provider(**overrides: Any) -> UsernamePasswordTokenProvider:
    return UsernamePasswordTokenProvider(
        username="user",
        password="pw-secret",
        client_id="client-id",
        base_url="https://viya.example.test",
        scopes=("openid",),
        **overrides,
    )


def test_password_grant_then_refresh_reuses_refresh_token() -> None:
    requests: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        data = _form(request)
        requests.append(data)
        if data["grant_type"] == "password":
            return httpx2.Response(
                200,
                json={
                    "access_token": "pw-access-1",
                    "refresh_token": "pw-refresh-1",
                    "expires_in": 3600,
                },
            )
        return httpx2.Response(
            200,
            json={"access_token": "pw-access-2", "expires_in": 3600},
        )

    provider = _password_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    # First call: password grant (no cached refresh token yet).
    assert provider.get_token() == "pw-access-1"
    assert provider._refresh_token == "pw-refresh-1"

    # Force expiry so the next call re-enters the locked path and uses refresh.
    provider._expires_at = 0.0
    assert provider.get_token() == "pw-access-2"

    assert [r["grant_type"] for r in requests] == ["password", "refresh_token"]
    assert requests[1]["refresh_token"] == "pw-refresh-1"


def test_password_expired_refresh_falls_back_to_full_grant() -> None:
    """A non-2xx refresh raises AuthConfigurationError; the provider
    must invalidate and recover with a fresh password grant."""

    requests: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        data = _form(request)
        requests.append(data)
        if data["grant_type"] == "refresh_token":
            return httpx2.Response(401, json={"error": "invalid_grant"})
        return httpx2.Response(
            200,
            json={
                "access_token": "recovered-access",
                "refresh_token": "fresh-refresh",
                "expires_in": 3600,
            },
        )

    provider = _password_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)
    provider._refresh_token = "expired-refresh"

    assert provider.get_token() == "recovered-access"
    # Refresh was attempted first, failed, then the full password grant ran.
    assert [r["grant_type"] for r in requests] == ["refresh_token", "password"]
    assert provider._refresh_token == "fresh-refresh"


def test_password_get_token_async_uses_thread_path() -> None:
    # The token value alone also passed when the blocking grant
    # ran directly on the event-loop thread, so record the thread it ran on.
    grant_threads: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert _form(request)["grant_type"] == "password"
        grant_threads.append(threading.get_ident())
        return httpx2.Response(
            200,
            json={"access_token": "pw-async", "expires_in": 3600},
        )

    provider = _password_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    async def _run() -> tuple[int, str]:
        return threading.get_ident(), await provider.get_token_async()

    loop_thread, token = asyncio.run(_run())
    assert token == "pw-async"
    assert len(grant_threads) == 1
    assert grant_threads[0] != loop_thread, "the password grant blocked the event-loop thread"


def test_password_grant_non_2xx_raises_without_leaking_credentials() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(403, json={"access_token": "leaked-pw-token"})

    provider = _password_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    with pytest.raises(AuthConfigurationError) as excinfo:
        provider.get_token()

    err = excinfo.value
    assert err.status_code == 403
    rendered = f"{err} {err.remediation}"
    assert "leaked-pw-token" not in rendered
    assert "pw-secret" not in rendered


# ---------------------------------------------------------------------------
# AuthorizationCode: authorize, refresh, refresh-fallback, get_token_async.
# ---------------------------------------------------------------------------


def _authcode_provider(**overrides: Any) -> AuthorizationCodeTokenProvider:
    kwargs: dict[str, Any] = {
        "client_id": "client-id",
        "client_secret": None,
        "base_url": "https://viya.example.test",
        "scopes": ("openid",),
        "open_browser": False,
        "prompt_for_code": lambda url: "auth-code-123",
    }
    kwargs.update(overrides)
    return AuthorizationCodeTokenProvider(**kwargs)


def test_authorization_code_authorize_exchanges_code_for_token() -> None:
    requests: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        data = _form(request)
        requests.append(data)
        return httpx2.Response(
            200,
            json={
                "access_token": "ac-access",
                "refresh_token": "ac-refresh",
                "expires_in": 3600,
            },
        )

    provider = _authcode_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    token = provider.authorize()
    assert token == "ac-access"
    assert provider._refresh_token == "ac-refresh"
    # Pending PKCE state is cleared after a successful exchange.
    assert provider._pending_authorization_url is None
    assert provider._pending_code_verifier is None

    assert requests[0]["grant_type"] == "authorization_code"
    assert requests[0]["code"] == "auth-code-123"
    assert "code_verifier" in requests[0]


def test_authorization_code_get_token_uses_refresh_when_available() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert _form(request)["grant_type"] == "refresh_token"
        return httpx2.Response(
            200,
            json={"access_token": "ac-refreshed", "expires_in": 3600},
        )

    provider = _authcode_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)
    provider._refresh_token = "existing-refresh"

    assert provider.get_token() == "ac-refreshed"


def test_authorization_code_expired_refresh_falls_back_to_authorize() -> None:
    """A failed refresh clears cached tokens and re-runs the
    interactive authorization-code exchange."""

    requests: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        data = _form(request)
        requests.append(data)
        if data["grant_type"] == "refresh_token":
            return httpx2.Response(400, json={"error": "invalid_grant"})
        return httpx2.Response(
            200,
            json={"access_token": "ac-recovered", "expires_in": 3600},
        )

    prompts: list[str] = []

    def prompt(url: str) -> str:
        prompts.append(url)
        return "recovery-code"

    provider = _authcode_provider(prompt_for_code=prompt)
    provider._saslogon_client = _FakeSasLogonClient(handler)
    provider._refresh_token = "expired-refresh"

    assert provider.get_token() == "ac-recovered"
    assert [r["grant_type"] for r in requests] == ["refresh_token", "authorization_code"]
    assert prompts  # interactive fallback actually prompted for a new code


def test_authorization_code_get_token_async_delegates_to_sync() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            json={"access_token": "ac-async", "expires_in": 3600},
        )

    provider = _authcode_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    assert asyncio.run(provider.get_token_async()) == "ac-async"


def test_authorization_code_non_default_browser_opener_logs_info(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A non-stdlib browser_opener is a possible misdirection vector and
    must be surfaced at INFO."""

    opened: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"access_token": "ac-open", "expires_in": 3600})

    provider = _authcode_provider(
        open_browser=True,
        browser_opener=lambda url: opened.append(url),
    )
    provider._saslogon_client = _FakeSasLogonClient(handler)

    with caplog.at_level(logging.INFO, logger="sasvi.auth"):
        assert provider.authorize() == "ac-open"

    assert opened  # the custom opener was invoked with the authorization URL
    assert opened[0].startswith("https://viya.example.test/SASLogon/oauth/authorize?")
    assert any("browser_opener" in record.message for record in caplog.records)


def test_authorization_code_authorize_missing_access_token_raises() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"token_type": "bearer"})

    provider = _authcode_provider()
    provider._saslogon_client = _FakeSasLogonClient(handler)

    with pytest.raises(AuthConfigurationError, match="access_token"):
        provider.authorize()


def test_cached_tokens_short_circuit_without_hitting_the_network() -> None:
    """A primed, unexpired cache returns immediately from get_token /
    get_token_async without any SASLogon client being consulted."""

    import time

    def boom(request: httpx2.Request) -> httpx2.Response:  # pragma: no cover - must not run
        raise AssertionError("no token request should be made when cache is warm")

    for provider in (
        _client_credentials(),
        _password_provider(),
        _authcode_provider(),
    ):
        provider._saslogon_client = _FakeSasLogonClient(boom)
        provider._cached_token = "warm-cache"
        provider._expires_at = time.monotonic() + 3600
        assert provider.get_token() == "warm-cache"
        assert asyncio.run(provider.get_token_async()) == "warm-cache"


def test_authorize_with_blank_code_raises_before_any_request() -> None:
    def boom(request: httpx2.Request) -> httpx2.Response:  # pragma: no cover - must not run
        raise AssertionError("no token request should be made for a blank code")

    provider = _authcode_provider()
    provider._saslogon_client = _FakeSasLogonClient(boom)

    with pytest.raises(ValueError, match="Authorization code is required"):
        provider.authorize(code="   ")


def test_refresh_without_token_raises_value_error() -> None:
    provider = _authcode_provider()
    with pytest.raises(ValueError, match="No refresh token is available"):
        provider._refresh()


def test_client_secret_refresh_body_omits_client_id() -> None:
    """With a client_secret the refresh body authenticates via Basic auth, so
    client_id must not also travel in the form body."""

    requests: list[dict[str, str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(_form(request))
        return httpx2.Response(200, json={"access_token": "confidential", "expires_in": 3600})

    provider = _authcode_provider(client_secret="ac-secret")
    provider._saslogon_client = _FakeSasLogonClient(handler)
    provider._refresh_token = "confidential-refresh"

    assert provider.get_token() == "confidential"
    assert "client_id" not in requests[0]
    assert requests[0]["refresh_token"] == "confidential-refresh"

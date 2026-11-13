# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: a network blip must not discard a refresh token.

The refresh fallbacks caught ``httpx2.HTTPError`` alongside
``AuthConfigurationError``, so an unreachable SAS Logon host looked exactly like
a rejected refresh token: the password provider threw the token away and ran a
full grant, and the authorization-code provider sent the user back through an
interactive login. Only the server rejecting the refresh justifies that.
"""

from __future__ import annotations

import time
from typing import Any

import httpx2
import pytest

from sasvi import _runtime
from sasvi.auth import AuthorizationCodeTokenProvider, UsernamePasswordTokenProvider
from sasvi.errors import ServiceUnreachableError

BASE_URL = "https://viya.example.test"


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    # The token POST is retried now. Keep the retries, skip the sleeps.
    monkeypatch.setattr(_runtime, "_jittered", lambda _delay: 0.0)


def _grants(request: httpx2.Request) -> str:
    return httpx2.QueryParams(request.content.decode()).get("grant_type", "")


def _password_provider(handler: Any) -> UsernamePasswordTokenProvider:
    return UsernamePasswordTokenProvider(
        username="sas",
        password="fictional",
        base_url=BASE_URL,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


def test_password_refresh_keeps_the_token_when_sas_logon_is_unreachable() -> None:
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        grant = _grants(request)
        seen.append(grant)
        if grant == "refresh_token":
            raise httpx2.ConnectError("refused", request=request)
        return httpx2.Response(
            200,
            json={"access_token": "first", "refresh_token": "r1", "expires_in": 3600},
        )

    provider = _password_provider(handler)
    assert provider.get_token() == "first"
    provider._expires_at = time.monotonic() - 1  # force the refresh path

    with pytest.raises(ServiceUnreachableError):
        provider.get_token()

    # No full grant was attempted, and the refresh token survived the blip.
    # A refused connection never left the client, so the refresh is
    # resent up to twice. That is safe for a token that rotates on use.
    assert seen == ["password", "refresh_token", "refresh_token", "refresh_token"]
    assert provider._refresh_token == "r1"


def test_password_refresh_still_falls_back_when_the_server_rejects_it() -> None:
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        grant = _grants(request)
        seen.append(grant)
        if grant == "refresh_token":
            return httpx2.Response(401, json={"error": "invalid_grant"})
        return httpx2.Response(
            200,
            json={"access_token": f"token-{len(seen)}", "refresh_token": "r1", "expires_in": 3600},
        )

    provider = _password_provider(handler)
    assert provider.get_token() == "token-1"
    provider._expires_at = time.monotonic() - 1

    # Unchanged: an expired refresh token still recovers by grant.
    assert provider.get_token() == "token-3"
    assert seen == ["password", "refresh_token", "password"]


def test_authorization_code_refresh_does_not_force_an_interactive_login(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        grant = _grants(request)
        seen.append(grant)
        raise httpx2.ConnectError("refused", request=request)

    provider = AuthorizationCodeTokenProvider(
        base_url=BASE_URL,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    provider._refresh_token = "r1"
    provider._cached_token = "stale"
    provider._expires_at = time.monotonic() - 1

    def _fail_if_called(*_args: Any, **_kwargs: Any) -> str:
        raise AssertionError("authorize() must not run after a transport failure")

    monkeypatch.setattr(AuthorizationCodeTokenProvider, "authorize", _fail_if_called)

    with pytest.raises(ServiceUnreachableError):
        provider.get_token()

    # Resent up to twice, because a refused connection spent nothing.
    assert seen == ["refresh_token", "refresh_token", "refresh_token"]
    assert provider._refresh_token == "r1"

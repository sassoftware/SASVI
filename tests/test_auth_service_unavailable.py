# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A SAS Logon outage is a transient failure, and the grant is retried.

Every error status from the token endpoint, 408, 429, 502 and 503 included,
became ``AuthConfigurationError`` with advice to check the credentials, and the
token POST was never resent. During a Viya rolling restart every request that
needed a token failed for good, and caller logic keyed on ``TransientError``
never fired.
"""

from __future__ import annotations

import pickle
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi import _runtime
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    UsernamePasswordTokenProvider,
)
from sasvi.errors import (
    AuthConfigurationError,
    AuthServiceUnavailableError,
    NetworkError,
    TransientError,
)
from tests import shared_loop

BASE = "https://viya.example.test"
SECRET_BODY = "client_secret=hunter2 echoed by the server"


class _Logon:
    """A SAS Logon stand-in that answers the token endpoint from a script."""

    def __init__(self, *statuses: int, retry_after: str | None = "0") -> None:
        self.statuses = list(statuses)
        self.retry_after = retry_after
        self.token_calls = 0
        self.api_calls = 0
        self.grants: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if not request.url.path.endswith("/oauth/token"):
            self.api_calls += 1
            return httpx2.Response(200, json={})
        self.token_calls += 1
        form = dict(item.split("=", 1) for item in request.content.decode().split("&"))
        self.grants.append(form["grant_type"])
        status = self.statuses.pop(0) if self.statuses else 200
        if status == 200:
            return httpx2.Response(
                200,
                json={"access_token": "T1", "refresh_token": "R1", "expires_in": 3600},
            )
        headers = {"Retry-After": self.retry_after} if self.retry_after is not None else {}
        return httpx2.Response(status, headers=headers, text=SECRET_BODY)

    def args(self) -> dict[str, Any]:
        return {"transport": httpx2.MockTransport(self)}


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_runtime, "_jittered", lambda _delay: 0.0)


def _client(logon: _Logon, provider: Any) -> sasvi.SVIClient:
    return sasvi.SVIClient(
        base_url=BASE,
        auth=provider,
        sync_httpx_args=logon.args(),
        async_httpx_args=logon.args(),
        echo_connection=False,
    )


def _get(client: sasvi.SVIClient, mode: str) -> httpx2.Response:
    generated = client.api.datahub._client
    if mode == "sync":
        return generated.get_httpx_client().get("/x")

    async def run() -> httpx2.Response:
        return await generated.get_async_httpx_client().get("/x")

    # Several calls share one client, so they share one event loop.
    return shared_loop.run(run())


def _credentials(logon: _Logon) -> ClientCredentialsTokenProvider:
    return ClientCredentialsTokenProvider(
        client_id="a",
        client_secret="b",
        base_url=BASE,
        sync_httpx_args=logon.args(),
        async_httpx_args=logon.args(),
    )


def _password(logon: _Logon) -> UsernamePasswordTokenProvider:
    return UsernamePasswordTokenProvider(
        username="u",
        password="p",
        base_url=BASE,
        sync_httpx_args=logon.args(),
        async_httpx_args=logon.args(),
    )


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("factory", [_credentials, _password], ids=["credentials", "password"])
def test_a_logon_outage_during_a_get_is_transient_and_bounded(factory: Any, mode: str) -> None:
    logon = _Logon(503, 503, 503, 503, 503, 503, 503, 503)
    client = _client(logon, factory(logon))

    with pytest.raises(AuthServiceUnavailableError) as caught:
        _get(client, mode)

    error = caught.value
    assert isinstance(error, TransientError)
    assert isinstance(error, AuthConfigurationError)
    # A NetworkError would be retried again by the request loop around it.
    assert not isinstance(error, NetworkError)
    assert error.status_code == 503
    assert error.retry_after == 0.0
    assert logon.token_calls == 3
    assert logon.api_calls == 0
    assert "hunter2" not in str(error)
    assert "hunter2" not in repr(error)
    assert "hunter2" not in (error.remediation or "")
    assert error.raw is None
    assert "credentials were not rejected" in (error.remediation or "")
    client.close()


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("status", [408, 429, 500, 502, 504])
def test_every_transient_status_maps_to_the_new_error(status: int, mode: str) -> None:
    logon = _Logon(*([status] * 6), retry_after=None)
    client = _client(logon, _credentials(logon))

    with pytest.raises(AuthServiceUnavailableError) as caught:
        _get(client, mode)

    assert caught.value.status_code == status
    assert caught.value.retry_after is None
    assert logon.token_calls == 3
    client.close()


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_grant_recovers_when_logon_comes_back(mode: str) -> None:
    logon = _Logon(503, 502)
    client = _client(logon, _credentials(logon))

    response = _get(client, mode)

    assert response.status_code == 200
    assert logon.token_calls == 3
    assert logon.api_calls == 1
    client.close()


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("status", [400, 401, 403])
def test_rejected_credentials_stay_a_configuration_error_sent_once(status: int, mode: str) -> None:
    logon = _Logon(status, status, status)
    client = _client(logon, _credentials(logon))

    with pytest.raises(AuthConfigurationError) as caught:
        _get(client, mode)

    assert not isinstance(caught.value, TransientError)
    assert caught.value.status_code == status
    assert logon.token_calls == 1
    assert "hunter2" not in str(caught.value)
    client.close()


def _auth_code(logon: _Logon) -> AuthorizationCodeTokenProvider:
    return AuthorizationCodeTokenProvider(
        base_url=BASE,
        prompt_for_code=lambda _url: "the-code",
        sync_httpx_args=logon.args(),
        async_httpx_args=logon.args(),
    )


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_an_authorization_code_exchange_answering_503_is_sent_once(mode: str) -> None:
    logon = _Logon(503, 503, 503)
    client = _client(logon, _auth_code(logon))

    with pytest.raises(AuthServiceUnavailableError):
        _get(client, mode)

    assert logon.token_calls == 1
    assert logon.grants == ["authorization_code"]
    client.close()


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("factory", [_password, _auth_code], ids=["password", "auth-code"])
def test_a_refresh_answering_503_is_sent_once_and_keeps_the_refresh_token(
    factory: Any, mode: str
) -> None:
    logon = _Logon(200, 503, 503, 503)
    provider = factory(logon)
    client = _client(logon, provider)
    assert _get(client, mode).status_code == 200
    bound = client.auth
    bound._expires_at = 0.0  # type: ignore[union-attr]

    with pytest.raises(AuthServiceUnavailableError):
        _get(client, mode)

    # One refresh attempt, and no fall back to a full grant or a new login.
    assert logon.grants[1:] == ["refresh_token"]
    assert bound._refresh_token == "R1"  # type: ignore[union-attr]
    client.close()


def test_a_refresh_whose_response_was_lost_is_not_resent() -> None:
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.content.decode().split("grant_type=")[1].split("&")[0])
        if len(seen) == 1:
            return httpx2.Response(
                200, json={"access_token": "T1", "refresh_token": "R1", "expires_in": 3600}
            )
        raise httpx2.ReadTimeout("response lost", request=request)

    provider = UsernamePasswordTokenProvider(
        username="u",
        password="p",
        base_url=BASE,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    assert provider.get_token() == "T1"
    provider._expires_at = 0.0

    with pytest.raises(NetworkError):
        provider.get_token()

    assert seen == ["password", "refresh_token"]
    provider.close()


def test_the_error_survives_pickling() -> None:
    error = AuthServiceUnavailableError("down", status_code=503, retry_after=2.0)

    restored = pickle.loads(pickle.dumps(error))

    assert isinstance(restored, AuthServiceUnavailableError)
    assert restored.status_code == 503
    assert restored.retry_after == 2.0

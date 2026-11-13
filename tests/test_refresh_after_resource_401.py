# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A resource 401 keeps the refresh token.

``invalidate_rejected`` called ``invalidate()``, which also dropped the refresh
token. A 401 for an unexpired access token then made the password provider send
the password grant again, and the authorization-code provider prompt for a new
code, although a refresh grant would have worked.
"""

from __future__ import annotations

import asyncio
from urllib.parse import parse_qs

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import AuthorizationCodeTokenProvider, UsernamePasswordTokenProvider


def _server(grants: list[str]) -> httpx2.MockTransport:
    issued = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/oauth/token"):
            grant = parse_qs(request.content.decode())["grant_type"][0]
            grants.append(grant)
            issued["count"] += 1
            return httpx2.Response(
                200,
                json={
                    "access_token": f"access-{issued['count']}",
                    "refresh_token": f"refresh-{issued['count']}",
                    "expires_in": 3600,
                },
            )
        # The resource rejects the first access token although it has not expired.
        if request.headers["Authorization"] == "Bearer access-1":
            return httpx2.Response(401, json={})
        return httpx2.Response(200, json={})

    return httpx2.MockTransport(handler)


def _password_provider(transport: httpx2.MockTransport) -> UsernamePasswordTokenProvider:
    return UsernamePasswordTokenProvider(
        base_url="https://viya.example",
        username="analyst",
        password="Fict1onal",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _code_provider(transport: httpx2.MockTransport) -> AuthorizationCodeTokenProvider:
    def no_prompt(url: str) -> str:
        raise AssertionError("prompted for a new authorization code")

    return AuthorizationCodeTokenProvider(
        base_url="https://viya.example",
        client_id="sasvi",
        prompt_for_code=no_prompt,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _client(provider: object, transport: httpx2.MockTransport) -> SVIClient:
    config = SVIConfig(
        base_url="https://viya.example",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=provider)  # type: ignore[arg-type]


@pytest.mark.parametrize("kind", ["password", "authorization_code"])
def test_a_resource_401_refreshes_instead_of_logging_in_again(kind: str) -> None:
    grants: list[str] = []
    transport = _server(grants)
    if kind == "password":
        provider: object = _password_provider(transport)
        first_grant = "password"
    else:
        provider = _code_provider(transport)
        provider.authorize(code="one-time-code")  # type: ignore[attr-defined]
        first_grant = "authorization_code"
    with _client(provider, transport) as client:
        response = client.custom.get("/x")
    assert response.status_code == 200
    assert grants == [first_grant, "refresh_token"]


def test_an_async_resource_401_refreshes_instead_of_logging_in_again() -> None:
    grants: list[str] = []
    transport = _server(grants)
    provider = _password_provider(transport)

    async def run() -> int:
        async with _client(provider, transport) as client:
            return (await client.custom.get_async("/x")).status_code

    assert asyncio.run(run()) == 200
    assert grants == ["password", "refresh_token"]

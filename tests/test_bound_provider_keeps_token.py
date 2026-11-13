# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A provider SVIClient copies while binding it keeps its token.

``_bind_auth_base_url`` builds the bound provider with ``dataclasses.replace``,
which reset every ``init=False`` field. A pre-authorized authorization-code
provider handed to a client with ``verify_ssl=False`` (the documented pattern
for a self-signed tenant) prompted for a second code; a client-credentials
provider spent one extra token POST.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from urllib.parse import parse_qs

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    TokenState,
)

BASE = "https://viya.example"


def _server(grants: list[str]) -> httpx2.MockTransport:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/oauth/token"):
            grants.append(parse_qs(request.content.decode())["grant_type"][0])
            return httpx2.Response(
                200, json={"access_token": "A", "refresh_token": "R", "expires_in": 3600}
            )
        return httpx2.Response(200, json={})

    return httpx2.MockTransport(handler)


def _same_state(left: TokenState, right: TokenState) -> bool:
    """Compare two states; ``expires_at`` is derived from the clock at each call."""
    assert left.expires_at is not None and right.expires_at is not None
    return (
        left.has_refresh_token == right.has_refresh_token
        and abs((left.expires_at - right.expires_at).total_seconds()) < 1.0
    )


def _config(transport: httpx2.MockTransport, **overrides: Any) -> SVIConfig:
    return SVIConfig(
        base_url=BASE,
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
        **overrides,
    )


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"verify_ssl": False}, id="verify_ssl"),
        pytest.param({"service_urls": {"saslogon": f"{BASE}/SASLogon"}}, id="saslogon"),
    ],
)
def test_a_pre_authorized_code_provider_is_not_prompted_again(
    overrides: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    grants: list[str] = []
    transport = _server(grants)
    prompted: list[str] = []
    provider = AuthorizationCodeTokenProvider(
        base_url=BASE,
        client_id="sasvi",
        prompt_for_code=lambda url: prompted.append(url) or "code-2",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    provider.authorize(code="code-1")
    before = provider.token_state()
    assert before.expires_at is not None

    with (
        caplog.at_level(logging.ERROR, logger="sasvi"),
        SVIClient(config=_config(transport, **overrides), auth=provider) as client,
    ):
        assert client.auth is not provider
        assert _same_state(client.auth.token_state(), before)  # type: ignore[union-attr]
        assert client.custom.get("/x").status_code == 200
    assert grants == ["authorization_code"]
    assert prompted == []
    # The caller's provider is still its own object, untouched.
    assert _same_state(provider.token_state(), before)


def test_a_client_credentials_token_survives_the_copy_sync_and_async() -> None:
    grants: list[str] = []
    transport = _server(grants)
    provider = ClientCredentialsTokenProvider(
        base_url=BASE,
        client_id="c",
        client_secret="Fict1onal",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    provider.get_token()

    async def run(client: SVIClient) -> int:
        return (await client.custom.get_async("/x")).status_code

    with SVIClient(config=_config(transport, verify_ssl=False), auth=provider) as client:
        assert client.auth is not provider
        assert client.custom.get("/x").status_code == 200
        assert asyncio.run(run(client)) == 200
    assert grants == ["client_credentials"]

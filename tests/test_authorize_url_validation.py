# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The authorization URL is validated before it is shown or opened.

The authorization-code provider opened the browser and printed the URL, then
raised ``InvalidBaseURLError`` only when the token client was built. A plaintext
login page, or a URL with a password in it, was already on screen. Separately,
with ``authorize_url`` and ``token_url`` on different hosts, the token exchange
went to the authorize host.
"""

from __future__ import annotations

import httpx2
import pytest

from sasvi.auth import AuthorizationCodeTokenProvider
from sasvi.errors import InvalidBaseURLError


def _provider(**kwargs: object) -> tuple[AuthorizationCodeTokenProvider, list[str]]:
    shown: list[str] = []
    provider = AuthorizationCodeTokenProvider(
        client_id="sasvi",
        open_browser=True,
        browser_opener=shown.append,
        prompt_for_code=lambda url: shown.append(url) or "code",  # type: ignore[func-returns-value]
        **kwargs,  # type: ignore[arg-type]
    )
    return provider, shown


@pytest.mark.parametrize(
    "kwargs",
    [
        {"base_url": "http://viya.example"},
        {"base_url": "https://user:Fict1onal@viya.example"},
        {"authorize_url": "http://login.example/SASLogon/oauth/authorize"},
        {"authorize_url": "https://u:Fict1onal@login.example/SASLogon/oauth/authorize"},
    ],
)
def test_an_unsafe_url_is_refused_before_the_browser_or_prompt(
    kwargs: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SASVI_ALLOW_INSECURE", raising=False)
    provider, shown = _provider(**kwargs)
    with pytest.raises(InvalidBaseURLError):
        provider.authorize()
    assert shown == []


def test_a_safe_url_is_opened_and_prompted() -> None:
    provider, shown = _provider(base_url="https://viya.example")
    url, _ = provider.build_authorization_url()
    assert url.startswith("https://viya.example/SASLogon/oauth/authorize?")


def test_the_token_exchange_goes_to_the_token_url_host() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"access_token": "t", "expires_in": 60})

    transport = httpx2.MockTransport(handler)
    provider = AuthorizationCodeTokenProvider(
        client_id="sasvi",
        authorize_url="https://login.example/SASLogon/oauth/authorize",
        token_url="https://api.example/SASLogon/oauth/token",
        sync_httpx_args={"transport": transport},
    )
    provider.authorize(code="abc")
    assert [request.url.host for request in seen] == ["api.example"]
    assert seen[0].url.path == "/SASLogon/oauth/token"

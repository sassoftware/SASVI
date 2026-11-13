# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Non-JSON 2xx token-response handling.

A successful (2xx) SAS Logon token response whose body is not valid JSON must
surface a typed ``AuthConfigurationError`` — never a bare
``json.JSONDecodeError`` — for both the sync and async acquisition paths, and
the raised error must not carry any token or secret material.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import httpx2
import pytest

from sasvi.auth import ClientCredentialsTokenProvider
from sasvi.errors import AuthConfigurationError


class _FakeSasLogonClient:
    """Stands in for the generated SASLogon client (sync + async httpx2)."""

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


def _client_credentials() -> ClientCredentialsTokenProvider:
    return ClientCredentialsTokenProvider(
        client_id="client-id",
        client_secret="super-secret",
        base_url="https://viya.example.test",
        scopes=("openid",),
    )


# A 2xx body that is NOT valid JSON — e.g. an HTML login page returned by a
# misconfigured endpoint or proxy. A naive `response.json()` would raise
# json.JSONDecodeError; the SDK must translate it.
_NON_JSON_BODY = (
    "<!doctype html><html><body>Sign in<!-- access_token=leaked-html-token --></body></html>"
)


def _non_json_handler(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(200, text=_NON_JSON_BODY, headers={"Content-Type": "text/html"})


def test_client_credentials_non_json_2xx_raises_auth_config_error_sync(
    caplog: pytest.LogCaptureFixture,
) -> None:
    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(_non_json_handler)

    with caplog.at_level(logging.DEBUG, logger="sasvi.auth"):
        with pytest.raises(AuthConfigurationError) as excinfo:
            provider.get_token()

    err = excinfo.value
    # Not the bare decode error the naive path would raise.
    assert not isinstance(err, json.JSONDecodeError)
    assert err.status_code == 200

    rendered = f"{err} {err.remediation}"
    # No token or secret material leaks via the message, remediation, or logs.
    assert "leaked-html-token" not in rendered
    assert "super-secret" not in rendered
    assert "leaked-html-token" not in caplog.text
    assert "super-secret" not in caplog.text
    # The full non-JSON body is never echoed.
    assert _NON_JSON_BODY not in rendered


def test_client_credentials_non_json_2xx_raises_auth_config_error_async() -> None:
    provider = _client_credentials()
    provider._saslogon_client = _FakeSasLogonClient(_non_json_handler)

    with pytest.raises(AuthConfigurationError) as excinfo:
        asyncio.run(provider.get_token_async())

    err = excinfo.value
    assert not isinstance(err, json.JSONDecodeError)
    assert err.status_code == 200
    rendered = f"{err} {err.remediation}"
    assert "leaked-html-token" not in rendered
    assert "super-secret" not in rendered
    assert _NON_JSON_BODY not in rendered

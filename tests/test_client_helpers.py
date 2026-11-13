# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any, cast

import pytest

from sasvi._client import (
    SVIClient,
    _bind_auth_base_url,
    _interactive_session,
    _parse_env_bool,
    _parse_env_float,
    _parse_env_scopes,
    _resolve_auth_for_env,
    _resolve_base_url,
)
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
)
from sasvi.config import SVIConfig
from sasvi.errors import AuthConfigurationError, SVIConfigurationError


def test_client_helper_parsers_cover_env_bool_float_scope_and_interactive_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FLAG", raising=False)
    assert _parse_env_bool("FLAG", True) is True

    monkeypatch.setenv("FLAG", "true")
    assert _parse_env_bool("FLAG", False) is True
    monkeypatch.setenv("FLAG", "false")
    assert _parse_env_bool("FLAG", True) is False
    monkeypatch.setenv("FLAG", "maybe")
    with pytest.raises(SVIConfigurationError, match="must be a boolean"):
        _parse_env_bool("FLAG", True)

    monkeypatch.delenv("FLOAT_VALUE", raising=False)
    assert _parse_env_float("FLOAT_VALUE", 2.5) == 2.5
    monkeypatch.setenv("FLOAT_VALUE", "3.75")
    assert _parse_env_float("FLOAT_VALUE", 2.5) == 3.75

    assert _parse_env_scopes(None) == ()
    assert _parse_env_scopes("scope-a,scope-b scope-c") == ("scope-a", "scope-b", "scope-c")

    monkeypatch.delenv("JPY_PARENT_PID", raising=False)
    monkeypatch.delattr("sys.ps1", raising=False)
    assert _interactive_session() is False
    monkeypatch.setenv("JPY_PARENT_PID", "1")
    assert _interactive_session() is True


def test_client_auth_binding_and_resolution_helpers_cover_configuration_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = SVIConfig(
        base_url="https://viya.example.test",
        service_urls={"saslogon": "https://viya.example.test/SASLogon"},
        verify_ssl="/tmp/ca.pem",
        sync_httpx_args={"transport": "sync"},
        async_httpx_args={"transport": "async"},
    )
    provider = ClientCredentialsTokenProvider(client_id="client", client_secret="secret")
    bound = _bind_auth_base_url(provider, config)
    # _bind_auth_base_url no longer mutates the caller's provider in
    # place. It returns a dataclasses.replace() copy with the bound config.
    assert bound is not provider
    assert isinstance(bound, ClientCredentialsTokenProvider)
    assert provider.token_url is None
    assert provider.verify_ssl is True
    assert bound.token_url == "https://viya.example.test/SASLogon/oauth/token"
    assert bound.verify_ssl == "/tmp/ca.pem"
    assert bound.sync_httpx_args == {"transport": "sync"}
    assert bound.async_httpx_args == {"transport": "async"}

    auth_code = AuthorizationCodeTokenProvider(client_id="client")
    bound_auth_code = _bind_auth_base_url(auth_code, config)
    assert isinstance(bound_auth_code, AuthorizationCodeTokenProvider)
    assert auth_code.authorize_url is None
    assert bound_auth_code.authorize_url == ("https://viya.example.test/SASLogon/oauth/authorize")
    assert bound_auth_code.token_url == "https://viya.example.test/SASLogon/oauth/token"

    static = StaticTokenProvider("token")
    assert _bind_auth_base_url(static, config) is static
    assert _bind_auth_base_url(None, config) is None
    direct_client = SVIClient(base_url="viya.example.test/root", auth=static)
    assert direct_client.runtime_config.base_url == "https://viya.example.test/root"

    with pytest.raises(AuthConfigurationError, match="SASVI_BASE_URL must be set"):
        _resolve_base_url({})
    assert _resolve_base_url({"base_url": "https://override.example.test"}) == (
        "https://override.example.test"
    )
    assert _resolve_base_url({"base_url": " override.example.test/root "}) == (
        "https://override.example.test/root"
    )

    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("SASVI_CLIENT_ID", raising=False)
    monkeypatch.delenv("SASVI_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("SASVI_USERNAME", raising=False)
    monkeypatch.delenv("SASVI_PASSWORD", raising=False)
    with pytest.raises(AuthConfigurationError, match="Set SASVI_ACCESS_TOKEN"):
        _resolve_auth_for_env(
            base_url="https://viya.example.test",
            explicit_auth=None,
            sync_httpx_args={},
            async_httpx_args={},
            verify_ssl=True,
        )


def test_client_object_helpers_cover_banner_verify_host_and_context_manager_paths(
    capsys: pytest.CaptureFixture[str],
) -> None:
    sync_calls: list[object] = []
    async_calls: list[object] = []

    def _list_entity_types(**kwargs: object) -> list[str]:
        sync_calls.append(kwargs)
        return ["ok"]

    async def _list_entity_types_async(**kwargs: object) -> list[str]:
        async_calls.append(kwargs)
        return ["ok"]

    client = object.__new__(SVIClient)
    client.runtime_config = SVIConfig(base_url="https://viya.example.test/root", verify_ssl=False)
    client._echo_connection = True
    client.admin = cast(
        Any,
        SimpleNamespace(
            entity_types=SimpleNamespace(
                list=_list_entity_types,
                list_async=_list_entity_types_async,
            ),
        ),
    )
    client._connection_verified = False

    client.verify_connection()
    assert client._connection_verified is True
    assert sync_calls == [{"exclude_unauthorized": False}]
    assert "SVIClient connected to https://viya.example.test/root" in capsys.readouterr().out

    client._connection_verified = False
    asyncio.run(client.verify_connection_async())
    assert client._connection_verified is True
    assert async_calls == [{"exclude_unauthorized": False}]
    assert "SVIClient connected to https://viya.example.test/root" in capsys.readouterr().out

    assert client.environment_host == "viya.example.test"
    client.runtime_config = SVIConfig(base_url=None, verify_ssl=False)
    assert client.environment_host is None

    client._echo_connection = False
    client._echo_connection_banner()
    assert capsys.readouterr().out == ""

    entered = object.__new__(SVIClient)
    entered.close = lambda: setattr(entered, "_closed", True)
    entered.close_async = lambda: asyncio.sleep(0, result=setattr(entered, "_aclosed", True))
    assert entered.__enter__() is entered
    entered.__exit__()
    assert entered._closed is True
    assert asyncio.run(entered.__aenter__()) is entered
    asyncio.run(entered.__aexit__())
    assert entered._aclosed is True

    closeable = object.__new__(SVIClient)
    sync_closed: list[object] = []
    async_closed: list[object] = []
    generated_client = object()
    closeable._generated_clients = {"alerts": generated_client}

    import sasvi._client as client_module

    original_close_generated_client = client_module.close_generated_client
    original_aclose_generated_client = client_module.aclose_generated_client
    client_module.close_generated_client = lambda generated_client: sync_closed.append(
        generated_client
    )
    client_module.aclose_generated_client = lambda generated_client: asyncio.sleep(
        0, result=async_closed.append(generated_client)
    )
    try:
        closeable.close()
        assert sync_closed == [generated_client]
        assert async_closed == []
        # A second close is a no-op. This used to assert
        # `[generated_client, generated_client]`, because close_async re-ran
        # the whole sync path, so a client used from both worlds closed every
        # transport twice and rested on HTTPX tolerating it.
        closeable.close()
        assert sync_closed == [generated_client]
        asyncio.run(closeable.close_async())
        assert sync_closed == [generated_client]
        assert async_closed == [generated_client]
        asyncio.run(closeable.close_async())
    finally:
        client_module.close_generated_client = original_close_generated_client
        client_module.aclose_generated_client = original_aclose_generated_client
    assert sync_closed == [generated_client]
    assert async_closed == [generated_client]
    assert closeable.is_closed is True

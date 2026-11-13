# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One TLS context per client, and OAuth providers can be closed.

One ``SVIClient`` builds 16 HTTPX clients. Each one used to build its own
``ssl.SSLContext``, which was 95% of construction time, and a CA bundle path
made HTTPX warn 16 times. The SASLogon client pair that an OAuth provider builds
lazily was never closed by anything.
"""

from __future__ import annotations

import asyncio
import gc
import ssl
import subprocess
import sys
import textwrap
import warnings
from typing import Any

import certifi
import httpcore2
import httpx2
import pytest

import sasvi
from sasvi._runtime import resolve_ssl_context
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    UsernamePasswordTokenProvider,
)

BASE = "https://viya.example.test"


def _handler(request: httpx2.Request) -> httpx2.Response:
    if request.url.path.endswith("/oauth/token"):
        return httpx2.Response(200, json={"access_token": "T1", "expires_in": 3600})
    return httpx2.Response(200, json={})


def _mock_args() -> dict[str, Any]:
    return {"transport": httpx2.MockTransport(_handler)}


def _httpx_clients(client: sasvi.SVIClient) -> list[httpx2.Client | httpx2.AsyncClient]:
    found: list[httpx2.Client | httpx2.AsyncClient] = []
    for generated in client._generated_clients.values():
        found.append(generated.get_httpx_client())
        found.append(generated.get_async_httpx_client())
    found.append(client.custom._client)
    found.append(client.custom._async_client)
    return found


def _context_of(client: httpx2.Client | httpx2.AsyncClient) -> ssl.SSLContext:
    pool = client._transport._pool  # type: ignore[union-attr]
    return pool._ssl_context  # type: ignore[no-any-return]


class _ContextCounter:
    """Count the calls that build a TLS context, in ``ssl`` and in ``httpx2``."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.default_context_calls = 0
        self.bare_context_calls = 0
        original_default = ssl.create_default_context
        original_init = ssl.SSLContext.__new__

        def counting_default(*args: Any, **kwargs: Any) -> ssl.SSLContext:
            self.default_context_calls += 1
            return original_default(*args, **kwargs)

        def counting_new(cls: type[ssl.SSLContext], *args: Any, **kwargs: Any) -> ssl.SSLContext:
            self.bare_context_calls += 1
            return original_init(cls, *args, **kwargs)

        monkeypatch.setattr(ssl, "create_default_context", counting_default)
        monkeypatch.setattr(ssl.SSLContext, "__new__", counting_new)

        # httpx2 builds its default context in httpcore2.default_ssl_context:
        # truststore on macOS and Windows, a plain context with OpenSSL's
        # system CA paths on Linux. One call there is one default context.
        original_httpcore_default = httpcore2.default_ssl_context

        def counting_httpcore_default(*args: Any, **kwargs: Any) -> ssl.SSLContext:
            self.default_context_calls += 1
            monkeypatch.setattr(ssl, "create_default_context", original_default)
            try:
                return original_httpcore_default(*args, **kwargs)
            finally:
                monkeypatch.setattr(ssl, "create_default_context", counting_default)

        monkeypatch.setattr(httpcore2, "default_ssl_context", counting_httpcore_default)


def test_resolve_ssl_context_keeps_the_verifying_default() -> None:
    context = resolve_ssl_context(True)

    assert context.verify_mode is ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_resolve_ssl_context_false_matches_httpx() -> None:
    context = resolve_ssl_context(False)

    assert context.verify_mode is ssl.CERT_NONE
    assert context.check_hostname is False


def test_resolve_ssl_context_passes_a_context_through() -> None:
    mine = ssl.create_default_context()

    assert resolve_ssl_context(mine) is mine


def test_resolve_ssl_context_loads_a_ca_path_without_the_httpx_deprecation() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        from_file = resolve_ssl_context(certifi.where())

    assert from_file.verify_mode is ssl.CERT_REQUIRED
    assert from_file.check_hostname is True
    assert from_file.cert_store_stats()["x509_ca"] > 0


def test_every_http_client_of_one_svi_client_shares_one_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    counter = _ContextCounter(monkeypatch)

    client = sasvi.SVIClient(base_url=BASE, auth=StaticTokenProvider("t"), echo_connection=False)
    try:
        clients = _httpx_clients(client)
        assert len(clients) == 16
        contexts = {id(_context_of(item)) for item in clients}
        assert len(contexts) == 1
        assert counter.default_context_calls == 1
        context = _context_of(clients[0])
        assert context.verify_mode is ssl.CERT_REQUIRED
        assert context.check_hostname is True
    finally:
        client.close()


def test_a_ca_bundle_path_warns_nobody_and_builds_one_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    counter = _ContextCounter(monkeypatch)

    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        client = sasvi.SVIClient(
            base_url=BASE,
            auth=StaticTokenProvider("t"),
            verify_ssl=certifi.where(),
            echo_connection=False,
        )
    try:
        assert counter.default_context_calls == 1
        # The setting the caller gave is what repr and to_dict keep reporting.
        assert client.runtime_config.verify_ssl == certifi.where()
    finally:
        client.close()


def test_verify_false_builds_one_unverified_context(monkeypatch: pytest.MonkeyPatch) -> None:
    counter = _ContextCounter(monkeypatch)

    client = sasvi.SVIClient(
        base_url=BASE, auth=StaticTokenProvider("t"), verify_ssl=False, echo_connection=False
    )
    try:
        assert counter.default_context_calls == 0
        assert counter.bare_context_calls == 1
        assert _context_of(client.custom._client).verify_mode is ssl.CERT_NONE
        assert client.runtime_config.verify_ssl is False
    finally:
        client.close()


def test_a_mock_transport_still_wins_and_no_context_is_built(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    counter = _ContextCounter(monkeypatch)

    client = sasvi.SVIClient(
        base_url=BASE,
        auth=StaticTokenProvider("t"),
        sync_httpx_args=_mock_args(),
        async_httpx_args=_mock_args(),
        echo_connection=False,
    )
    try:
        response = client.api.datahub._client.get_httpx_client().get("/x")
        assert response.status_code == 200
        assert counter.default_context_calls == 0
        assert counter.bare_context_calls == 0
    finally:
        client.close()


def test_a_verify_inside_the_httpx_args_is_respected() -> None:
    mine = ssl.create_default_context()

    client = sasvi.SVIClient(
        base_url=BASE,
        auth=StaticTokenProvider("t"),
        sync_httpx_args={"verify": mine},
        echo_connection=False,
    )
    try:
        assert _context_of(client.custom._client) is mine
        assert _context_of(client.custom._async_client) is not mine
    finally:
        client.close()


def test_a_provider_with_the_same_setting_reuses_the_client_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    counter = _ContextCounter(monkeypatch)
    provider = ClientCredentialsTokenProvider(client_id="a", client_secret="b")

    client = sasvi.SVIClient(base_url=BASE, auth=provider, echo_connection=False)
    try:
        saslogon = client.auth._client()  # type: ignore[union-attr]
        assert _context_of(saslogon.get_httpx_client()) is _context_of(client.custom._client)
        assert _context_of(saslogon.get_async_httpx_client()) is _context_of(client.custom._client)
        assert counter.default_context_calls == 1
    finally:
        client.close()


def test_a_provider_with_its_own_setting_builds_one_context_for_its_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = ClientCredentialsTokenProvider(
        client_id="a", client_secret="b", base_url=BASE, verify_ssl=certifi.where()
    )
    client = sasvi.SVIClient(base_url=BASE, auth=provider, echo_connection=False)
    counter = _ContextCounter(monkeypatch)
    try:
        saslogon = provider._client()
        sync_context = _context_of(saslogon.get_httpx_client())
        assert sync_context is _context_of(saslogon.get_async_httpx_client())
        assert sync_context is not _context_of(client.custom._client)
        assert counter.default_context_calls == 1
    finally:
        client.close()
        provider.close()


@pytest.mark.parametrize(
    "factory",
    [
        lambda: ClientCredentialsTokenProvider(client_id="a", client_secret="b", base_url=BASE),
        lambda: UsernamePasswordTokenProvider(username="u", password="p", base_url=BASE),
        lambda: AuthorizationCodeTokenProvider(base_url=BASE),
    ],
    ids=["client-credentials", "password", "authorization-code"],
)
@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_provider_closes_its_saslogon_clients_and_closing_twice_is_safe(
    factory: Any, mode: str
) -> None:
    provider = factory()
    # Closing a provider that never built a client does nothing.
    provider.close()
    saslogon = provider._client()
    sync_client = saslogon.get_httpx_client()
    async_client = saslogon.get_async_httpx_client()

    if mode == "sync":
        provider.close()
        provider.close()
        assert sync_client.is_closed
    else:

        async def run() -> None:
            await provider.close_async()
            await provider.close_async()

        asyncio.run(run())
        assert sync_client.is_closed
        assert async_client.is_closed


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_client_closes_a_provider_it_copied(mode: str) -> None:
    # No base_url on the provider, so SVIClient binds one on a copy that the
    # caller has no handle to.
    provider = ClientCredentialsTokenProvider(
        client_id="a", client_secret="b", sync_httpx_args=_mock_args()
    )
    client = sasvi.SVIClient(
        base_url=BASE, auth=provider, sync_httpx_args=_mock_args(), echo_connection=False
    )
    assert client.auth is not provider
    saslogon = client.auth._client()  # type: ignore[union-attr]

    if mode == "sync":
        client.close()
        assert saslogon.get_httpx_client().is_closed
    else:
        asyncio.run(client.close_async())
        assert saslogon.get_httpx_client().is_closed
        assert saslogon.get_async_httpx_client().is_closed


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_client_closes_a_provider_it_built_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("SASVI_CLIENT_ID", "a")
    monkeypatch.setenv("SASVI_CLIENT_SECRET", "b")
    client = sasvi.SVIClient.from_env(
        base_url=BASE,
        sync_httpx_args=_mock_args(),
        async_httpx_args=_mock_args(),
        echo_connection=False,
    )
    saslogon = client.auth._client()  # type: ignore[union-attr]

    if mode == "sync":
        client.close()
    else:
        asyncio.run(client.close_async())
        assert saslogon.get_async_httpx_client().is_closed
    assert saslogon.get_httpx_client().is_closed


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_provider_the_caller_supplied_stays_open(mode: str) -> None:
    provider = ClientCredentialsTokenProvider(
        client_id="a",
        client_secret="b",
        base_url=BASE,
        sync_httpx_args=_mock_args(),
        async_httpx_args=_mock_args(),
    )
    client = sasvi.SVIClient(
        base_url=BASE,
        auth=provider,
        sync_httpx_args=_mock_args(),
        async_httpx_args=_mock_args(),
        echo_connection=False,
    )
    assert client.auth is provider
    assert provider.get_token() == "T1"

    if mode == "sync":
        client.close()
    else:
        asyncio.run(client.close_async())

    saslogon = provider._client()
    assert not saslogon.get_httpx_client().is_closed
    assert not saslogon.get_async_httpx_client().is_closed
    provider.close()


def test_from_env_leaves_an_explicit_provider_to_the_caller() -> None:
    provider = ClientCredentialsTokenProvider(
        client_id="a",
        client_secret="b",
        base_url=BASE,
        sync_httpx_args=_mock_args(),
        async_httpx_args=_mock_args(),
    )
    client = sasvi.SVIClient.from_env(
        base_url=BASE,
        auth=provider,
        sync_httpx_args=_mock_args(),
        async_httpx_args=_mock_args(),
        echo_connection=False,
    )
    saslogon = provider._client()

    client.close()

    assert not saslogon.get_httpx_client().is_closed
    provider.close()


def test_the_provider_closes_after_the_service_and_custom_clients(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = ClientCredentialsTokenProvider(
        client_id="a", client_secret="b", sync_httpx_args=_mock_args()
    )
    client = sasvi.SVIClient(
        base_url=BASE, auth=provider, sync_httpx_args=_mock_args(), echo_connection=False
    )
    order: list[str] = []
    owned = client.auth
    original_provider_close = type(owned).close
    original_custom_close = type(client.custom).close

    def provider_close(self: Any) -> None:
        order.append("provider")
        original_provider_close(self)

    def custom_close(self: Any) -> None:
        order.append("custom")
        original_custom_close(self)

    monkeypatch.setattr(type(owned), "close", provider_close)
    monkeypatch.setattr(type(client.custom), "close", custom_close)

    client.close()

    assert order == ["custom", "provider"]
    assert all(
        generated.get_httpx_client().is_closed for generated in client._generated_clients.values()
    )


def test_a_full_lifecycle_leaves_no_resource_warning() -> None:
    script = textwrap.dedent(
        """
        import asyncio, gc, httpx2, sasvi
        from sasvi.auth import ClientCredentialsTokenProvider

        def handler(request):
            if request.url.path.endswith("/oauth/token"):
                return httpx2.Response(200, json={"access_token": "T", "expires_in": 3600})
            return httpx2.Response(200, json={})

        async def main():
            args = {"transport": httpx2.MockTransport(handler)}
            provider = ClientCredentialsTokenProvider(
                client_id="a", client_secret="b",
                sync_httpx_args=args, async_httpx_args=args,
            )
            client = sasvi.SVIClient(
                base_url="https://viya.example.test", auth=provider,
                sync_httpx_args=args, async_httpx_args=args, echo_connection=False,
            )
            await client.api.datahub._client.get_async_httpx_client().get("/x")
            client.api.datahub._client.get_httpx_client().get("/x")
            await client.close_async()

        asyncio.run(main())
        real = sasvi.SVIClient(
            base_url="https://viya.example.test",
            auth=ClientCredentialsTokenProvider(client_id="a", client_secret="b"),
            echo_connection=False,
        )
        real.auth._client()
        real.close()
        del real
        gc.collect()
        print("ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-W", "error::ResourceWarning", "-c", script],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"
    assert "ResourceWarning" not in result.stderr


def test_gc_finds_one_context_per_client() -> None:
    gc.collect()
    before = {id(item) for item in gc.get_objects() if isinstance(item, ssl.SSLContext)}

    client = sasvi.SVIClient(base_url=BASE, auth=StaticTokenProvider("t"), echo_connection=False)
    try:
        created = [
            item
            for item in gc.get_objects()
            if isinstance(item, ssl.SSLContext) and id(item) not in before
        ]
        # A truststore context wraps a plain ssl.SSLContext as _ctx; the pair
        # is one TLS context.
        wrapped = {id(getattr(item, "_ctx", None)) for item in created}
        assert len([item for item in created if id(item) not in wrapped]) == 1
    finally:
        client.close()

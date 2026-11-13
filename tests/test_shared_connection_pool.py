# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The HTTPX clients of one SVIClient share one connection pool per side.

Each of the 16 HTTPX clients (seven services and ``custom``, sync and async)
kept its own pool. One operation touching four services paid four TLS
handshakes, and a caller's ``limits=`` capped each pool, so the client as a
whole could open eight times the connections asked for.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import threading
import urllib.request
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._runtime import SharedConnectionPool, _HopCap, _SharedAsyncTransport, _SharedTransport
from sasvi.auth import StaticTokenProvider
from sasvi.errors import EventLoopChangedError, NetworkError, SVIConfigurationError

BASE = "https://viya.example.test"
_PROXY_VARS = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")


@pytest.fixture(autouse=True)
def _no_proxies(monkeypatch: pytest.MonkeyPatch) -> None:
    # The host's own proxy settings (environment, or macOS system settings)
    # would make every client here fall back to its own pool.
    for name in _PROXY_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(urllib.request, "getproxies", urllib.request.getproxies_environment)


def _client(**kwargs: Any) -> SVIClient:
    return SVIClient(
        config=SVIConfig(base_url=kwargs.pop("base_url", BASE), **kwargs),
        auth=StaticTokenProvider("fictional-token"),
        echo_connection=False,
    )


def _sync_clients(client: SVIClient) -> list[httpx2.Client]:
    found = [generated.get_httpx_client() for generated in client._generated_clients.values()]
    return [*found, client.custom._client]


def _async_clients(client: SVIClient) -> list[httpx2.AsyncClient]:
    found = [generated.get_async_httpx_client() for generated in client._generated_clients.values()]
    return [*found, client.custom._async_client]


def _innermost(transport: Any) -> Any:
    """Unwrap the hop cap and the shared handle down to the HTTPX transport."""
    while isinstance(transport, _HopCap | _SharedTransport | _SharedAsyncTransport) or (
        type(transport).__name__ == "_AsyncHopCap"
    ):
        transport = transport._inner
    return transport


def _max_connections(transport: httpx2.HTTPTransport | httpx2.AsyncHTTPTransport) -> int:
    return transport._pool._max_connections  # type: ignore[no-any-return]


# -- one pool ----------------------------------------------------------------


def test_every_sync_and_async_client_sends_through_one_pool() -> None:
    client = _client()
    pool = client._connection_pool
    assert isinstance(pool, SharedConnectionPool)
    sync_pools = {id(_innermost(http._transport)) for http in _sync_clients(client)}
    async_pools = {id(_innermost(http._transport)) for http in _async_clients(client)}
    assert len(_sync_clients(client)) == 8
    assert sync_pools == {id(pool._sync)}
    assert async_pools == {id(pool._async)}
    assert isinstance(pool._sync, httpx2.HTTPTransport)
    assert isinstance(pool._async, httpx2.AsyncHTTPTransport)
    client.close()


def test_one_client_builds_one_transport_per_side(monkeypatch: pytest.MonkeyPatch) -> None:
    built: list[str] = []
    sync_init = httpx2.HTTPTransport.__init__
    async_init = httpx2.AsyncHTTPTransport.__init__

    def counting_sync(self: Any, *args: Any, **kwargs: Any) -> None:
        built.append("sync")
        sync_init(self, *args, **kwargs)

    def counting_async(self: Any, *args: Any, **kwargs: Any) -> None:
        built.append("async")
        async_init(self, *args, **kwargs)

    monkeypatch.setattr(httpx2.HTTPTransport, "__init__", counting_sync)
    monkeypatch.setattr(httpx2.AsyncHTTPTransport, "__init__", counting_async)
    client = _client()
    # 16 before, one per HTTPX client.
    assert sorted(built) == ["async", "sync"]
    client.close()


def test_hop_cap_still_wraps_the_shared_pool() -> None:
    client = _client()
    for http in _sync_clients(client):
        assert isinstance(http._transport, _HopCap)
        assert isinstance(http._transport._inner, _SharedTransport)
    for http in _async_clients(client):
        assert type(http._transport).__name__ == "_AsyncHopCap"
        assert isinstance(http._transport._inner, _SharedAsyncTransport)
    client.close()


# -- over a real socket -----------------------------------------------------


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    peers: list[tuple[str, int]]
    hold: threading.Event

    def do_GET(self) -> None:  # noqa: N802 - the http.server hook name
        type(self).peers.append(self.client_address)
        if self.path.startswith("/hold"):
            type(self).hold.wait(5)
        body = b"{}"
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - base signature
        return None


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[_Handler]]:
    monkeypatch.setenv("SASVI_ALLOW_INSECURE", "1")
    handler = type("Handler", (_Handler,), {"peers": [], "hold": threading.Event()})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    handler.base = f"http://127.0.0.1:{httpd.server_address[1]}"  # type: ignore[attr-defined]
    try:
        yield handler
    finally:
        handler.hold.set()
        httpd.shutdown()
        httpd.server_close()


def test_two_services_reuse_one_connection(server: type[_Handler]) -> None:
    client = _client(base_url=server.base)  # type: ignore[attr-defined]
    with client:
        client.api.datahub._client.get_httpx_client().get("/a")
        client.api.sand._client.get_httpx_client().get("/b")
        client.custom.request("GET", "/c")
    # Three HTTPX clients, one TCP connection.
    assert len(server.peers) == 3
    assert len(set(server.peers)) == 1


def test_two_services_reuse_one_connection_async(server: type[_Handler]) -> None:
    client = _client(base_url=server.base)  # type: ignore[attr-defined]

    async def scenario() -> None:
        await client.api.datahub._client.get_async_httpx_client().get("/a")
        await client.api.alerts._client.get_async_httpx_client().get("/b")
        await client.close_async()

    asyncio.run(scenario())
    assert len(set(server.peers)) == 1


def test_limits_is_a_cap_across_services(server: type[_Handler]) -> None:
    client = _client(
        base_url=server.base,  # type: ignore[attr-defined]
        limits=httpx2.Limits(max_connections=1),
        timeout=httpx2.Timeout(5.0, pool=0.3),
        max_retries=0,
    )
    with client:
        datahub = client.api.datahub._client.get_httpx_client()
        sand = client.api.sand._client.get_httpx_client()
        with datahub.stream("GET", "/held"):
            # The one connection is checked out by datahub, so sand has to wait.
            with pytest.raises(NetworkError, match="No connection was free"):
                sand.get("/b")
        assert sand.get("/b").status_code == 200


def test_limits_is_a_cap_across_services_async(server: type[_Handler]) -> None:
    client = _client(
        base_url=server.base,  # type: ignore[attr-defined]
        limits=httpx2.Limits(max_connections=1),
        timeout=httpx2.Timeout(5.0, pool=0.3),
        max_retries=0,
    )

    async def scenario() -> None:
        datahub = client.api.datahub._client.get_async_httpx_client()
        workflows = client.api.workflows._client.get_async_httpx_client()
        async with datahub.stream("GET", "/held"):
            with pytest.raises(NetworkError, match="No connection was free"):
                await workflows.get("/b")
        await client.close_async()

    asyncio.run(scenario())


# -- limits precedence ------------------------------------------------------


def test_limits_option_sizes_both_pools() -> None:
    client = _client(limits=httpx2.Limits(max_connections=7))
    assert _max_connections(client._connection_pool._sync) == 7
    assert _max_connections(client._connection_pool._async) == 7
    client.close()


def test_httpx_args_limits_size_their_own_side() -> None:
    client = _client(
        sync_httpx_args={"limits": httpx2.Limits(max_connections=3)},
        async_httpx_args={"limits": httpx2.Limits(max_connections=4)},
    )
    assert _max_connections(client._connection_pool._sync) == 3
    assert _max_connections(client._connection_pool._async) == 4
    client.close()


def test_default_limits_are_httpx_defaults() -> None:
    client = _client()
    assert _max_connections(client._connection_pool._sync) == 100
    client.close()


def test_limits_on_svi_client_reaches_the_config() -> None:
    limits = httpx2.Limits(max_connections=9)
    client = SVIClient(base_url=BASE, auth=StaticTokenProvider("fictional-token"), limits=limits)
    assert client.runtime_config.limits is limits
    assert _max_connections(client._connection_pool._sync) == 9
    assert client.runtime_config.to_dict()["limits"] == repr(limits)
    client.close()


def test_limits_twice_is_refused() -> None:
    with pytest.raises(SVIConfigurationError, match="limits is set together"):
        SVIConfig(
            base_url=BASE,
            limits=httpx2.Limits(max_connections=2),
            async_httpx_args={"limits": httpx2.Limits(max_connections=3)},
        )


def test_limits_must_be_httpx_limits() -> None:
    with pytest.raises(SVIConfigurationError, match="httpx2.Limits"):
        SVIConfig(base_url=BASE, limits=10)  # type: ignore[arg-type]


def test_limits_stays_last_for_positional_callers() -> None:
    # A new field in the middle would shift every positional argument after it.
    assert dataclasses.fields(SVIConfig)[-1].name == "limits"


# -- close order ------------------------------------------------------------


def test_closing_one_service_client_leaves_the_others_working(server: type[_Handler]) -> None:
    client = _client(base_url=server.base)  # type: ignore[attr-defined]
    client.api.datahub._client.get_httpx_client().close()
    client.custom.close()
    assert client.api.sand._client.get_httpx_client().get("/b").status_code == 200
    client.close()


def test_svi_client_close_closes_the_pool_once(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()
    pool = client._connection_pool
    calls: list[str] = []
    monkeypatch.setattr(pool._sync, "close", lambda: calls.append("sync"))

    async def aclose() -> None:
        calls.append("async")

    monkeypatch.setattr(pool._async, "aclose", aclose)
    client.close()
    client.close()
    assert calls == ["sync"]
    asyncio.run(client.close_async())
    asyncio.run(client.close_async())
    assert calls == ["sync", "async"]


def test_close_closes_the_pool_after_every_client(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()
    order: list[str] = []
    for http in _sync_clients(client):
        original = http.close
        monkeypatch.setattr(http, "close", lambda o=original: (order.append("client"), o())[1])
    monkeypatch.setattr(client._connection_pool._sync, "close", lambda: order.append("pool"))
    client.close()
    assert order == ["client"] * 8 + ["pool"]


def test_pool_closes_are_idempotent() -> None:
    pool = SharedConnectionPool(
        sync_transport=httpx2.HTTPTransport(), async_transport=httpx2.AsyncHTTPTransport()
    )
    pool.close()
    pool.close()

    async def twice() -> None:
        await pool.aclose()
        await pool.aclose()

    asyncio.run(twice())
    SharedConnectionPool(sync_transport=None, async_transport=None).close()


# -- wrong loop -------------------------------------------------------------


def test_second_loop_on_another_service_is_still_refused() -> None:
    sent: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.url.path)
        return httpx2.Response(200, json={})

    client = _client()
    # Swap the real pool for a mock so nothing leaves the process; the clients
    # still go through the shared async handle and its loop binding.
    client._connection_pool._async = httpx2.MockTransport(handler)  # type: ignore[assignment]
    client._connection_pool._async_handle._inner = client._connection_pool._async  # type: ignore[union-attr]

    async def via(service: str) -> int:
        http = getattr(client.api, service)._client.get_async_httpx_client()
        return (await http.get("/x")).status_code

    assert asyncio.run(via("datahub")) == 200
    # The connections in the shared pool belong to the first loop, so a
    # second service on another loop is refused too, not only the first one.
    with pytest.raises(EventLoopChangedError, match="one SVIClient per event loop"):
        asyncio.run(via("sand"))
    assert len(sent) == 1
    client.close()


# -- fallbacks --------------------------------------------------------------


@pytest.mark.parametrize(
    ("side", "args"),
    [
        ("sync", {"transport": httpx2.MockTransport(lambda r: httpx2.Response(200))}),
        ("sync", {"mounts": {"all://": httpx2.HTTPTransport()}}),
        ("sync", {"proxy": "http://proxy.example:3128"}),
        ("async", {"transport": httpx2.MockTransport(lambda r: httpx2.Response(200))}),
        ("async", {"mounts": {"all://": httpx2.AsyncHTTPTransport()}}),
        ("async", {"proxy": "http://proxy.example:3128"}),
    ],
)
def test_caller_transport_mounts_or_proxy_keep_per_client_pools(
    side: str, args: dict[str, Any]
) -> None:
    client = _client(**{f"{side}_httpx_args": args})
    pool = client._connection_pool
    unshared = pool.sync_transport if side == "sync" else pool.async_transport
    shared = pool.async_transport if side == "sync" else pool.sync_transport
    assert unshared is None
    assert shared is not None
    clients = _sync_clients(client) if side == "sync" else _async_clients(client)
    inner = [_innermost(http._transport) for http in clients]
    if "transport" in args:
        assert all(transport is args["transport"] for transport in inner)
    else:
        # Exactly what HTTPX builds for itself: a transport of its own per client.
        assert len({id(transport) for transport in inner}) == len(clients)
        assert not any(isinstance(t, _SharedTransport | _SharedAsyncTransport) for t in inner)
    client.close()


def test_environment_proxy_keeps_per_client_pools(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:3128")
    client = _client()
    assert client._connection_pool.sync_transport is None
    assert client._connection_pool.async_transport is None
    http = client.api.datahub._client.get_httpx_client()
    # HTTPX picked the proxy up from the environment as it did before.
    assert any("https" in str(pattern.pattern) for pattern in http._mounts)
    client.close()


def test_environment_proxy_is_ignored_without_trust_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:3128")
    client = _client(sync_httpx_args={"trust_env": False})
    assert client._connection_pool.sync_transport is not None
    assert client._connection_pool.async_transport is None
    client.close()


def test_limits_without_a_shared_pool_warns_and_applies_per_client(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:3128")
    with caplog.at_level(logging.WARNING, logger="sasvi._runtime"):
        client = _client(limits=httpx2.Limits(max_connections=5))
    messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("each sync HTTPX client separately" in m for m in messages)
    assert any("each async HTTPX client separately" in m for m in messages)
    http = client.api.datahub._client.get_httpx_client()
    assert _max_connections(_innermost(http._transport)) == 5
    client.close()


def test_no_warning_when_the_pool_is_shared(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="sasvi._runtime"):
        client = _client(limits=httpx2.Limits(max_connections=5))
    assert not [r for r in caplog.records if "separately" in r.getMessage()]
    client.close()


def test_standalone_custom_client_keeps_its_own_pool() -> None:
    from sasvi import CustomEndpointClient

    custom = CustomEndpointClient(config=SVIConfig(base_url=BASE))
    assert isinstance(_innermost(custom._client._transport), httpx2.HTTPTransport)
    assert not isinstance(custom._client._transport._inner, _SharedTransport)  # type: ignore[attr-defined]
    custom.close()

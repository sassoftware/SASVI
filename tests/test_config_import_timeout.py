# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A bundle import gets its own timeout, not the client-wide default.

Live, the SAND ``POST /admin/config`` took about 100 s on a small tenant. It ran
under the 30 s ``SVIConfig.timeout``, so an import the server completed surfaced
as a ``NetworkError`` with an unknown outcome.
"""

from __future__ import annotations

import asyncio
import io
import zipfile
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi._runtime import _call_timeout
from sasvi.admin import ConfigurationBundle
from sasvi.auth import StaticTokenProvider


def _zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.json", "{}")
    return buffer.getvalue()


BUNDLE = ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=_zip())


def _recording(
    seen: list[tuple[str, dict[str, Any]]],
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append((request.url.path, dict(request.extensions["timeout"])))
        return httpx2.Response(200, json={})

    return handler


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    return sasvi.SVIClient(
        config=sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
            async_httpx_args={"transport": httpx2.MockTransport(handler)},
        ),
        auth=StaticTokenProvider("t"),
    )


def test_every_component_request_runs_under_the_default_import_timeout() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []
    client = _client(_recording(seen))

    client.admin.config.import_bundle(BUNDLE, wait_for_refresh=True)

    assert [path.rsplit("/", 2)[-2:] for path, _ in seen] == [
        ["admin", "config"],
        ["svi-alert", "config"],
    ]
    for _, timeout in seen:
        assert timeout["read"] == 600.0


def test_an_explicit_timeout_reaches_the_request() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []
    client = _client(_recording(seen))

    client.admin.config.import_bundle(BUNDLE, include=["sand"], timeout=1800)

    assert seen[0][1]["read"] == 1800.0


def test_the_timeout_ends_with_the_import() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []
    client = _client(_recording(seen))

    client.admin.config.import_bundle(BUNDLE, include=["sand"])
    client.admin.config.export_bundle(include=["sand"])

    assert seen[-1][1]["read"] == 30.0


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf"), True, None])
def test_an_unusable_timeout_sends_nothing(value: Any) -> None:
    seen: list[tuple[str, dict[str, Any]]] = []
    client = _client(_recording(seen))

    with pytest.raises(ValueError, match="timeout"):
        client.admin.config.import_bundle(BUNDLE, timeout=value)

    assert seen == []


def test_a_call_that_passes_its_own_timeout_keeps_it() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []
    client = _client(_recording(seen))
    http = client.api.sand._client.get_httpx_client()

    with _call_timeout(900.0):
        http.request("GET", "/admin/config", timeout=5.0)
        http.request("GET", "/admin/config")

    assert [timeout["read"] for _, timeout in seen] == [5.0, 900.0]


def test_the_call_timeout_reaches_async_requests() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []
    client = _client(_recording(seen))
    http = client.api.sand._client.get_async_httpx_client()

    async def send() -> None:
        with _call_timeout(900.0):
            await http.request("GET", "/admin/config")
        await http.request("GET", "/admin/config")

    asyncio.run(send())

    assert [timeout["read"] for _, timeout in seen] == [900.0, 30.0]

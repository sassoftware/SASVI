# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A cached login token never reaches a host named only by an override.

The origin check compared the cache against ``SASVI_BASE_URL`` alone. A client
built with ``base_url=`` or ``config=`` for another host received the cached
bearer token, and a cached ``verify_ssl=False`` with it.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import httpx2
import pytest

from sasvi import SVIConfig
from sasvi.cli import client as client_mod
from sasvi.cli import maybe_inject_cached_token, token_store
from sasvi.errors import AuthConfigurationError

CACHED = "cached-Fict1onal-token"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # setenv first so monkeypatch records the original state; the injection under
    # test writes os.environ directly, and teardown must remove what it wrote.
    for name in ("SASVI_ACCESS_TOKEN", "SASVI_BASE_URL", "SASVI_VERIFY_SSL"):
        monkeypatch.setenv(name, "placeholder")
        monkeypatch.delenv(name)


def _cache_login(path: Path) -> None:
    token_store.save(
        token_store.CachedToken(
            access_token=CACHED,
            expires_at=time.time() + 3600,
            base_url="https://a.example",
            client_id="sas.cli",
            obtained_at=time.time(),
            verify_ssl=False,
        ),
        path,
    )


def _recording_transport(seen: list[httpx2.Request]) -> httpx2.MockTransport:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    return httpx2.MockTransport(handler)


def test_the_cache_is_not_injected_for_an_override_host(_redirect_token_store: Path) -> None:
    _cache_login(_redirect_token_store)
    decision = client_mod.inject_cached_token(_redirect_token_store, base_url="https://b.example")
    assert decision.reason == "origin-mismatch"
    assert "SASVI_ACCESS_TOKEN" not in os.environ
    assert "SASVI_VERIFY_SSL" not in os.environ


@pytest.mark.parametrize("override", ["base_url", "config"])
def test_build_client_for_another_host_gets_no_cached_token(
    _redirect_token_store: Path, override: str
) -> None:
    _cache_login(_redirect_token_store)
    seen: list[httpx2.Request] = []
    transport = _recording_transport(seen)
    kwargs: dict[str, object] = (
        {"base_url": "https://b.example", "sync_httpx_args": {"transport": transport}}
        if override == "base_url"
        else {
            "config": SVIConfig(
                base_url="https://b.example", sync_httpx_args={"transport": transport}
            )
        }
    )
    empty_env = _redirect_token_store.parent / "empty.env"
    empty_env.write_text("")
    with pytest.raises(AuthConfigurationError):
        client_mod.build_client(token_path=_redirect_token_store, env_file=empty_env, **kwargs)
    assert "SASVI_ACCESS_TOKEN" not in os.environ
    assert seen == []


def test_the_public_hook_honours_an_explicit_base_url(_redirect_token_store: Path) -> None:
    _cache_login(_redirect_token_store)
    assert maybe_inject_cached_token(_redirect_token_store, base_url="https://b.example") is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ

    assert maybe_inject_cached_token(_redirect_token_store, base_url="https://a.example") is True
    assert os.environ["SASVI_ACCESS_TOKEN"] == CACHED


def test_a_matching_override_still_uses_the_cache(_redirect_token_store: Path) -> None:
    _cache_login(_redirect_token_store)
    seen: list[httpx2.Request] = []
    empty_env = _redirect_token_store.parent / "empty.env"
    empty_env.write_text("")
    with client_mod.build_client(
        token_path=_redirect_token_store,
        env_file=empty_env,
        base_url="https://a.example/",
        sync_httpx_args={"transport": _recording_transport(seen)},
    ) as client:
        client.custom.get("/x")
    assert seen[0].headers["Authorization"] == f"Bearer {CACHED}"

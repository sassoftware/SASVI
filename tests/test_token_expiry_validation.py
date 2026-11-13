# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Token lifetimes are validated before any state changes.

A token response whose ``expires_in`` was not a number raised a bare
``ValueError``/``TypeError``/``OverflowError`` that carried the value, after the
refresh token had already been stored. A cached login whose timestamps were NaN
or Infinity never counted as expired, and ``sasvi auth status`` crashed on it.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

import httpx2
import pytest

from sasvi.auth import (
    ClientCredentialsTokenProvider,
    UsernamePasswordTokenProvider,
    _expires_in_seconds,
)
from sasvi.cli import token_store
from sasvi.errors import AuthConfigurationError

CANARY = "Fict1onal"


@pytest.mark.parametrize(
    "value", [CANARY, None, float("inf"), float("nan"), -5, True, [1], "1e400"]
)
def test_an_invalid_expires_in_raises_a_typed_error_without_the_value(value: Any) -> None:
    with pytest.raises(AuthConfigurationError) as excinfo:
        _expires_in_seconds({"expires_in": value})
    assert CANARY not in str(excinfo.value)


@pytest.mark.parametrize(("value", "expected"), [(60, 60), (60.9, 60), ("3600", 3600)])
def test_a_valid_expires_in_is_read(value: Any, expected: int) -> None:
    assert _expires_in_seconds({"expires_in": value}) == expected


def test_a_missing_expires_in_defaults_and_a_huge_one_is_clamped() -> None:
    assert _expires_in_seconds({}) == 3600
    assert _expires_in_seconds({"expires_in": 10**12}) == 366 * 24 * 3600


def _transport(payload: dict[str, Any]) -> httpx2.MockTransport:
    return httpx2.MockTransport(lambda request: httpx2.Response(200, json=payload))


def test_the_password_provider_stores_nothing_on_a_bad_expiry() -> None:
    transport = _transport({"access_token": "a", "refresh_token": "r", "expires_in": CANARY})
    provider = UsernamePasswordTokenProvider(
        base_url="https://viya.example",
        username="u",
        password="p",
        sync_httpx_args={"transport": transport},
    )
    with pytest.raises(AuthConfigurationError):
        provider.get_token()
    assert provider.token_state().has_refresh_token is False


def test_the_client_credentials_provider_raises_typed() -> None:
    transport = _transport({"access_token": "a", "expires_in": None})
    provider = ClientCredentialsTokenProvider(
        base_url="https://viya.example",
        client_id="c",
        client_secret="s",
        sync_httpx_args={"transport": transport},
    )
    with pytest.raises(AuthConfigurationError):
        provider.get_token()


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "-Infinity"])
@pytest.mark.parametrize("key", ["expires_at", "obtained_at"])
def test_a_cache_with_a_non_finite_timestamp_is_unusable(
    tmp_path: Path, key: str, bad: str
) -> None:
    now = time.time()
    entry = {
        "access_token": "t",
        "expires_at": now + 3600,
        "base_url": "https://viya.example",
        "client_id": "sas.cli",
        "obtained_at": now,
    }
    text = json.dumps(entry).replace(json.dumps(entry[key]), bad, 1)
    path = tmp_path / "token.json"
    path.write_text(text)
    assert token_store.load(path) is None


# A lifetime at or below expiry_skew_seconds no longer disables caching.
def _counting_transport(expires_in: int) -> tuple[list[int], httpx2.MockTransport]:
    posts: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        posts.append(1)
        return httpx2.Response(
            200, json={"access_token": f"t{len(posts)}", "expires_in": expires_in}
        )

    return posts, httpx2.MockTransport(handler)


def test_a_lifetime_below_the_skew_is_cached_for_the_whole_lifetime(
    caplog: pytest.LogCaptureFixture,
) -> None:
    posts, transport = _counting_transport(10)
    provider = ClientCredentialsTokenProvider(
        base_url="https://viya.example",
        client_id="c",
        client_secret="s",
        sync_httpx_args={"transport": transport},
    )
    with caplog.at_level(logging.WARNING, logger="sasvi"):
        tokens = {provider.get_token() for _ in range(5)}
    assert len(posts) == 1
    assert tokens == {"t1"}
    state = provider.token_state()
    assert state.expires_at is not None
    assert sum("at or below" in record.message for record in caplog.records) == 1


def test_an_async_lifetime_below_the_skew_is_cached_for_the_whole_lifetime() -> None:
    posts, transport = _counting_transport(10)
    provider = UsernamePasswordTokenProvider(
        base_url="https://viya.example",
        username="u",
        password="p",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    async def run() -> set[str]:
        return {await provider.get_token_async() for _ in range(5)}

    assert asyncio.run(run()) == {"t1"}
    assert len(posts) == 1


def test_a_zero_lifetime_still_refreshes_on_every_call() -> None:
    posts, transport = _counting_transport(0)
    provider = ClientCredentialsTokenProvider(
        base_url="https://viya.example",
        client_id="c",
        client_secret="s",
        sync_httpx_args={"transport": transport},
    )
    for _ in range(3):
        provider.get_token()
    assert len(posts) == 3


# "²".isdigit() is True but int("²") raises a bare ValueError.
@pytest.mark.parametrize("value", ["²", "1²", "١٢", "１２"])
def test_a_non_ascii_digit_string_raises_a_typed_error(value: str) -> None:
    with pytest.raises(AuthConfigurationError):
        _expires_in_seconds({"expires_in": value})


def test_a_padded_ascii_digit_string_is_still_read() -> None:
    assert _expires_in_seconds({"expires_in": " 120 "}) == 120


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_superscript_expiry_fails_typed_through_the_provider(mode: str) -> None:
    transport = _transport({"access_token": "a", "expires_in": "²"})
    provider = ClientCredentialsTokenProvider(
        base_url="https://viya.example",
        client_id="c",
        client_secret="s",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    with pytest.raises(AuthConfigurationError):
        if mode == "sync":
            provider.get_token()
        else:
            asyncio.run(provider.get_token_async())

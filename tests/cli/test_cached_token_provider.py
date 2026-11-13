# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi.cli.cached_token_provider` follows the login cache across an expiry.

`maybe_inject_cached_token` copies the access token into the
environment once. A long-running server built on it kept sending the expired
token, then failed with "Authentication is not configured" until a restart,
even after a second terminal had run `sasvi auth login` again.
"""

from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.cli import token_store
from sasvi.errors import AuthConfigurationError

_BASE_URL = "https://tenant-a.example.com"
_FIRST = "FAKE-FIRST-aaaaaaaaaaaaaaaaaaaaaaaa"
_SECOND = "FAKE-SECOND-bbbbbbbbbbbbbbbbbbbbbbbb"


def _save(path: Path, access_token: str, *, expires_in: float, base_url: str = _BASE_URL) -> None:
    now = time.time()
    token_store.save(
        token_store.CachedToken(
            access_token=access_token,
            expires_at=now + expires_in,
            base_url=base_url,
            client_id="sas.cli",
            obtained_at=now,
        ),
        path,
    )


def _get(provider: object, mode: str) -> str:
    if mode == "sync":
        return provider.get_token()  # type: ignore[attr-defined,no-any-return]
    return asyncio.run(provider.get_token_async())  # type: ignore[attr-defined,no-any-return]


def test_is_exported_from_the_package() -> None:
    from sasvi.cli import cached_token_provider as from_package
    from sasvi.cli.client import cached_token_provider as from_module

    assert from_package is from_module


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_second_login_is_picked_up_after_expiry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    provider = cached_token_provider(path, base_url=_BASE_URL)
    assert _get(provider, mode) == _FIRST

    # Another terminal runs `sasvi auth login`, then the clock passes the first
    # token's expiry.
    _save(path, _SECOND, expires_in=3 * 3600)
    assert _get(provider, mode) == _FIRST
    later = time.time() + 2 * 3600
    monkeypatch.setattr(time, "time", lambda: later)

    assert _get(provider, mode) == _SECOND


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_file_is_read_again_only_when_the_held_token_expired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    reads: list[Path | None] = []
    real_load = token_store.load

    def _counting_load(target: Path | None = None) -> token_store.CachedToken | None:
        reads.append(target)
        return real_load(target)

    monkeypatch.setattr(token_store, "load", _counting_load)
    provider = cached_token_provider(path, base_url=_BASE_URL)

    assert [_get(provider, mode) for _ in range(3)] == [_FIRST] * 3
    assert len(reads) == 1


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("state", ["expired", "missing", "corrupt"])
def test_no_valid_token_raises_the_login_hint(tmp_path: Path, mode: str, state: str) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    if state == "expired":
        _save(path, _FIRST, expires_in=-5)
    elif state == "corrupt":
        path.write_text("{not json", encoding="utf-8")

    provider = cached_token_provider(path, base_url=_BASE_URL)
    with pytest.raises(AuthConfigurationError) as caught:
        _get(provider, mode)

    assert "cached login expired; run sasvi auth login" in str(caught.value)
    assert _FIRST not in str(caught.value)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_token_for_another_origin_is_never_handed_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    monkeypatch.setenv("SASVI_BASE_URL", "https://tenant-b.example.com")

    provider = cached_token_provider(path)
    with pytest.raises(AuthConfigurationError) as caught:
        _get(provider, mode)

    assert _FIRST not in str(caught.value)
    assert "tenant-b.example.com" in str(caught.value)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_later_login_to_another_tenant_is_refused(tmp_path: Path, mode: str) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    provider = cached_token_provider(path, base_url=_BASE_URL)
    assert _get(provider, mode) == _FIRST

    # A second terminal now logs in to a different tenant.
    _save(path, _SECOND, expires_in=3600, base_url="https://tenant-b.example.com")
    provider.invalidate()

    with pytest.raises(AuthConfigurationError) as caught:
        _get(provider, mode)
    assert _SECOND not in str(caught.value)


def test_repr_never_shows_the_token(tmp_path: Path) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    provider = cached_token_provider(path, base_url=_BASE_URL)
    provider.get_token()

    assert _FIRST not in repr(provider)


def test_concurrent_callers_share_one_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    reads: list[int] = []
    real_load = token_store.load

    def _slow_load(target: Path | None = None) -> token_store.CachedToken | None:
        reads.append(1)
        time.sleep(0.05)
        return real_load(target)

    monkeypatch.setattr(token_store, "load", _slow_load)
    provider = cached_token_provider(path, base_url=_BASE_URL)
    results: list[str] = []
    threads = [
        threading.Thread(target=lambda: results.append(provider.get_token())) for _ in range(8)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results == [_FIRST] * 8
    assert len(reads) == 1


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_client_sends_the_new_token_after_a_401(tmp_path: Path, mode: str) -> None:
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    seen: list[str] = []

    def _handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers["Authorization"])
        if request.headers["Authorization"] == f"Bearer {_FIRST}":
            # The tenant revoked the first token; a new login is on disk.
            _save(path, _SECOND, expires_in=3600)
            return httpx2.Response(401, json={"message": "expired"})
        return httpx2.Response(200, json={"ok": True})

    client = SVIClient(
        base_url=_BASE_URL,
        auth=cached_token_provider(path, base_url=_BASE_URL),
        sync_httpx_args={"transport": httpx2.MockTransport(_handler)},
        async_httpx_args={"transport": httpx2.MockTransport(_handler)},
    )
    if mode == "sync":
        response = client.custom.get("/probe")
    else:
        response = asyncio.run(client.custom.get_async("/probe"))

    assert response.status_code == 200
    assert seen == [f"Bearer {_FIRST}", f"Bearer {_SECOND}"]


def test_the_origin_must_be_known_before_any_token_is_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The provider bound itself to the cached tenant, not the client's."""
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    monkeypatch.delenv("SASVI_BASE_URL", raising=False)

    with pytest.raises(AuthConfigurationError, match="base_url"):
        cached_token_provider(path)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_client_for_another_tenant_never_gets_the_cached_token(tmp_path: Path, mode: str) -> None:
    import httpx2

    from sasvi import SVIClient
    from sasvi.cli import cached_token_provider

    path = tmp_path / "token.json"
    _save(path, _FIRST, expires_in=3600)
    sent: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.headers.get("Authorization", ""))
        return httpx2.Response(200, json={})

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        base_url="https://tenant-b.example.com",
        auth=cached_token_provider(path, base_url="https://tenant-b.example.com"),
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
        echo_connection=False,
    )
    with pytest.raises(AuthConfigurationError):
        if mode == "sync":
            client.custom.get("/x")
        else:
            import asyncio

            asyncio.run(client.custom.get_async("/x"))
    assert not any(_FIRST in header for header in sent)


@pytest.mark.parametrize("select", ["argument", "environment"])
def test_the_helpers_read_the_selected_profiles_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, select: str
) -> None:
    """A --profile login lands in token-<profile>.json; the helpers read only token.json."""
    import os

    from sasvi.cli import cached_token_provider, maybe_inject_cached_token

    monkeypatch.setenv("SASVI_TOKEN_FILE", str(tmp_path / "token.json"))
    monkeypatch.setenv("SASVI_PROFILES_FILE", str(tmp_path / "profiles.toml"))
    # maybe_inject_cached_token writes os.environ directly. Record every key it
    # may set first, so the fixture restores the original state afterwards.
    for key in ("SASVI_ACCESS_TOKEN", "SASVI_BASE_URL", "SASVI_VERIFY_SSL"):
        monkeypatch.setenv(key, "placeholder")
        monkeypatch.delenv(key)
    _save(tmp_path / "token-prod.json", _FIRST, expires_in=3600)
    kwargs: dict[str, str] = {}
    if select == "argument":
        kwargs["profile"] = "prod"
    else:
        monkeypatch.setenv("SASVI_PROFILE", "prod")

    provider = cached_token_provider(base_url=_BASE_URL, **kwargs)
    assert provider.get_token() == _FIRST
    monkeypatch.setenv("SASVI_BASE_URL", _BASE_URL)
    assert maybe_inject_cached_token(**kwargs) is True
    assert os.environ["SASVI_ACCESS_TOKEN"] == _FIRST


def test_a_profile_name_cannot_point_the_cache_elsewhere(tmp_path: Path) -> None:
    from sasvi.cli import cached_token_provider
    from sasvi.errors import SVIConfigurationError

    with pytest.raises(SVIConfigurationError):
        cached_token_provider(base_url=_BASE_URL, profile="../escape")

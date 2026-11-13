# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public contract of ``maybe_inject_cached_token``.

The function is re-exported as ``sasvi.cli.maybe_inject_cached_token`` and
consumed by external programs (the svi-mcp / svi-admin-mcp servers) to reuse
the ``sasvi auth login`` token cache. These tests pin the import paths and the
documented behavior so refactors of ``sasvi.cli.client`` can't silently break
downstream integrations.
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from sasvi.cli import token_store


@pytest.fixture(autouse=True)
def _restore_env_after_test() -> Iterator[None]:
    # maybe_inject_cached_token mutates os.environ directly (that is its job);
    # snapshot/restore so the injected values can't leak into later tests
    # outside tests/cli (whose conftest only cleans BEFORE each test).
    saved = {
        k: os.environ.get(k) for k in ("SASVI_ACCESS_TOKEN", "SASVI_BASE_URL", "SASVI_VERIFY_SSL")
    }
    yield
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def _cached_token(*, expires_in: float, verify_ssl: bool = True) -> token_store.CachedToken:
    now = time.time()
    return token_store.CachedToken(
        access_token="cached-token-aaaaaaaaaaaaaaaaaaaaaaa",
        expires_at=now + expires_in,
        base_url="https://cached.example.com",
        client_id="svi-cli",
        obtained_at=now,
        verify_ssl=verify_ssl,
    )


def test_importable_from_package_and_module() -> None:
    from sasvi.cli import maybe_inject_cached_token as from_package
    from sasvi.cli.client import maybe_inject_cached_token as from_module

    assert from_package is from_module


def test_fresh_cache_populates_env(tmp_path: Path) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600), path)

    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_ACCESS_TOKEN"] == "cached-token-aaaaaaaaaaaaaaaaaaaaaaa"
    assert os.environ["SASVI_BASE_URL"] == "https://cached.example.com"
    assert os.environ["SASVI_VERIFY_SSL"] == "true"


def test_preset_env_wins(tmp_path: Path, monkeypatch) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600), path)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "preset-token-aaaaaaaaaaaaaaaaaaaaaa")

    assert maybe_inject_cached_token(path) is False
    assert os.environ["SASVI_ACCESS_TOKEN"] == "preset-token-aaaaaaaaaaaaaaaaaaaaaa"
    assert "SASVI_BASE_URL" not in os.environ


def test_preset_matching_base_url_is_kept(tmp_path: Path, monkeypatch) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600), path)
    # Same origin as the cache (bare host normalizes to the cached URL).
    monkeypatch.setenv("SASVI_BASE_URL", "cached.example.com")

    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_BASE_URL"] == "cached.example.com"
    assert os.environ["SASVI_ACCESS_TOKEN"] == "cached-token-aaaaaaaaaaaaaaaaaaaaaaa"


def test_preset_mismatched_base_url_blocks_token_injection(tmp_path: Path, monkeypatch) -> None:
    # A preset SASVI_BASE_URL for a different host must never receive the
    # cached bearer token (which is scoped to the login origin).
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600), path)
    monkeypatch.setenv("SASVI_BASE_URL", "https://other-tenant.example.com")

    assert maybe_inject_cached_token(path) is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ
    assert os.environ["SASVI_BASE_URL"] == "https://other-tenant.example.com"
    assert "SASVI_VERIFY_SSL" not in os.environ


def test_expired_cache_is_ignored(tmp_path: Path) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=-60), path)

    assert maybe_inject_cached_token(path) is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ


def test_missing_cache_is_ignored(tmp_path: Path) -> None:
    from sasvi.cli import maybe_inject_cached_token

    assert maybe_inject_cached_token(tmp_path / "absent.json") is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ


# live-waiver: the verify_ssl-injection contract below is pure local
# cache-file/env bootstrap behavior with no server interaction to exercise.


def test_verify_ssl_false_travels_with_cache(tmp_path: Path) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600, verify_ssl=False), path)

    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_VERIFY_SSL"] == "false"


def test_preset_verify_ssl_wins(tmp_path: Path, monkeypatch) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600, verify_ssl=False), path)
    monkeypatch.setenv("SASVI_VERIFY_SSL", "true")

    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_VERIFY_SSL"] == "true"


def test_nothing_injected_for_mismatched_base_url(tmp_path: Path, monkeypatch) -> None:
    # A preset SASVI_BASE_URL pointing at a different host must inherit
    # neither the weakened-TLS decision nor the cached bearer token; the whole
    # injection is skipped (tightens the verify_ssl-only guard).
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600, verify_ssl=False), path)
    monkeypatch.setenv("SASVI_BASE_URL", "https://other.example.com")

    assert maybe_inject_cached_token(path) is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ
    assert "SASVI_VERIFY_SSL" not in os.environ


def test_verify_ssl_injected_for_matching_base_url(tmp_path: Path, monkeypatch) -> None:
    # A preset base URL that normalizes to the cached origin is the
    # same trust scope, so the decision still travels.
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600, verify_ssl=False), path)
    monkeypatch.setenv("SASVI_BASE_URL", "cached.example.com")

    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_VERIFY_SSL"] == "false"


def test_injection_skipped_for_unparseable_base_url(tmp_path: Path, monkeypatch) -> None:
    # If the preset base URL can't be normalized, fail closed — inject
    # neither the token nor the trust decision and leave strict verification.
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(_cached_token(expires_in=3600, verify_ssl=False), path)
    monkeypatch.setenv("SASVI_BASE_URL", "ftp://cached.example.com")

    assert maybe_inject_cached_token(path) is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ
    assert "SASVI_VERIFY_SSL" not in os.environ


def test_legacy_cache_without_verify_ssl_defaults_strict(tmp_path: Path) -> None:
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    legacy = {
        "access_token": "cached-token-aaaaaaaaaaaaaaaaaaaaaaa",
        "refresh_token": None,
        "expires_at": time.time() + 3600,
        "base_url": "https://cached.example.com",
        "client_id": "svi-cli",
        "obtained_at": time.time(),
    }
    path.write_text(json.dumps(legacy), encoding="utf-8")

    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_VERIFY_SSL"] == "true"

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The login cache holds one access token and nothing longer lived.

`sasvi auth login` wrote the refresh token to the cache file and nothing
read it back, so a long-lived credential sat on disk for no benefit.

The cache compared base URLs as strings, so the same tenant written
with a trailing slash, another case or `:443` was refused as a "different
host" while `sasvi auth status` still reported "cached login".
"""

from __future__ import annotations

import json
import os
import stat
import time
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from sasvi.cli import token_store

_FAKE_ACCESS = "FAKE-ACCESS-aaaaaaaaaaaaaaaaaaaaaaaa"
_FAKE_REFRESH = "FAKE-REFRESH-bbbbbbbbbbbbbbbbbbbbbbbb"


def _login_provider(captured: dict[str, Any]) -> type:
    class _FakeProvider:
        def __init__(self, **kwargs: Any) -> None:
            captured["init"] = kwargs

        def authorize(self, code: str | None = None) -> str:
            return _FAKE_ACCESS

        def token_state(self) -> Any:
            from sasvi.auth import TokenState

            return TokenState(
                expires_at=datetime.now(timezone.utc) + timedelta(seconds=3600),
                has_refresh_token=True,
            )

    return _FakeProvider


def test_login_does_not_write_the_refresh_token(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
) -> None:
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _login_provider({}))

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])

    assert result.exit_code == 0, (result.stdout, result.stderr)
    text = _redirect_token_store.read_text(encoding="utf-8")
    assert _FAKE_REFRESH not in text
    assert "refresh_token" not in json.loads(text)
    assert json.loads(text)["access_token"] == _FAKE_ACCESS


def test_save_keeps_the_private_modes(tmp_path: Path) -> None:
    path = tmp_path / "sasvi" / "token.json"
    token_store.save(
        token_store.CachedToken(
            access_token=_FAKE_ACCESS,
            expires_at=time.time() + 3600,
            base_url="https://viya.example.com",
            client_id="sas.cli",
            obtained_at=time.time(),
        ),
        path,
    )

    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(path.parent).st_mode) == 0o700
    assert "refresh_token" not in json.loads(path.read_text(encoding="utf-8"))


def test_a_cache_file_that_still_has_the_key_loads_without_it(tmp_path: Path) -> None:
    path = tmp_path / "token.json"
    path.write_text(
        json.dumps({
            "access_token": _FAKE_ACCESS,
            "refresh_token": _FAKE_REFRESH,
            "expires_at": time.time() + 3600,
            "base_url": "https://viya.example.com",
            "client_id": "sas.cli",
            "obtained_at": time.time(),
            "verify_ssl": True,
        }),
        encoding="utf-8",
    )

    loaded = token_store.load(path)

    assert loaded is not None
    assert loaded.access_token == _FAKE_ACCESS
    assert not hasattr(loaded, "refresh_token")
    # Saving what was loaded drops the old key from the file.
    token_store.save(loaded, path)
    assert _FAKE_REFRESH not in path.read_text(encoding="utf-8")


def test_logout_removes_the_file_and_names_it(cli_runner, sasvi_app, _redirect_token_store) -> None:
    token_store.save(
        token_store.CachedToken(
            access_token=_FAKE_ACCESS,
            expires_at=time.time() + 3600,
            base_url="https://viya.example.com",
            client_id="sas.cli",
            obtained_at=time.time(),
        ),
        _redirect_token_store,
    )

    result = cli_runner.invoke(sasvi_app, ["auth", "logout"])

    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert not _redirect_token_store.exists()
    combined = (result.stdout + (result.stderr or "")).replace("\n", "")
    assert _redirect_token_store.name in combined


# --- Base URL comparison -----------------------------------------------------
# The cache compared base URLs as strings after `normalize_base_url`, which
# keeps a trailing slash, the host's case and an explicit default port. A login
# saved for `https://tenant-a.example.com/` was refused for the same tenant
# written without the slash, the warning blamed a "different host", and
# `sasvi auth status` still reported "cached login" for a token the client
# would refuse.

_TENANT_A = "https://tenant-a.example.com"

_SAME_ORIGIN = [
    pytest.param("https://tenant-a.example.com/", id="trailing-slash"),
    pytest.param("https://TENANT-A.Example.COM", id="host-case"),
    pytest.param("HTTPS://tenant-a.example.com", id="scheme-case"),
    pytest.param("https://tenant-a.example.com:443", id="default-port"),
    pytest.param("https://Tenant-A.example.com:443/", id="all-three"),
    pytest.param("tenant-a.example.com", id="bare-host"),
]

_OTHER_ORIGIN = [
    pytest.param("https://tenant-b.example.com", id="other-host"),
    pytest.param("http://tenant-a.example.com", id="http-downgrade"),
    pytest.param("https://tenant-a.example.com:8443", id="other-port"),
    pytest.param("https://tenant-a.example.com@evil.example.com", id="userinfo-trick"),
    pytest.param("https://tenant-a.example.com.evil.example.com", id="suffix-host"),
    pytest.param("ftp://tenant-a.example.com", id="other-scheme"),
]


@pytest.fixture
def _restore_injected_env() -> Iterator[None]:
    names = ("SASVI_ACCESS_TOKEN", "SASVI_BASE_URL", "SASVI_VERIFY_SSL")
    saved = {name: os.environ.get(name) for name in names}
    yield
    for name, value in saved.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


def _save_for(path: Path, base_url: str) -> None:
    token_store.save(
        token_store.CachedToken(
            access_token=_FAKE_ACCESS,
            expires_at=time.time() + 3600,
            base_url=base_url,
            client_id="sas.cli",
            obtained_at=time.time(),
            verify_ssl=False,
        ),
        path,
    )


@pytest.mark.parametrize("saved_as", [_TENANT_A, "https://tenant-a.example.com/"])
@pytest.mark.parametrize("env_base_url", _SAME_ORIGIN)
def test_the_same_origin_written_another_way_gets_the_token(
    tmp_path: Path, monkeypatch, _restore_injected_env, saved_as: str, env_base_url: str
) -> None:
    from sasvi.cli import cached_token_provider, maybe_inject_cached_token

    path = tmp_path / "token.json"
    _save_for(path, saved_as)
    monkeypatch.setenv("SASVI_BASE_URL", env_base_url)

    assert cached_token_provider(path).get_token() == _FAKE_ACCESS
    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_ACCESS_TOKEN"] == _FAKE_ACCESS
    assert os.environ["SASVI_VERIFY_SSL"] == "false"


@pytest.mark.parametrize("env_base_url", _OTHER_ORIGIN)
def test_another_origin_still_gets_nothing(
    tmp_path: Path, monkeypatch, caplog, _restore_injected_env, env_base_url: str
) -> None:
    from sasvi.cli import cached_token_provider, maybe_inject_cached_token
    from sasvi.errors import AuthConfigurationError

    path = tmp_path / "token.json"
    _save_for(path, _TENANT_A)
    monkeypatch.setenv("SASVI_BASE_URL", env_base_url)

    assert maybe_inject_cached_token(path) is False
    assert "SASVI_ACCESS_TOKEN" not in os.environ
    assert "SASVI_VERIFY_SSL" not in os.environ
    with pytest.raises(AuthConfigurationError):
        cached_token_provider(path).get_token()
    assert _FAKE_ACCESS not in caplog.text


def test_save_stores_the_canonical_base_url(tmp_path: Path) -> None:
    path = tmp_path / "token.json"
    _save_for(path, "https://Tenant-A.example.com:443/")

    assert json.loads(path.read_text(encoding="utf-8"))["base_url"] == _TENANT_A
    loaded = token_store.load(path)
    assert loaded is not None
    assert loaded.base_url == _TENANT_A


@pytest.mark.parametrize(
    ("env_base_url", "expected"),
    [
        pytest.param("https://TENANT-A.example.com/", "cached login", id="same-origin"),
        pytest.param(None, "cached login", id="unset"),
        pytest.param("https://tenant-b.example.com", "unconfigured", id="other-host"),
        pytest.param("https://tenant-a.example.com:8443", "unconfigured", id="other-port"),
    ],
)
def test_auth_status_reports_the_mode_the_client_will_use(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store, env_base_url, expected
) -> None:
    _save_for(_redirect_token_store, "https://tenant-a.example.com/")
    if env_base_url is not None:
        monkeypatch.setenv("SASVI_BASE_URL", env_base_url)

    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])

    assert result.exit_code == 0, (result.stdout, result.stderr)
    payload = json.loads(result.stdout)["data"]
    assert payload["effective_mode"] == expected
    assert payload["cached_token"]["usable_for_base_url"] is (expected == "cached login")
    assert _FAKE_ACCESS not in result.stdout


def test_a_cached_ca_bundle_path_is_injected_as_the_path(
    tmp_path: Path, monkeypatch, _restore_injected_env
) -> None:
    """The cache turned a CA bundle path into ``true`` on load."""
    from sasvi.cli import maybe_inject_cached_token

    path = tmp_path / "token.json"
    token_store.save(
        token_store.CachedToken(
            access_token=_FAKE_ACCESS,
            expires_at=time.time() + 3600,
            base_url=_TENANT_A,
            client_id="sas.cli",
            obtained_at=time.time(),
            verify_ssl="/etc/ssl/private-ca.pem",
        ),
        path,
    )
    monkeypatch.setenv("SASVI_BASE_URL", _TENANT_A)
    monkeypatch.delenv("SASVI_VERIFY_SSL", raising=False)

    assert token_store.load(path).verify_ssl == "/etc/ssl/private-ca.pem"
    assert maybe_inject_cached_token(path) is True
    assert os.environ["SASVI_VERIFY_SSL"] == "/etc/ssl/private-ca.pem"


@pytest.mark.parametrize("stored", [0, None, "", [], {"x": 1}])
def test_an_unrecognised_cached_verify_ssl_loads_as_strict(tmp_path: Path, stored: Any) -> None:
    path = tmp_path / "token.json"
    token_store.save(
        token_store.CachedToken(
            access_token=_FAKE_ACCESS,
            expires_at=time.time() + 3600,
            base_url=_TENANT_A,
            client_id="sas.cli",
            obtained_at=time.time(),
        ),
        path,
    )
    payload = json.loads(path.read_text())
    payload["verify_ssl"] = stored
    path.write_text(json.dumps(payload))

    assert token_store.load(path).verify_ssl is True

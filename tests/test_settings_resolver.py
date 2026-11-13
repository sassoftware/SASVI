# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The one settings resolver behind ``SVIClient.from_env`` and every ``sasvi`` command.

Precedence, highest first: overrides, process environment, ``.env`` file,
profile, login cache. The SDK reads a file only when asked, never writes
``os.environ``, and offers a cached token only to the origin it was issued for.
"""

# live-waiver: resolve_settings, ResolvedSettings, LoginCacheDecision, SettingSource,
#   read_env_file, SECRET_SETTINGS, from_env -- local configuration resolution: it reads
#   the environment, a .env file, profiles.toml and the login cache, and sends nothing
#   to a tenant; the live suite already builds its client through from_env.

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

import pytest

from sasvi import SVIClient, _token_store
from sasvi.auth import ClientCredentialsTokenProvider, StaticTokenProvider
from sasvi.errors import SVIConfigurationError
from sasvi.profiles import Profile, ProfileNotFoundError, set_profile
from sasvi.settings import SettingSource, read_env_file, resolve_settings

URL_A = "https://a.example.com"
URL_B = "https://b.example.com"
CACHED_TOKEN = "cached-token-aaaaaaaaaaaaaaaaaaaaaaaaaaaa"
ENV_TOKEN = "env-token-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    return tmp_path / "token.json"


@pytest.fixture
def profiles(tmp_path: Path) -> Path:
    return tmp_path / "profiles.toml"


def _save_cache(path: Path, *, base_url: str = URL_A, verify_ssl: bool | str = True) -> None:
    now = time.time()
    _token_store.save(
        _token_store.CachedToken(
            access_token=CACHED_TOKEN,
            expires_at=now + 3600,
            base_url=base_url,
            client_id="sas.cli",
            obtained_at=now,
            verify_ssl=verify_ssl,
        ),
        path,
    )


def test_no_options_is_the_sasvi_part_of_the_environment() -> None:
    settings = resolve_settings(environ={"SASVI_BASE_URL": URL_A, "HOME": "/home/x"})

    assert dict(settings.values) == {"SASVI_BASE_URL": URL_A}
    assert settings.source_of("SASVI_BASE_URL") is SettingSource.ENVIRONMENT
    assert settings.login_cache.reason == "not-requested"
    assert settings.profile is None


def test_precedence_override_env_file_profile(tmp_path: Path, profiles: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_BASE_URL=https://file.example.com\nSASVI_CLIENT_ID=file-id\n")
    set_profile(
        Profile(
            name="p", base_url="https://profile.example.com", client_id="p-id", verify_ssl=False
        ),
        path=profiles,
    )

    settings = resolve_settings(
        environ={"SASVI_BASE_URL": "https://env.example.com"},
        overrides={"SASVI_CLIENT_ID": "override-id"},
        env_file=env_file,
        profile="p",
        profiles_file=profiles,
    )

    assert settings.get("SASVI_CLIENT_ID") == "override-id"
    assert settings.source_of("SASVI_CLIENT_ID") is SettingSource.OVERRIDE
    assert settings.get("SASVI_BASE_URL") == "https://env.example.com"
    assert settings.source_of("SASVI_BASE_URL") is SettingSource.ENVIRONMENT
    assert settings.get("SASVI_VERIFY_SSL") == "false"
    assert settings.source_of("SASVI_VERIFY_SSL") is SettingSource.PROFILE
    assert settings.profile is not None and settings.profile.name == "p"


def test_env_file_beats_profile(tmp_path: Path, profiles: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_BASE_URL=https://file.example.com\n")
    set_profile(Profile(name="p", base_url="https://profile.example.com"), path=profiles)

    settings = resolve_settings(environ={}, env_file=env_file, profile="p", profiles_file=profiles)

    assert settings.source_of("SASVI_BASE_URL") is SettingSource.ENV_FILE


def test_an_undefined_profile_raises(profiles: Path) -> None:
    with pytest.raises(ProfileNotFoundError, match="nope"):
        resolve_settings(environ={}, profile="nope", profiles_file=profiles)


def test_a_missing_env_file_raises(tmp_path: Path) -> None:
    with pytest.raises(SVIConfigurationError, match="missing.env"):
        resolve_settings(env_file=tmp_path / "missing.env")


def test_the_resolver_never_writes_the_environment(
    tmp_path: Path, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for key in ("SASVI_BASE_URL", "SASVI_ACCESS_TOKEN", "SASVI_VERIFY_SSL", "SASVI_USERNAME"):
        monkeypatch.delenv(key, raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_USERNAME=filed\n")
    _save_cache(cache)
    before = dict(os.environ)

    settings = resolve_settings(env_file=env_file, use_login_cache=True, login_cache_path=cache)

    assert settings.login_cache.used
    assert dict(os.environ) == before


def test_login_cache_is_the_lowest_layer_and_supplies_url_and_tls(cache: Path) -> None:
    _save_cache(cache, verify_ssl=False)

    settings = resolve_settings(environ={}, use_login_cache=True, login_cache_path=cache)

    assert settings.get("SASVI_ACCESS_TOKEN") == CACHED_TOKEN
    assert settings.get("SASVI_BASE_URL") == URL_A
    assert settings.get("SASVI_VERIFY_SSL") == "false"
    assert settings.credential_mode == "login"
    assert {settings.source_of(k) for k in settings.login_cache.supplied_keys} == {
        SettingSource.LOGIN_CACHE
    }


def test_login_cache_is_not_read_unless_asked(cache: Path) -> None:
    _save_cache(cache)

    settings = resolve_settings(environ={}, login_cache_path=cache)

    assert settings.get("SASVI_ACCESS_TOKEN") is None
    assert settings.login_cache.reason == "not-requested"


def test_a_preset_token_wins_over_the_cache(cache: Path) -> None:
    _save_cache(cache)

    settings = resolve_settings(
        environ={"SASVI_ACCESS_TOKEN": ENV_TOKEN}, use_login_cache=True, login_cache_path=cache
    )

    assert settings.login_cache.reason == "token-preset"
    assert settings.get("SASVI_ACCESS_TOKEN") == ENV_TOKEN


def test_the_cache_is_withheld_from_another_origin(
    cache: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The cached token and its TLS decision go to the cached origin only."""
    _save_cache(cache, verify_ssl=False)

    with caplog.at_level(logging.WARNING, logger="sasvi.settings"):
        settings = resolve_settings(
            environ={"SASVI_BASE_URL": URL_B}, use_login_cache=True, login_cache_path=cache
        )

    assert settings.login_cache.reason == "origin-mismatch"
    assert settings.get("SASVI_ACCESS_TOKEN") is None
    assert settings.get("SASVI_VERIFY_SSL") is None
    assert CACHED_TOKEN not in caplog.text
    assert "b.example.com" in caplog.text


def test_an_explicit_base_url_is_the_origin_that_is_checked(cache: Path) -> None:
    """An override for another host never receives the cached token."""
    _save_cache(cache)

    refused = resolve_settings(
        environ={}, use_login_cache=True, login_cache_path=cache, base_url=URL_B
    )
    allowed = resolve_settings(
        environ={}, use_login_cache=True, login_cache_path=cache, base_url=URL_A + "/"
    )

    assert refused.login_cache.reason == "origin-mismatch"
    assert allowed.login_cache.used


def test_a_profile_uses_its_own_login_cache(
    profiles: Path, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_token_store, "default_token_path", lambda: cache)
    _save_cache(cache.with_name("token-p.json"), base_url=URL_B)
    _save_cache(cache, base_url=URL_A)
    set_profile(Profile(name="p", base_url=URL_B), path=profiles)

    settings = resolve_settings(
        environ={}, use_login_cache=True, profile="p", profiles_file=profiles
    )

    assert settings.login_cache.path == cache.with_name("token-p.json")
    assert settings.login_cache.used
    assert settings.get("SASVI_BASE_URL") == URL_B


def test_a_profile_auth_mismatch_is_a_warning(profiles: Path) -> None:
    set_profile(Profile(name="p", base_url=URL_A, auth="client-credentials"), path=profiles)

    settings = resolve_settings(
        environ={"SASVI_ACCESS_TOKEN": ENV_TOKEN}, profile="p", profiles_file=profiles
    )

    assert settings.credential_mode == "token"
    assert any("expects auth=client-credentials" in w for w in settings.warnings)


def test_allow_insecure_from_a_file_is_ignored(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_ALLOW_INSECURE=true\n")

    settings = resolve_settings(environ={}, env_file=env_file)

    assert "SASVI_ALLOW_INSECURE" not in settings.values
    assert any("SASVI_ALLOW_INSECURE" in w for w in settings.warnings)


def test_repr_and_redacted_never_show_a_credential(tmp_path: Path) -> None:
    settings = resolve_settings(
        environ={
            "SASVI_ACCESS_TOKEN": ENV_TOKEN,
            "SASVI_PASSWORD": "hunter2",
            "SASVI_BASE_URL": URL_A,
        }
    )

    assert ENV_TOKEN not in repr(settings)
    assert "hunter2" not in repr(settings)
    assert settings.redacted()["SASVI_PASSWORD"] == "<set>"
    assert ENV_TOKEN not in str(settings.to_dict())


def test_read_env_file_grammar(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\nexport SASVI_BASE_URL=https://x.example # note\nSASVI_A='q # kept'\n"
        "SASVI_A=second\n"
    )

    assert read_env_file(env_file) == {
        "SASVI_BASE_URL": "https://x.example",
        "SASVI_A": "q # kept",
    }


# --- from_env ---------------------------------------------------------------


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in list(os.environ):
        if key.startswith("SASVI_"):
            monkeypatch.delenv(key)


@pytest.mark.usefixtures("clean_env")
def test_from_env_without_options_reads_only_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, cache: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(f"SASVI_BASE_URL={URL_A}\nSASVI_ACCESS_TOKEN={ENV_TOKEN}\n")
    monkeypatch.setattr(_token_store, "default_token_path", lambda: cache)
    _save_cache(cache)

    with pytest.raises(SVIConfigurationError):
        SVIClient.from_env()


@pytest.mark.usefixtures("clean_env")
def test_from_env_reads_an_env_file_when_asked(tmp_path: Path) -> None:
    env_file = tmp_path / "x.env"
    env_file.write_text(f"SASVI_BASE_URL={URL_A}\nSASVI_ACCESS_TOKEN={ENV_TOKEN}\n")

    with SVIClient.from_env(env_file=env_file) as client:
        assert client.runtime_config.base_url == URL_A
        assert isinstance(client.auth, StaticTokenProvider)


@pytest.mark.usefixtures("clean_env")
def test_from_env_uses_the_login_cache_when_asked(
    cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_token_store, "default_token_path", lambda: cache)
    _save_cache(cache)

    with SVIClient.from_env(use_login_cache=True) as client:
        assert client.runtime_config.base_url == URL_A
        assert client.auth.get_token() == CACHED_TOKEN
    assert "SASVI_ACCESS_TOKEN" not in os.environ


@pytest.mark.usefixtures("clean_env")
def test_from_env_with_a_profile(profiles: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SASVI_PROFILES_FILE", str(profiles))
    monkeypatch.setenv("SASVI_CLIENT_SECRET", "s3cret-value")
    set_profile(Profile(name="p", base_url=URL_B, client_id="svc"), path=profiles)

    with SVIClient.from_env(profile="p") as client:
        assert client.runtime_config.base_url == URL_B
        assert isinstance(client.auth, ClientCredentialsTokenProvider)
        assert client.auth.client_id == "svc"


@pytest.mark.usefixtures("clean_env")
def test_from_env_explicit_base_url_is_checked_against_the_cache(
    cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_token_store, "default_token_path", lambda: cache)
    _save_cache(cache)

    with pytest.raises(SVIConfigurationError):
        SVIClient.from_env(use_login_cache=True, base_url=URL_B)


@pytest.mark.usefixtures("clean_env")
def test_from_env_refuses_settings_with_resolver_options() -> None:
    settings = resolve_settings(environ={"SASVI_BASE_URL": URL_A, "SASVI_ACCESS_TOKEN": ENV_TOKEN})

    with pytest.raises(SVIConfigurationError, match="settings="):
        SVIClient.from_env(settings=settings, use_login_cache=True)
    with SVIClient.from_env(settings=settings) as client:
        assert client.runtime_config.base_url == URL_A

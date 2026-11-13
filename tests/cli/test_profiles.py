# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Named profiles: ``profiles.toml``, ``sasvi profile ...`` and ``--profile``.

A profile names a tenant, its TLS setting, a client id and the expected
credential. It never holds a secret, it is written ``0600`` and never through a
symbolic link, and it sits below the environment and the ``.env`` file.
"""

# live-waiver: Profile, ProfileFile, ProfileFileError, ProfileNotFoundError, AUTH_MODES,
#   PROFILE_KEYS, AuthMode, active_profile_name, delete_profile, get_profile, load_profiles,
#   profiles_path, render_profiles, save_profiles, set_default_profile, set_profile,
#   validate_profile_name -- local file management; nothing reaches a tenant.

from __future__ import annotations

import json
import os
import stat
import time
from pathlib import Path
from typing import Any

import httpx2
import pytest

from sasvi import _token_store
from sasvi.errors import SVIConfigurationError
from sasvi.profiles import (
    Profile,
    ProfileFileError,
    ProfileNotFoundError,
    active_profile_name,
    load_profiles,
    set_default_profile,
    set_profile,
)
from tests.cli.conftest import CliTransport

PROFILE_URL = "https://profile.example.test"


def _data(stdout: str) -> Any:
    document = json.loads(stdout)
    assert str(document["schema"]).startswith("sasvi.profile.") or document["schema"] == (
        "sasvi.auth.status/1"
    )
    return document["data"]


# --- the file -------------------------------------------------------------------


def test_round_trip_and_private_mode(_redirect_profiles_file: Path) -> None:
    path = set_profile(
        Profile(
            name="prod",
            base_url="viya.example.com",
            verify_ssl=False,
            client_id="sas.cli",
            auth="login",
        )
    )

    loaded = load_profiles()
    assert path == _redirect_profiles_file
    assert loaded.profiles["prod"].base_url == "https://viya.example.com"
    assert loaded.profiles["prod"].verify_ssl is False
    assert loaded.profiles["prod"].auth == "login"
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700


def test_quoted_values_survive(_redirect_profiles_file: Path, tmp_path: Path) -> None:
    bundle = tmp_path / 'ca "x".pem'
    bundle.write_text("x")
    set_profile(Profile(name="q", verify_ssl=str(bundle)))

    assert load_profiles().profiles["q"].verify_ssl == str(bundle)


@pytest.mark.parametrize(
    "key", ["password", "client_secret", "access_token", "apiKey", "refresh-token"]
)
def test_a_secret_looking_key_makes_the_file_unreadable(
    _redirect_profiles_file: Path, key: str
) -> None:
    _redirect_profiles_file.write_text(
        f'[profiles.p]\nbase_url = "https://x.example"\n{json.dumps(key)} = "hunter2"\n'
    )

    with pytest.raises(ProfileFileError) as excinfo:
        load_profiles()

    assert key in str(excinfo.value)
    assert "hunter2" not in str(excinfo.value)


def test_a_top_level_secret_is_refused_too(_redirect_profiles_file: Path) -> None:
    _redirect_profiles_file.write_text('token = "hunter2"\n')

    with pytest.raises(ProfileFileError, match="credential"):
        load_profiles()


def test_unknown_keys_and_bad_urls_are_refused(_redirect_profiles_file: Path) -> None:
    _redirect_profiles_file.write_text('[profiles.p]\ncolour = "blue"\n')
    with pytest.raises(ProfileFileError, match="colour"):
        load_profiles()

    _redirect_profiles_file.write_text('[profiles.p]\nbase_url = "https://u:pw@x.example"\n')
    with pytest.raises(ProfileFileError) as excinfo:
        load_profiles()
    assert "pw@" not in str(excinfo.value)


@pytest.mark.skipif(os.name != "posix", reason="symlinks need POSIX")
def test_a_symlinked_profiles_file_is_not_written_through(
    _redirect_profiles_file: Path, tmp_path: Path
) -> None:
    real = tmp_path / "elsewhere.toml"
    real.write_text("")
    _redirect_profiles_file.symlink_to(real)

    with pytest.raises(ProfileFileError, match="symbolic link"):
        set_profile(Profile(name="p", base_url=PROFILE_URL))

    assert real.read_text() == ""
    assert _redirect_profiles_file.is_symlink()


@pytest.mark.parametrize("name", ["../x", "a/b", "", ".hidden", "x" * 65])
def test_profile_names_are_safe_file_name_parts(name: str) -> None:
    with pytest.raises(SVIConfigurationError):
        set_profile(Profile(name=name, base_url=PROFILE_URL))


def test_active_profile_precedence(
    _redirect_profiles_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_profile(Profile(name="a", base_url=PROFILE_URL))
    set_profile(Profile(name="b", base_url=PROFILE_URL))
    assert active_profile_name() is None
    set_default_profile("a")
    assert active_profile_name() == "a"
    monkeypatch.setenv("SASVI_PROFILE", "b")
    assert active_profile_name() == "b"
    assert active_profile_name("c") == "c"
    with pytest.raises(ProfileNotFoundError):
        set_default_profile("zzz")


# --- the commands ---------------------------------------------------------------


def test_profile_set_list_show_use_delete(
    cli_runner: Any, sasvi_app: Any, _redirect_profiles_file: Path, _redirect_token_store: Path
) -> None:
    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "profile", "set", "dev", "--base-url", PROFILE_URL, "--verify-ssl", "false"],
    )
    assert result.exit_code == 0, result.output
    assert _data(result.stdout)["profile"]["base_url"] == PROFILE_URL

    result = cli_runner.invoke(sasvi_app, ["--json", "profile", "set", "dev", "--auth", "login"])
    assert result.exit_code == 0, result.output
    stored = _data(result.stdout)["profile"]
    assert stored["verify_ssl"] is False
    assert stored["auth"] == "login"

    listed = _data(cli_runner.invoke(sasvi_app, ["--json", "profile", "list"]).stdout)
    assert [row["name"] for row in listed] == ["dev"]
    assert listed[0]["default"] is False

    used = cli_runner.invoke(sasvi_app, ["--json", "profile", "use", "dev"])
    assert used.exit_code == 0, used.output
    assert _data(used.stdout)["default"] == "dev"

    shown = _data(cli_runner.invoke(sasvi_app, ["--json", "profile", "show"]).stdout)
    assert shown["name"] == "dev"
    assert shown["default"] is True

    login = _redirect_token_store.with_name("token-dev.json")
    login.write_text("{}")
    deleted = cli_runner.invoke(sasvi_app, ["--json", "profile", "delete", "dev"])
    assert deleted.exit_code == 0, deleted.output
    assert _data(deleted.stdout) == {
        "status": "ok",
        "removed": True,
        "login_removed": True,
        "path": str(_redirect_profiles_file),
    }
    assert not login.exists()
    assert load_profiles().default is None


def test_profile_set_refuses_bad_values(cli_runner: Any, sasvi_app: Any) -> None:
    bad_auth = cli_runner.invoke(sasvi_app, ["profile", "set", "p", "--auth", "magic"])
    bad_tls = cli_runner.invoke(sasvi_app, ["profile", "set", "p", "--verify-ssl", "/no/such"])
    bad_name = cli_runner.invoke(sasvi_app, ["profile", "set", "../p", "--base-url", PROFILE_URL])

    assert bad_auth.exit_code == 2
    assert bad_tls.exit_code == 2
    assert bad_name.exit_code == 2


def test_profile_show_without_a_selection_is_a_usage_error(cli_runner: Any, sasvi_app: Any) -> None:
    assert cli_runner.invoke(sasvi_app, ["profile", "show"]).exit_code == 2


def test_an_undefined_profile_is_a_usage_error(cli_runner: Any, sasvi_app: Any) -> None:
    result = cli_runner.invoke(sasvi_app, ["--profile", "nope", "auth", "status"])

    assert result.exit_code == 2
    assert "nope" in result.stderr


def test_a_malformed_profile_option_is_rejected(cli_runner: Any, sasvi_app: Any) -> None:
    assert cli_runner.invoke(sasvi_app, ["--profile", "../x", "auth", "status"]).exit_code == 2


# --- --profile drives the client -------------------------------------------------


def _identity_route(cli_transport: CliTransport) -> None:
    cli_transport.route("GET", "/identities/users/@currentUser", json={"id": "u", "name": "U"})


def test_profile_option_picks_the_tenant(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SASVI_BASE_URL")
    set_profile(Profile(name="x", base_url=PROFILE_URL))
    _identity_route(cli_transport)

    result = cli_runner.invoke(sasvi_app, ["--profile", "x", "whoami"])

    assert result.exit_code == 0, result.output
    assert {request.url.host for request in cli_transport.requests} == {"profile.example.test"}
    assert "profile: x" in result.stderr
    assert "base URL from: profile x" in result.stderr


def test_sasvi_profile_env_and_the_default_select_too(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SASVI_BASE_URL")
    set_profile(Profile(name="x", base_url=PROFILE_URL))
    set_profile(Profile(name="y", base_url="https://other.example.test"))
    set_default_profile("y")
    _identity_route(cli_transport)

    assert cli_runner.invoke(sasvi_app, ["whoami"]).exit_code == 0
    assert cli_transport.requests[-1].url.host == "other.example.test"
    monkeypatch.setenv("SASVI_PROFILE", "x")
    assert cli_runner.invoke(sasvi_app, ["whoami"]).exit_code == 0
    assert cli_transport.requests[-1].url.host == "profile.example.test"


def test_the_environment_beats_the_profile(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    set_profile(Profile(name="x", base_url=PROFILE_URL))
    _identity_route(cli_transport)

    result = cli_runner.invoke(sasvi_app, ["--profile", "x", "whoami"])

    assert result.exit_code == 0, result.output
    assert {request.url.host for request in cli_transport.requests} == {"viya.example.test"}


def test_a_profile_login_is_cached_per_profile(
    cli_runner: Any,
    sasvi_app: Any,
    monkeypatch: pytest.MonkeyPatch,
    _redirect_token_store: Path,
) -> None:
    from sasvi.cli import client as cli_client

    set_profile(Profile(name="x", base_url=PROFILE_URL, client_id="profile-client"))
    now = time.time()
    _token_store.save(
        _token_store.CachedToken(
            access_token="profile-token-" + "a" * 30,
            expires_at=now + 3600,
            base_url=PROFILE_URL,
            client_id="profile-client",
            obtained_at=now,
        ),
        _redirect_token_store.with_name("token-x.json"),
    )
    seen: list[httpx2.Request] = []

    def _handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"id": "u"})

    real = cli_client.build_client

    def _build(**kwargs: Any) -> Any:
        kwargs.setdefault("sync_httpx_args", {"transport": httpx2.MockTransport(_handler)})
        return real(**kwargs)

    monkeypatch.setattr(cli_client, "build_client", _build)

    result = cli_runner.invoke(sasvi_app, ["--profile", "x", "whoami"])
    status = cli_runner.invoke(sasvi_app, ["--json", "--profile", "x", "auth", "status"])

    assert result.exit_code == 0, result.output
    assert seen[0].headers["authorization"] == "Bearer profile-token-" + "a" * 30
    payload = _data(status.stdout)
    assert payload["profile"] == "x"
    assert payload["effective_mode"] == "cached login"
    assert payload["token_file"].endswith("token-x.json")
    # The default cache is untouched and unused.
    assert not _redirect_token_store.exists()

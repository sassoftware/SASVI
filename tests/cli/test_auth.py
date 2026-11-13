# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import os
import stat
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from sasvi.auth import TokenState


def _state() -> TokenState:
    # The CLI reads the expiry through the provider's public token_state().
    return TokenState(
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=3600),
        has_refresh_token=True,
    )


def test_auth_status_unconfigured(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["effective_mode"] == "unconfigured"
    assert payload["cached_token"] is None


def test_auth_status_reports_env_token(cli_runner, sasvi_app, monkeypatch):
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "secret-token-aaaaaaaaaaaaaaaaaaaaaaaa")
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["effective_mode"] == "env: SASVI_ACCESS_TOKEN"
    # Secret must be redacted.
    assert "secret-token" not in result.stdout


def test_auth_logout_no_op(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "logout"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "ok"
    assert payload["removed"] is False


def test_auth_login_persists_token(cli_runner, sasvi_app, monkeypatch, _redirect_token_store):
    """``sasvi auth login --code-stdin`` reads the code and saves a token."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")

    captured: dict[str, Any] = {}

    class _FakeProvider:
        def __init__(self, **kwargs: Any) -> None:
            captured["init"] = kwargs

        def build_authorization_url(self) -> tuple[str, str]:
            return ("https://viya.example.com/SASLogon/oauth/authorize?x=1", "verifier")

        def token_state(self) -> TokenState:
            return _state()

        def authorize(self, code: str | None = None) -> str:
            captured["code"] = code or captured["init"]["prompt_for_code"](
                "https://viya.example.com/SASLogon/oauth/authorize?x=1"
            )
            return "access-token-abc123"

    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _FakeProvider)

    result = cli_runner.invoke(
        sasvi_app,
        ["auth", "login", "--code-stdin", "--no-browser"],
        input="the-code\n",
    )
    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert captured["code"] == "the-code"
    assert captured["init"]["base_url"] == "https://viya.example.com"
    assert captured["init"]["open_browser"] is False

    token_path = _redirect_token_store
    assert token_path.is_file()
    mode = stat.S_IMODE(os.stat(token_path).st_mode)
    assert mode == 0o600, oct(mode)
    payload = json.loads(token_path.read_text())
    assert payload["access_token"] == "access-token-abc123"
    # The refresh token is never written.
    assert "refresh_token" not in payload
    assert payload["base_url"] == "https://viya.example.com"
    assert payload["verify_ssl"] is True


def test_auth_login_status_round_trip(cli_runner, sasvi_app, monkeypatch, _redirect_token_store):
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")

    class _FakeProvider:
        def __init__(self, **kwargs: Any) -> None:
            pass

        def build_authorization_url(self) -> tuple[str, str]:
            return ("https://viya.example.com/oauth/authorize", "v")

        def token_state(self) -> TokenState:
            return _state()

        def authorize(self, code: str | None = None) -> str:
            return "fresh-token"

    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _FakeProvider)
    cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])

    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    # No SASVI_ACCESS_TOKEN env was set, so the cache must drive the mode.
    assert payload["effective_mode"] == "cached login"
    assert payload["cached_token"]["base_url"] == "https://viya.example.com"
    assert payload["cached_token"]["verify_ssl"] is True


def test_auth_logout_removes_file(cli_runner, sasvi_app, monkeypatch, _redirect_token_store):
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")

    class _FakeProvider:
        def __init__(self, **kwargs: Any) -> None:
            pass

        def build_authorization_url(self) -> tuple[str, str]:
            return ("https://viya.example.com/oauth/authorize", "v")

        def token_state(self) -> TokenState:
            return _state()

        def authorize(self, code: str | None = None) -> str:
            return "token"

    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _FakeProvider)
    cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])

    assert _redirect_token_store.is_file()
    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "logout"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload == {"status": "ok", "removed": True, "path": str(_redirect_token_store)}
    assert not _redirect_token_store.is_file()


def test_auth_login_missing_base_url_aborts(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])
    assert result.exit_code == 2, result.output
    assert "base URL" in result.stderr or "base URL" in result.output


def _make_provider_factory(captured: dict[str, Any]):
    class _FakeProvider:
        def __init__(self, **kwargs: Any) -> None:
            captured["init"] = kwargs

        def build_authorization_url(self) -> tuple[str, str]:
            return ("https://viya.example.com/SASLogon/oauth/authorize?x=1", "verifier")

        def token_state(self) -> TokenState:
            return _state()

        def authorize(self, code: str | None = None) -> str:
            captured["code"] = code
            return "access-token"

    return _FakeProvider


def test_auth_login_no_verify_ssl_flag(cli_runner, sasvi_app, monkeypatch, _redirect_token_store):
    """``--no-verify-ssl`` must reach the provider as ``verify_ssl=False``."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )

    result = cli_runner.invoke(
        sasvi_app,
        ["auth", "login", "--no-browser", "--no-verify-ssl"],
    )
    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert captured["init"]["verify_ssl"] is False
    # The CLI also overrides prompt_for_code so the URL prints once, not twice.
    assert callable(captured["init"]["prompt_for_code"])
    # The trust decision is persisted so it travels with the cached login.
    payload = json.loads(_redirect_token_store.read_text())
    assert payload["verify_ssl"] is False


def test_auth_login_verify_ssl_env_var(cli_runner, sasvi_app, monkeypatch, _redirect_token_store):
    """``SASVI_VERIFY_SSL=false`` in the env must reach the provider."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])
    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert captured["init"]["verify_ssl"] is False


def test_auth_login_explicit_flag_overrides_env(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
):
    """``--verify-ssl`` wins over ``SASVI_VERIFY_SSL=false``."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser", "--verify-ssl"])
    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert captured["init"]["verify_ssl"] is True


def test_auth_login_tls_error_routes_to_ssl_hint(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
):
    """A TLS error from the provider must surface the SASVI_VERIFY_SSL hint, not
    the generic 'paste the full code' hint."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")

    class _TlsProvider:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def build_authorization_url(self) -> tuple[str, str]:
            return ("https://viya.example.com/oauth/authorize", "v")

        def token_state(self) -> TokenState:
            return _state()

        def authorize(self, code: str | None = None) -> str:
            raise OSError(
                "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: "
                "self-signed certificate in certificate chain"
            )

    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _TlsProvider)

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])
    assert result.exit_code == 3, (result.stdout, result.stderr)
    combined = (result.stderr or "") + (result.output or "")
    assert "SASVI_VERIFY_SSL" in combined or "--no-verify-ssl" in combined


def test_auth_login_does_not_pre_print_authorization_url(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
):
    """Regression for the duplicate-URL bug: when the prompt path does not run,
    the CLI must not print an authorization URL on its own — that URL would
    have a different PKCE challenge than the one the provider would issue."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])
    assert result.exit_code == 0, (result.stdout, result.stderr)
    # The fake provider never calls the prompt callback, so the URL must
    # not appear in stdout. (The "Opening authorization URL for ..." status
    # line is informational and OK; the verbatim challenge URL must not leak.)
    assert "code_challenge" not in result.stdout


def test_auth_login_prompt_uses_getpass(cli_runner, sasvi_app, monkeypatch, _redirect_token_store):
    """The CLI authorization-code prompt must not echo via input()."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )
    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])
    assert result.exit_code == 0, (result.stdout, result.stderr)

    def _fail_input(prompt: str = "") -> str:
        raise AssertionError("authorization code prompt must not echo via input()")

    monkeypatch.setattr("builtins.input", _fail_input)
    monkeypatch.setattr(auth_cmd.getpass, "getpass", lambda prompt: " code-42 ")
    monkeypatch.setattr(auth_cmd.sys.stdin, "isatty", lambda: True, raising=False)
    prompt_for_code = captured["init"]["prompt_for_code"]
    assert prompt_for_code("https://viya.example.com/authorize") == "code-42"


def _prompt_from_login(cli_runner, sasvi_app, monkeypatch, *flags: str):
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )
    result = cli_runner.invoke(sasvi_app, [*flags, "auth", "login", "--no-browser"])
    assert result.exit_code == 0, (result.stdout, result.stderr)
    return captured["init"]["prompt_for_code"], auth_cmd


def test_auth_login_refuses_to_prompt_without_a_terminal(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
):
    """A piped stdin made getpass echo or block; now it stops with a --code-stdin hint."""
    from sasvi.cli.errors import CLIAbort

    prompt_for_code, auth_cmd = _prompt_from_login(cli_runner, sasvi_app, monkeypatch)
    monkeypatch.setattr(auth_cmd.sys.stdin, "isatty", lambda: False, raising=False)
    monkeypatch.setattr(
        auth_cmd.getpass, "getpass", lambda prompt: pytest.fail("prompted without a terminal")
    )
    with pytest.raises(CLIAbort) as excinfo:
        prompt_for_code("https://viya.example.com/authorize?code_challenge=x")
    assert excinfo.value.exit_code == 2
    assert "--code-stdin" in (excinfo.value.hint or "")


def test_auth_login_shows_the_url_on_stderr_in_json_mode(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store, capsys
):
    """With --json the URL was never shown, so no code could be obtained."""
    prompt_for_code, auth_cmd = _prompt_from_login(cli_runner, sasvi_app, monkeypatch, "--json")
    monkeypatch.setattr(auth_cmd.sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(auth_cmd.getpass, "getpass", lambda prompt: "code-7")
    capsys.readouterr()
    assert prompt_for_code("https://viya.example.com/authorize?code_challenge=x") == "code-7"
    captured = capsys.readouterr()
    assert "code_challenge=x" in captured.err
    assert "code_challenge" not in captured.out


def test_token_store_save_logs_chmod_failures(monkeypatch, tmp_path, caplog):
    """Hardening chmod failures must leave a DEBUG trace, not vanish."""

    import logging
    import os

    from sasvi.cli import token_store

    target = tmp_path / "sasvi" / "token.json"

    def _failing_chmod(path, mode):
        raise OSError("chmod denied")

    monkeypatch.setattr(os, "chmod", _failing_chmod)
    with caplog.at_level(logging.DEBUG, logger="sasvi.cli.token_store"):
        saved = token_store.save(
            token_store.CachedToken(
                access_token="token",
                expires_at=time.time() + 3600,
                base_url="https://viya.example.com",
                client_id="sas.cli",
                obtained_at=time.time(),
            ),
            path=target,
        )

    assert saved.is_file()
    assert token_store.load(path=target) is not None
    chmod_records = [r for r in caplog.records if "chmod" in r.message]
    assert len(chmod_records) == 2  # parent dir 0700 + file 0600 fix-up


def test_auth_login_passes_a_ca_bundle_path_to_the_provider(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store, tmp_path
):
    """A CA bundle path in SASVI_VERIFY_SSL was read as plain ``true``."""

    bundle = tmp_path / "ca.pem"
    bundle.write_text("placeholder")
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    monkeypatch.setenv("SASVI_VERIFY_SSL", str(bundle))
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )

    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "login", "--no-browser"])
    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert captured["init"]["verify_ssl"] == str(bundle)
    # The cache keeps the path, so later commands trust the same CA.
    assert json.loads(_redirect_token_store.read_text())["verify_ssl"] == str(bundle)
    assert json.loads(result.stdout)["data"]["verify_ssl"] == str(bundle)


def test_auth_login_rejects_an_unparseable_verify_ssl(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
):
    """A typo used to mean ``true``; it is now a usage error, as in from_env."""

    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "flase")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])
    assert result.exit_code == 2, (result.stdout, result.stderr)
    assert "init" not in captured
    assert not _redirect_token_store.exists()


def test_login_tls_hints_offer_a_ca_bundle_before_turning_checks_off():
    """The only advice for a private-CA tenant was to disable verification."""
    from sasvi.cli.commands.auth import _login_failure_hint

    tls = OSError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed")

    default_store = _login_failure_hint(tls, verify_ssl=True)
    assert "CA bundle" in default_store
    assert default_store.index("CA bundle") < default_store.index("--no-verify-ssl")
    assert "/etc/ca.pem" in _login_failure_hint(tls, verify_ssl="/etc/ca.pem")


def test_no_login_option_takes_a_secret_on_the_command_line(cli_runner, sasvi_app) -> None:
    """--client-secret and --code put secrets on argv."""
    for option in ("--client-secret", "--code"):
        result = cli_runner.invoke(sasvi_app, ["auth", "login", option, "x"])
        assert result.exit_code == 2
        assert "No such option" in result.output or "No such option" in (result.stderr or "")


def test_the_client_secret_comes_from_the_environment(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example.com")
    monkeypatch.setenv("SASVI_LOGIN_CLIENT_SECRET", "env-secret")
    captured: dict[str, Any] = {}
    from sasvi.cli.commands import auth as auth_cmd

    monkeypatch.setattr(
        auth_cmd, "AuthorizationCodeTokenProvider", _make_provider_factory(captured)
    )
    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])

    assert result.exit_code == 0, (result.stdout, result.stderr)
    assert captured["init"]["client_secret"] == "env-secret"

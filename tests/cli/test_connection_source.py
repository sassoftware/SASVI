# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The CLI says which tenant and credential it used, and says it truthfully.

``SVIClient.from_env()`` reads only the process environment unless asked. The CLI
also reads ``./.env``, a profile and the ``sasvi auth login`` cache, and used to say
nothing about which of them picked the tenant. Run from a checkout with a ``.env``, it wrote to
that ``.env``'s tenant while the user believed it was using their login.

Three groups here: where each setting came from, ``sasvi auth status`` agreeing
with the provider ``build_client`` really builds, and the stderr line itself.
"""

from __future__ import annotations

import ast
import io
import json
import os
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from rich.console import Console

from sasvi.auth import (
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    UsernamePasswordTokenProvider,
)
from sasvi.cli import client as client_mod
from sasvi.cli import output as output_mod
from sasvi.cli import token_store
from sasvi.cli.context import CLIContext, OutputMode
from sasvi.errors import SVIConfigurationError
from sasvi.settings import read_env_file, resolve_settings
from tests.cli.conftest import CLI_TRANSPORT_TOKEN, CliTransport

CACHED_URL = "https://cached.example.com"
OTHER_URL = "https://other.example.com"
CACHED_TOKEN = "cached-token-aaaaaaaaaaaaaaaaaaaaaaa"
SECRET = "hunter2-do-not-print"


@pytest.fixture(autouse=True)
def _restore_env_after_test() -> Iterator[None]:
    """Undo the ``os.environ`` writes the bootstrap makes, which monkeypatch cannot see."""
    keys = (
        "SASVI_ACCESS_TOKEN",
        "SASVI_BASE_URL",
        "SASVI_VERIFY_SSL",
        "SASVI_USERNAME",
        "SASVI_PASSWORD",
    )
    saved = {key: os.environ.get(key) for key in keys}
    yield
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def _cache(path: Path, *, expires_in: float = 3600, base_url: str = CACHED_URL) -> None:
    now = time.time()
    token_store.save(
        token_store.CachedToken(
            access_token=CACHED_TOKEN,
            expires_at=now + expires_in,
            base_url=base_url,
            client_id="sas.cli",
            obtained_at=now,
        ),
        path,
    )


# --- where each setting came from ---------------------------------------------


def test_env_file_keys_exclude_what_the_shell_already_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_BASE_URL=https://from-file.example.com\nSASVI_USERNAME=filed\n")
    monkeypatch.setenv("SASVI_BASE_URL", "https://from-shell.example.com")

    settings = resolve_settings(env_file=env_file)

    assert settings.env_file == env_file
    assert {key for key, source in settings.sources.items() if source == "env-file"} == {
        "SASVI_USERNAME"
    }
    assert settings.get("SASVI_BASE_URL") == "https://from-shell.example.com"
    # The resolver reads the file; it never writes the environment.
    assert "SASVI_USERNAME" not in os.environ


def test_an_explicit_env_file_that_does_not_exist_is_a_usage_error(tmp_path: Path) -> None:
    """A mistyped --env-file was ignored and the command ran against another tenant."""
    with pytest.raises(SVIConfigurationError, match="prod.env"):
        resolve_settings(env_file=tmp_path / "prod.env")
    with pytest.raises(SVIConfigurationError, match="prod.env"):
        client_mod.bootstrap_environment(CLIContext(env_file=tmp_path / "prod.env"))
    # The implicit ./.env may be absent.
    assert client_mod.bootstrap_environment(CLIContext()).env_file is None


def test_a_missing_env_file_on_the_command_line_exits_2_before_anything_runs(
    cli_runner: Any, sasvi_app: Any, tmp_path: Path, cli_transport: CliTransport
) -> None:
    """The option now checks the file exists, like Click does for any path."""
    result = cli_runner.invoke(
        sasvi_app, ["--json", "--env-file", str(tmp_path / "prod.env"), "auth", "status"]
    )

    assert result.exit_code == 2, result.output
    assert "prod.env" in result.stderr
    assert result.stdout == ""
    assert cli_transport.calls == []


def test_env_file_grammar_accepts_export_and_drops_inline_comments(tmp_path: Path) -> None:
    """`export KEY=` set a variable named `export KEY`; `value # note` kept the note."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "export SASVI_BASE_URL=https://from-file.example.com # the tenant\n"
        "SASVI_USERNAME=bob # analyst\n"
        "SASVI_PASSWORD='pw # not a comment'\n"
        'SASVI_CLIENT_ID="id#1"\n'
        "SASVI_CLIENT_SECRET=s#1\n"
    )

    values = read_env_file(env_file)

    assert values == {
        "SASVI_BASE_URL": "https://from-file.example.com",
        "SASVI_USERNAME": "bob",
        "SASVI_PASSWORD": "pw # not a comment",
        "SASVI_CLIENT_ID": "id#1",
        "SASVI_CLIENT_SECRET": "s#1",
    }
    assert "export SASVI_BASE_URL" not in values


def test_bootstrap_names_the_source_of_each_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _redirect_token_store: Path
) -> None:
    _cache(_redirect_token_store, base_url=CACHED_URL)
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_USERNAME=filed\nSASVI_PASSWORD=" + SECRET + "\n")
    monkeypatch.setenv("SASVI_CLIENT_ID", "from-shell")

    settings = client_mod.bootstrap_environment(CLIContext(env_file=env_file))

    assert client_mod.source_label(settings, "SASVI_CLIENT_ID") == "environment"
    assert client_mod.source_label(settings, "SASVI_USERNAME") == f".env ({env_file})"
    assert client_mod.source_label(settings, "SASVI_BASE_URL") == "login cache"
    assert client_mod.source_label(settings, "SASVI_ACCESS_TOKEN") == "login cache"


def test_bootstrap_runs_once_per_invocation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A second read of the same ``.env`` would find every key set and claim it supplied none."""
    env_file = tmp_path / ".env"
    env_file.write_text("SASVI_BASE_URL=https://from-file.example.com\n")
    ctx = CLIContext(env_file=env_file)

    first = client_mod.bootstrap_environment(ctx)
    second = client_mod.bootstrap_environment(ctx)

    assert second is first
    assert client_mod.source_label(second, "SASVI_BASE_URL") == f".env ({env_file})"


def test_public_hooks_keep_their_return_types(_redirect_token_store: Path) -> None:
    _cache(_redirect_token_store)

    assert client_mod.maybe_inject_cached_token() is True
    assert os.environ["SASVI_ACCESS_TOKEN"] == CACHED_TOKEN


# --- `sasvi auth status` agrees with the provider build_client builds ------------

_STATIC = StaticTokenProvider
_CLIENT_CREDS = ClientCredentialsTokenProvider
_PASSWORD = UsernamePasswordTokenProvider

# (id, environment, cache origin or None, cache expires_in, expected provider, expected mode)
_SCENARIOS = [
    (
        "env-token",
        {"SASVI_BASE_URL": CACHED_URL, "SASVI_ACCESS_TOKEN": "env-token-aaaaaaaaaaaaaaaaaaaaaa"},
        None,
        3600,
        _STATIC,
        "env: SASVI_ACCESS_TOKEN",
    ),
    ("cache-only", {}, CACHED_URL, 3600, _STATIC, "cached login"),
    (
        "cache-beats-password",
        {"SASVI_BASE_URL": CACHED_URL, "SASVI_USERNAME": "u", "SASVI_PASSWORD": SECRET},
        CACHED_URL,
        3600,
        _STATIC,
        "cached login",
    ),
    (
        "other-host-skips-cache",
        {"SASVI_BASE_URL": OTHER_URL, "SASVI_USERNAME": "u", "SASVI_PASSWORD": SECRET},
        CACHED_URL,
        3600,
        _PASSWORD,
        "env: SASVI_USERNAME + SASVI_PASSWORD",
    ),
    (
        "expired-cache-falls-through",
        {"SASVI_BASE_URL": CACHED_URL, "SASVI_CLIENT_ID": "c", "SASVI_CLIENT_SECRET": SECRET},
        CACHED_URL,
        -60,
        _CLIENT_CREDS,
        "env: SASVI_CLIENT_ID + SASVI_CLIENT_SECRET",
    ),
    (
        "client-credentials-before-password",
        {
            "SASVI_BASE_URL": CACHED_URL,
            "SASVI_CLIENT_ID": "c",
            "SASVI_CLIENT_SECRET": SECRET,
            "SASVI_USERNAME": "u",
            "SASVI_PASSWORD": SECRET,
        },
        None,
        3600,
        _CLIENT_CREDS,
        "env: SASVI_CLIENT_ID + SASVI_CLIENT_SECRET",
    ),
]


@pytest.mark.parametrize(
    ("env", "cache_origin", "expires_in", "provider", "mode"),
    [scenario[1:] for scenario in _SCENARIOS],
    ids=[scenario[0] for scenario in _SCENARIOS],
)
def test_status_mode_matches_the_provider_build_client_builds(
    cli_runner: Any,
    sasvi_app: Any,
    monkeypatch: pytest.MonkeyPatch,
    _redirect_token_store: Path,
    env: dict[str, str],
    cache_origin: str | None,
    expires_in: float,
    provider: type,
    mode: str,
) -> None:
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    if cache_origin is not None:
        _cache(_redirect_token_store, base_url=cache_origin, expires_in=expires_in)

    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])
    assert result.exit_code == 0, result.output
    reported = json.loads(result.stdout)["data"]["effective_mode"]

    with client_mod.build_client(ctx=CLIContext(), announce=False) as client:
        built = type(client.auth)

    assert built is provider
    assert reported == mode


def test_status_reports_where_the_base_url_came_from(
    cli_runner: Any, sasvi_app: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".env").write_text("SASVI_BASE_URL=https://from-file.example.com\n")

    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])

    payload = json.loads(result.stdout)["data"]
    assert payload["env_file"] == str(tmp_path / ".env")
    assert payload["base_url_source"] == f".env ({tmp_path / '.env'})"


def test_status_says_when_the_cache_is_skipped(
    cli_runner: Any, sasvi_app: Any, monkeypatch: pytest.MonkeyPatch, _redirect_token_store: Path
) -> None:
    _cache(_redirect_token_store)
    monkeypatch.setenv("SASVI_BASE_URL", OTHER_URL)

    payload = json.loads(cli_runner.invoke(sasvi_app, ["--json", "auth", "status"]).stdout)["data"]

    assert payload["effective_mode"] == "unconfigured"
    assert "another host" in payload["cache_note"]


def test_a_finite_but_huge_expiry_is_unusable(
    cli_runner: Any, sasvi_app: Any, _redirect_token_store: Path
) -> None:
    """`expires_at: 1e300` passed the finite check, never expired, and crashed status."""
    _redirect_token_store.parent.mkdir(parents=True, exist_ok=True)
    _redirect_token_store.write_text(
        json.dumps({
            "access_token": CACHED_TOKEN,
            "expires_at": 1e300,
            "base_url": CACHED_URL,
            "client_id": "sas.cli",
            "obtained_at": time.time(),
        })
    )

    assert token_store.load(_redirect_token_store) is None
    decision = resolve_settings(use_login_cache=True).login_cache
    assert decision.reason == "unreadable"
    result = cli_runner.invoke(sasvi_app, ["--json", "auth", "status"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["effective_mode"] == "unconfigured"
    assert "unreadable" in payload["cache_note"]


@pytest.mark.parametrize(
    "content", ["{not json", "[]", '{"access_token": "x"}'], ids=["text", "list", "fields"]
)
def test_a_corrupt_cache_warns_and_is_reported(
    cli_runner: Any,
    sasvi_app: Any,
    _redirect_token_store: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    content: str,
) -> None:
    """A corrupt cache was "no cache": no log line, no note, and the login hint."""
    import logging

    _redirect_token_store.parent.mkdir(parents=True, exist_ok=True)
    _redirect_token_store.write_text(content)

    with caplog.at_level(logging.WARNING, logger="sasvi.cli.token_store"):
        assert token_store.load(_redirect_token_store) is None
    warnings = [
        r for r in caplog.records if r.levelno == logging.WARNING and "unreadable" in r.message
    ]
    assert len(warnings) == 1
    assert str(_redirect_token_store) in warnings[0].getMessage()
    assert CACHED_TOKEN not in warnings[0].getMessage()

    decision = resolve_settings(use_login_cache=True).login_cache
    assert decision.reason == "unreadable"
    assert "unreadable" in (client_mod.cache_note(decision) or "")
    payload = json.loads(cli_runner.invoke(sasvi_app, ["--json", "auth", "status"]).stdout)["data"]
    assert payload["cached_token"] is None
    assert "unreadable" in payload["cache_note"]

    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "env-token-" + "x" * 30)
    monkeypatch.delenv("SASVI_ACCESS_TOKEN")
    monkeypatch.setenv("SASVI_USERNAME", "u")
    monkeypatch.setenv("SASVI_PASSWORD", "p")
    assert "login cache unreadable" in _line(monkeypatch)


def test_an_absent_cache_is_still_no_cache(_redirect_token_store: Path) -> None:
    decision = resolve_settings(use_login_cache=True).login_cache

    assert decision.reason == "no-cache"
    assert client_mod.cache_note(decision) is None


# --- the stderr line -----------------------------------------------------------


def _capture_stderr(monkeypatch: pytest.MonkeyPatch) -> io.StringIO:
    buffer = io.StringIO()
    monkeypatch.setattr(
        output_mod, "stderr", lambda: Console(file=buffer, width=400, force_terminal=False)
    )
    return buffer


def _line(monkeypatch: pytest.MonkeyPatch, ctx: CLIContext | None = None) -> str:
    buffer = _capture_stderr(monkeypatch)
    with client_mod.build_client(ctx=ctx or CLIContext()):
        pass
    return buffer.getvalue()


def test_line_names_the_environment_token_and_never_its_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CACHED_TOKEN)

    line = _line(monkeypatch)

    assert f"sasvi: {CACHED_URL}" in line
    assert "auth: SASVI_ACCESS_TOKEN from environment" in line
    assert "base URL from: environment" in line
    assert CACHED_TOKEN not in line


def test_line_names_the_env_file_that_picked_the_tenant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"SASVI_BASE_URL={OTHER_URL}\nSASVI_USERNAME=filed\nSASVI_PASSWORD={SECRET}\n"
    )

    line = _line(monkeypatch)

    assert f"sasvi: {OTHER_URL}" in line
    assert f"base URL from: .env ({env_file})" in line
    assert f"SASVI_USERNAME/SASVI_PASSWORD from .env ({env_file})" in line
    assert SECRET not in line


def test_line_names_the_login_cache(
    monkeypatch: pytest.MonkeyPatch, _redirect_token_store: Path
) -> None:
    _cache(_redirect_token_store)

    line = _line(monkeypatch)

    assert "auth: login cache (sasvi auth login)" in line
    assert "base URL from: login cache" in line
    assert CACHED_TOKEN not in line


def test_line_says_when_the_cache_was_skipped_for_another_host(
    monkeypatch: pytest.MonkeyPatch, _redirect_token_store: Path
) -> None:
    _cache(_redirect_token_store)
    monkeypatch.setenv("SASVI_BASE_URL", OTHER_URL)
    monkeypatch.setenv("SASVI_USERNAME", "u")
    monkeypatch.setenv("SASVI_PASSWORD", SECRET)

    line = _line(monkeypatch)

    assert "SASVI_USERNAME/SASVI_PASSWORD from environment" in line
    assert "login cache skipped: it was issued for another host" in line


def test_line_says_when_the_cache_expired(
    monkeypatch: pytest.MonkeyPatch, _redirect_token_store: Path
) -> None:
    _cache(_redirect_token_store, expires_in=-60)
    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_CLIENT_ID", "c")
    monkeypatch.setenv("SASVI_CLIENT_SECRET", SECRET)

    line = _line(monkeypatch)

    assert "login cache expired" in line
    assert SECRET not in line


def test_line_warns_when_tls_verification_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CACHED_TOKEN)
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")

    assert "TLS verification OFF" in _line(monkeypatch)


def test_line_is_printed_once_per_invocation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CACHED_TOKEN)
    buffer = _capture_stderr(monkeypatch)
    ctx = CLIContext()

    for _ in range(3):
        with client_mod.build_client(ctx=ctx):
            pass

    assert buffer.getvalue().count("sasvi: ") == 1


@pytest.mark.parametrize("mode", [OutputMode.JSON, OutputMode.QUIET])
def test_line_is_silent_under_json_and_quiet(
    monkeypatch: pytest.MonkeyPatch, mode: OutputMode
) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CACHED_TOKEN)

    assert _line(monkeypatch, CLIContext(output_mode=mode)) == ""


@pytest.mark.parametrize("mode", [OutputMode.JSON, OutputMode.QUIET])
def test_tls_off_is_announced_under_json_and_quiet(
    monkeypatch: pytest.MonkeyPatch, mode: OutputMode
) -> None:
    """SASVI_VERIFY_SSL=false was announced only in human mode."""
    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CACHED_TOKEN)
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")

    line = _line(monkeypatch, CLIContext(output_mode=mode))

    assert "warning: TLS verification OFF" in line
    assert CACHED_TOKEN not in line


def test_a_command_prints_the_line_on_stderr_and_keeps_stdout_clean(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.route("GET", "/identities/users/@currentUser", json={"id": "me", "name": "Me"})

    human = cli_runner.invoke(sasvi_app, ["whoami"])
    machine = cli_runner.invoke(sasvi_app, ["--json", "whoami"])

    assert human.exit_code == 0, human.output
    assert "sasvi: https://viya.example.test" in human.stderr
    assert "sasvi: " not in human.stdout
    assert CLI_TRANSPORT_TOKEN not in human.stderr + human.stdout
    assert machine.exit_code == 0, machine.output
    assert json.loads(machine.stdout)["data"] == {"id": "me", "name": "Me"}
    assert "sasvi: " not in machine.stderr


# --- every command passes its context -----------------------------------------


def test_every_command_passes_ctx_to_build_client() -> None:
    """Without ``ctx`` a command builds a client and the user is never told which tenant."""
    commands = Path(client_mod.__file__).parent / "commands"
    seen = 0
    missing: list[str] = []
    for path in sorted(commands.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
            if name != "build_client":
                continue
            seen += 1
            if "ctx" not in {keyword.arg for keyword in node.keywords}:
                missing.append(f"{path.name}:{node.lineno}")
    assert seen >= 40, "the scan found too few build_client calls to be checking anything"
    assert not missing, f"build_client called without ctx=: {missing}"


def test_line_names_a_ca_bundle_instead_of_saying_tls_is_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Any value but ``True`` printed "TLS verification OFF"."""
    import certifi

    monkeypatch.setenv("SASVI_BASE_URL", CACHED_URL)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", CACHED_TOKEN)
    monkeypatch.setenv("SASVI_VERIFY_SSL", certifi.where())

    line = _line(monkeypatch)

    assert "TLS verification OFF" not in line
    assert f"TLS CA bundle: {certifi.where()}" in line

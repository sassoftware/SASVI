# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The CLI reads SDK state through public names only.

`sasvi auth login` read `provider._expires_at` and
`provider._refresh_token` with `getattr` defaults. `_expires_at` is a monotonic
clock value, and the default fell back to 3570 seconds, so a rename in the SDK
would have produced a wrong expiry instead of an error. The CLI also imported
`sasvi._runtime._has_tls_cause`, `sasvi._generated._manifest` and
`sasvi.workflows.service.WorkflowListFilter`.
"""

from __future__ import annotations

import ast
import json
import ssl
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx2
import pytest

from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    TokenState,
    UsernamePasswordTokenProvider,
)
from sasvi.errors import TLSError, is_tls_failure

_BASE_URL = "https://viya.example.com"
_FAKE_ACCESS = "FAKE-ACCESS-aaaaaaaaaaaaaaaaaaaaaaaa"
_FAKE_REFRESH = "FAKE-REFRESH-bbbbbbbbbbbbbbbbbbbbbbbb"
_CLI_ROOT = Path(__file__).resolve().parents[2] / "src" / "sasvi" / "cli"


def _token_endpoint(*, with_refresh: bool) -> httpx2.MockTransport:
    def _handler(_request: httpx2.Request) -> httpx2.Response:
        body: dict[str, Any] = {
            "access_token": _FAKE_ACCESS,
            "token_type": "bearer",
            "expires_in": 1800,
        }
        if with_refresh:
            body["refresh_token"] = _FAKE_REFRESH
        return httpx2.Response(200, json=body)

    return httpx2.MockTransport(_handler)


def _provider(kind: str, *, with_refresh: bool) -> Any:
    args = {"transport": _token_endpoint(with_refresh=with_refresh)}
    if kind == "authorization-code":
        provider = AuthorizationCodeTokenProvider(
            base_url=_BASE_URL, open_browser=False, sync_httpx_args=args
        )
        provider.authorize(code="the-code")
        return provider
    if kind == "password":
        provider = UsernamePasswordTokenProvider(
            username="user", password="FAKE-PASSWORD", base_url=_BASE_URL, sync_httpx_args=args
        )
    else:
        provider = ClientCredentialsTokenProvider(
            client_id="id", client_secret="FAKE-SECRET", base_url=_BASE_URL, sync_httpx_args=args
        )
    provider.get_token()
    return provider


@pytest.mark.parametrize("kind", ["authorization-code", "password", "client-credentials"])
def test_token_state_gives_the_absolute_expiry(kind: str) -> None:
    before = datetime.now(timezone.utc)
    state = _provider(kind, with_refresh=True).token_state()
    after = datetime.now(timezone.utc)

    assert isinstance(state, TokenState)
    assert state.expires_at is not None
    assert state.expires_at.tzinfo == timezone.utc
    # expires_in is 1800 s and the provider's skew is 30 s.
    assert before + timedelta(seconds=1769) <= state.expires_at <= after + timedelta(seconds=1801)
    assert state.has_refresh_token is (kind != "client-credentials")


@pytest.mark.parametrize("kind", ["authorization-code", "password"])
def test_token_state_reports_a_missing_refresh_token(kind: str) -> None:
    assert _provider(kind, with_refresh=False).token_state().has_refresh_token is False


def test_token_state_before_any_token_has_no_expiry() -> None:
    provider = ClientCredentialsTokenProvider(
        client_id="id", client_secret="FAKE-SECRET", base_url=_BASE_URL
    )

    assert provider.token_state() == TokenState(expires_at=None, has_refresh_token=False)


def test_token_state_carries_no_token_value() -> None:
    state = _provider("authorization-code", with_refresh=True).token_state()

    assert _FAKE_ACCESS not in repr(state)
    assert _FAKE_REFRESH not in repr(state)
    with pytest.raises(AttributeError):
        state.has_refresh_token = False  # type: ignore[misc]


def test_login_stores_the_expiry_the_provider_reports(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
) -> None:
    from sasvi.cli.commands import auth as auth_cmd

    expires_at = datetime(2031, 5, 6, 7, 8, 9, tzinfo=timezone.utc)

    class _FakeProvider:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def authorize(self, code: str | None = None) -> str:
            return _FAKE_ACCESS

        def token_state(self) -> TokenState:
            return TokenState(expires_at=expires_at, has_refresh_token=True)

    monkeypatch.setenv("SASVI_BASE_URL", _BASE_URL)
    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _FakeProvider)

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])

    assert result.exit_code == 0, (result.stdout, result.stderr)
    stored = json.loads(_redirect_token_store.read_text(encoding="utf-8"))
    assert stored["expires_at"] == expires_at.timestamp()


def test_login_fails_when_the_provider_reports_no_expiry(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
) -> None:
    from sasvi.cli.commands import auth as auth_cmd

    class _FakeProvider:
        def __init__(self, **_kwargs: Any) -> None:
            pass

        def authorize(self, code: str | None = None) -> str:
            return _FAKE_ACCESS

        def token_state(self) -> TokenState:
            return TokenState(expires_at=None, has_refresh_token=False)

    monkeypatch.setenv("SASVI_BASE_URL", _BASE_URL)
    monkeypatch.setattr(auth_cmd, "AuthorizationCodeTokenProvider", _FakeProvider)

    result = cli_runner.invoke(sasvi_app, ["auth", "login", "--no-browser"])

    assert result.exit_code != 0
    assert not _redirect_token_store.exists()
    assert _FAKE_ACCESS not in (result.stdout + (result.stderr or ""))


def _chained(inner: BaseException) -> BaseException:
    try:
        try:
            raise inner
        except BaseException:
            raise httpx2.ConnectError("connect failed")  # noqa: B904 - implicit chaining is the case
    except httpx2.ConnectError as outer:
        return outer


def test_is_tls_failure_walks_the_chain() -> None:
    assert is_tls_failure(TLSError("certificate verify failed"))
    assert is_tls_failure(ssl.SSLCertVerificationError("self-signed"))
    assert is_tls_failure(_chained(ssl.SSLError("handshake")))
    assert is_tls_failure(_chained(TLSError("wrapped")))
    assert not is_tls_failure(_chained(OSError("refused")))
    assert not is_tls_failure(ValueError("ssl is only a word here"))


def test_is_tls_failure_stops_on_a_cycle() -> None:
    first, second = OSError("a"), OSError("b")
    first.__context__, second.__context__ = second, first

    assert is_tls_failure(first) is False


def test_generator_version_and_list_filter_are_public() -> None:
    import sasvi
    from sasvi._generated import _manifest
    from sasvi.workflows import WorkflowListFilter
    from sasvi.workflows.service import WorkflowListFilter as from_service

    assert sasvi.generator_version() == _manifest.GENERATOR_VERSION
    assert WorkflowListFilter is from_service
    assert sasvi.WorkflowListFilter is from_service


def test_the_cli_imports_no_private_sdk_name() -> None:
    offenders: list[str] = []
    for path in sorted(_CLI_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                parts = node.module.split(".")
                names = [alias.name for alias in node.names]
                if parts[0] != "sasvi" or parts[:2] == ["sasvi", "cli"]:
                    continue
                private = [p for p in parts[1:] if p.startswith("_")] + [
                    n for n in names if n.startswith("_") and not n.startswith("__")
                ]
                if private or parts[-1] == "service":
                    offenders.append(f"{path.relative_to(_CLI_ROOT)}: from {node.module}")
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and str(node.args[1].value).startswith("_")
                and not str(node.args[1].value).startswith("__")
            ):
                offenders.append(f"{path.relative_to(_CLI_ROOT)}: getattr {node.args[1].value}")

    assert offenders == []

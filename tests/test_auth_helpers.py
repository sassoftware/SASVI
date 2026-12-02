# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import base64
import hashlib
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    UsernamePasswordTokenProvider,
    _basic_authorization_header,
    _default_authorization_prompt,
    _post_token_request,
    _post_token_request_async,
    _provider_dict,
    _RefreshTokenBody,
    _saslogon_service_url,
    _store_token_from_generated_response,
)
from sasvi.errors import AuthConfigurationError


class _DictResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def to_dict(self) -> dict[str, Any]:
        return dict(self._payload)


@dataclass
class _SerializableProvider:
    token: str
    scopes: tuple[str, ...]
    metadata: Mapping[str, str]
    callback: Any = staticmethod(lambda: None)
    _secret: str = "hidden"


def test_auth_helper_functions_cover_saslogon_resolution_and_generated_response_paths(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (
        _saslogon_service_url(
            base_url=None,
            authorize_url="https://viya.example.test/SASLogon/oauth/authorize",
        )
        == "https://viya.example.test/SASLogon"
    )
    assert (
        _saslogon_service_url(
            base_url=None,
            token_url="https://viya.example.test/custom/token",
        )
        == "https://viya.example.test/custom"
    )
    assert (
        _saslogon_service_url(
            base_url="https://viya.example.test/",
            authorize_url="/relative",
        )
        == "https://viya.example.test/SASLogon"
    )
    with pytest.raises(ValueError, match="base_url or explicit SASLogon URLs"):
        _saslogon_service_url(base_url=None, authorize_url="/relative", token_url=None)

    assert _basic_authorization_header("client", "secret") == "Basic Y2xpZW50OnNlY3JldA=="
    assert _basic_authorization_header("client", None) == "Basic Y2xpZW50Og=="

    seen: list[Mapping[str, Any]] = []

    def _store(payload: Mapping[str, Any]) -> str:
        seen.append(payload)
        return str(payload["access_token"])

    assert (
        _store_token_from_generated_response(
            _store,
            _DictResponse({"access_token": "token-1"}),
        )
        == "token-1"
    )
    assert _store_token_from_generated_response(_store, {"access_token": "token-2"}) == "token-2"
    assert [payload["access_token"] for payload in seen] == ["token-1", "token-2"]

    with pytest.raises(ValueError, match="Token response was empty"):
        _store_token_from_generated_response(_store, None)
    with pytest.raises(ValueError, match="Unexpected token response type"):
        _store_token_from_generated_response(_store, object())

    # The prompt reads the code via getpass so it never echoes into
    # terminal scrollback; input() must not be touched at all.
    def _fail_input(prompt: str = "") -> str:
        raise AssertionError("authorization code prompt must not echo via input()")

    monkeypatch.setattr("builtins.input", _fail_input)
    monkeypatch.setattr("getpass.getpass", lambda prompt: " auth-code ")
    # The default prompt now refuses to run in a non-TTY context, so
    # mark stdin as a TTY for this unit test path.
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    assert _default_authorization_prompt("https://viya.example.test/auth") == "auth-code"
    captured = capsys.readouterr()
    assert "Open this URL in a browser" in captured.out
    assert "https://viya.example.test/auth" in captured.out


class StdinNotImplementedError(Exception):
    """Stands in for IPython's exception, which the prompt matches by name."""


class _FakeKernel:
    """Forwards ``getpass`` the way ipykernel does while a cell runs."""

    def __init__(self, *, allow_stdin: bool = True, reply: str = "") -> None:
        self.allow_stdin = allow_stdin
        self.reply = reply
        self.prompts: list[str] = []

    def getpass(self, prompt: str = "") -> str:
        if not self.allow_stdin:
            raise StdinNotImplementedError("frontend does not support input requests")
        self.prompts.append(prompt)
        return self.reply

    def start_cell(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # ipykernel's _forward_input: getpass.getpass becomes the kernel's method.
        monkeypatch.setattr("getpass.getpass", self.getpass)


def _host_getpass(prompt: str = "") -> str:
    raise AssertionError("the prompt must not read the host's standard input")


def _install_fake_ipython(monkeypatch: pytest.MonkeyPatch, *, kernel: object | None) -> None:
    """Put a shell with ``kernel`` in place, outside any cell and without a terminal."""
    shell = type("Shell", (), {"kernel": kernel})()
    fake = type(sys)("IPython")
    fake.get_ipython = lambda: shell  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "IPython", fake)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr("getpass.getpass", _host_getpass)


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def test_default_prompt_refuses_without_terminal_or_kernel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A headless process must fail fast instead of blocking on stdin.
    monkeypatch.setitem(sys.modules, "IPython", None)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr("getpass.getpass", _host_getpass)
    with pytest.raises(AuthConfigurationError, match="interactive terminal or a running Jupyter"):
        _default_authorization_prompt("https://viya.example.test/auth")


def test_default_prompt_refuses_in_plain_ipython_terminal_without_tty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A terminal IPython shell has no kernel; only the TTY check applies.
    _install_fake_ipython(monkeypatch, kernel=None)
    with pytest.raises(AuthConfigurationError, match="interactive terminal or a running Jupyter"):
        _default_authorization_prompt("https://viya.example.test/auth")


def test_default_prompt_reads_code_through_jupyter_kernel(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # ipykernel's stdin is no TTY, but a running cell forwards getpass to the notebook.
    kernel = _FakeKernel(reply=" kernel-code ")
    _install_fake_ipython(monkeypatch, kernel=kernel)
    kernel.start_cell(monkeypatch)

    assert _default_authorization_prompt("https://viya.example.test/auth") == "kernel-code"
    assert kernel.prompts == ["Authorization code: "]
    assert "https://viya.example.test/auth" in capsys.readouterr().out


def test_default_prompt_refuses_in_kernel_once_the_cell_has_ended(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # F-571: after a cell ends the kernel is still there, but getpass is the
    # standard-library function again and would read the kernel host's stdin.
    _install_fake_ipython(monkeypatch, kernel=_FakeKernel())

    with pytest.raises(AuthConfigurationError, match="sign in from a cell"):
        _default_authorization_prompt("https://viya.example.test/auth")
    assert capsys.readouterr().out == ""


def test_background_token_request_after_the_cell_fails_fast_sync_and_async(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # F-571: a thread or task that outlives its cell asks for a token through
    # the provider; both entry points must raise without touching stdin.
    _install_fake_ipython(monkeypatch, kernel=_FakeKernel())
    provider = AuthorizationCodeTokenProvider(base_url="https://viya.example.test")

    with pytest.raises(AuthConfigurationError, match="running Jupyter notebook cell"):
        provider.get_token()
    with pytest.raises(AuthConfigurationError, match="running Jupyter notebook cell"):
        asyncio.run(provider.get_token_async())


def test_default_prompt_explains_kernel_without_stdin(monkeypatch: pytest.MonkeyPatch) -> None:
    # nbconvert/papermill kernels cannot answer input requests.
    kernel = _FakeKernel(allow_stdin=False)
    _install_fake_ipython(monkeypatch, kernel=kernel)
    kernel.start_cell(monkeypatch)

    with pytest.raises(AuthConfigurationError, match="cannot answer input requests") as info:
        _default_authorization_prompt("https://viya.example.test/auth")
    assert isinstance(info.value.__cause__, StdinNotImplementedError)
    assert "svi.auth.authorize(code=...)" in str(info.value)


def test_default_prompt_keeps_other_kernel_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Interrupted(_FakeKernel):
        def getpass(self, prompt: str = "") -> str:
            raise RuntimeError("stdin channel closed")

    kernel = _Interrupted()
    _install_fake_ipython(monkeypatch, kernel=kernel)
    kernel.start_cell(monkeypatch)

    with pytest.raises(RuntimeError, match="stdin channel closed"):
        _default_authorization_prompt("https://viya.example.test/auth")


def test_default_prompt_treats_broken_ipython_as_no_kernel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = type(sys)("IPython")

    def _boom() -> object:
        raise RuntimeError("broken install")

    fake.get_ipython = _boom  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "IPython", fake)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr("getpass.getpass", _host_getpass)
    with pytest.raises(AuthConfigurationError, match="interactive terminal or a running Jupyter"):
        _default_authorization_prompt("https://viya.example.test/auth")


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_login_resumes_on_the_provider_the_client_holds(
    use_async: bool, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The client copies the provider to give it the base URL. The copy printed
    # the URL, so only the copy holds the PKCE verifier that goes with it.
    base = "https://viya.example.test"
    verifiers: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/oauth/token"):
            form = parse_qs(request.content.decode())
            assert form["code"] == ["pasted-code"]
            verifiers.append(form["code_verifier"][0])
            return httpx2.Response(200, json={"access_token": "A", "expires_in": 3600})
        return httpx2.Response(200, json={})

    transport = httpx2.MockTransport(handler)
    kernel = _FakeKernel(allow_stdin=False)
    _install_fake_ipython(monkeypatch, kernel=kernel)
    kernel.start_cell(monkeypatch)
    provider = AuthorizationCodeTokenProvider()
    config = SVIConfig(
        base_url=base,
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    with SVIClient(config=config, auth=provider) as svi:
        assert isinstance(svi.auth, AuthorizationCodeTokenProvider)
        assert svi.auth is not provider
        with pytest.raises(AuthConfigurationError, match="cannot answer input requests"):
            if use_async:
                asyncio.run(svi.custom.get_async("/x"))
            else:
                svi.custom.get("/x")
        printed = next(
            line for line in capsys.readouterr().out.splitlines() if line.startswith(base)
        )
        challenge = parse_qs(urlparse(printed).query)["code_challenge"][0]

        assert svi.auth.authorize(code="pasted-code") == "A"
        assert svi.custom.get("/x").status_code == 200

    assert [_challenge(verifier) for verifier in verifiers] == [challenge]
    # The provider the caller constructed never started that login.
    assert provider._pending_code_verifier is None


def test_provider_dict_serializes_public_dataclass_fields_only() -> None:
    provider = _SerializableProvider(
        token="token-1",
        scopes=("openid", "profile"),
        metadata={"region": "us", "authorization": "Bearer raw"},
    )

    assert _provider_dict(provider) == {
        "token": "<redacted>",
        "scopes": ["openid", "profile"],
        "metadata": {"region": "us", "authorization": "<redacted>"},
    }
    assert StaticTokenProvider("token-2").to_dict() == {"token": "<redacted>"}

    with pytest.raises(TypeError, match="dataclass"):
        _provider_dict(object())


def test_auth_providers_cover_cached_helper_and_validation_branches() -> None:
    client_credentials = ClientCredentialsTokenProvider(
        client_id="client-id",
        client_secret="secret",
        scopes=("openid", "profile"),
    )
    assert client_credentials._token_request_data() == {
        "grant_type": "client_credentials",
        "scope": "openid profile",
    }
    with pytest.raises(AuthConfigurationError, match="access_token"):
        client_credentials._store_token({})
    assert client_credentials._store_token({"access_token": "cached", "expires_in": 60}) == "cached"
    assert client_credentials.get_token() == "cached"
    assert asyncio.run(client_credentials.get_token_async()) == "cached"
    client_credentials.invalidate()
    assert client_credentials._cached_token is None
    assert client_credentials._expires_at == 0.0

    password_provider = UsernamePasswordTokenProvider(
        username="user",
        password="pass",
        client_id="client-id",
        scopes=("scope-a",),
    )
    assert password_provider._grant_request_data() == {
        "grant_type": "password",
        "username": "user",
        "password": "pass",
        "scope": "scope-a",
    }
    with pytest.raises(ValueError, match="No refresh token"):
        password_provider._refresh_request_data()
    with pytest.raises(AuthConfigurationError, match="access_token"):
        password_provider._store_token({})
    assert (
        password_provider._store_token({
            "access_token": "password-token",
            "refresh_token": "refresh-token",
            "expires_in": 60,
        })
        == "password-token"
    )
    assert password_provider._refresh_request_data() == {
        "grant_type": "refresh_token",
        "refresh_token": "refresh-token",
        "scope": "scope-a",
    }
    assert password_provider.get_token() == "password-token"
    assert asyncio.run(password_provider.get_token_async()) == "password-token"
    password_provider.invalidate()
    assert password_provider._cached_token is None
    assert password_provider._refresh_token is None


def test_authorization_code_provider_helper_methods_cover_pending_url_and_error_paths() -> None:
    provider = AuthorizationCodeTokenProvider(
        client_id="client-id",
        client_secret=None,
        base_url="https://viya.example.test/",
        scopes=("openid", "profile"),
        open_browser=False,
        prompt_for_code=lambda url: "ignored",
    )

    authorization_url, code_verifier = provider.build_authorization_url()
    assert authorization_url.startswith("https://viya.example.test/SASLogon/oauth/authorize?")
    assert "client_id=client-id" in authorization_url
    assert "scope=openid+profile" in authorization_url
    assert code_verifier

    pending_url, pending_verifier = provider._pending_authorization()
    same_url, same_verifier = provider._pending_authorization()
    assert (pending_url, pending_verifier) == (same_url, same_verifier)

    state = parse_qs(urlparse(pending_url).query)["state"][0]
    callback_url = f" https://viya.example.test/callback?code=abc&state={state} "
    assert provider._normalize_authorization_code(callback_url) == "abc"
    assert provider._normalize_authorization_code("   ") == ""
    assert provider._normalize_authorization_code("plain-code") == "plain-code"

    with pytest.raises(ValueError, match="Authorization code is required"):
        provider.authorize(code="   ")
    with pytest.raises(ValueError, match="No refresh token"):
        provider._refresh()

    provider._cached_token = "token"
    provider._refresh_token = "refresh"
    provider.invalidate()
    assert provider._cached_token is None
    assert provider._refresh_token is None
    assert provider._pending_authorization_url is None
    assert provider._pending_code_verifier is None

    explicit = AuthorizationCodeTokenProvider(
        client_id="client-id",
        authorize_url="https://auth.example.test/custom/authorize",
    )
    assert explicit._resolved_authorize_url() == "https://auth.example.test/custom/authorize"

    with pytest.raises(ValueError, match="base_url or authorize_url"):
        AuthorizationCodeTokenProvider(client_id="client-id")._resolved_authorize_url()

    with pytest.raises(AuthConfigurationError, match="access_token"):
        provider._store_token({})


def test_async_lock_map_is_per_loop_and_garbage_collected(monkeypatch) -> None:
    """Per-loop async locks must not accumulate across event loops."""

    import gc

    from sasvi import auth as auth_module

    async def fake_post_token_request_async(**kwargs: Any) -> dict[str, Any]:
        return {"access_token": "fresh-token", "expires_in": 3600}

    monkeypatch.setattr(auth_module, "_post_token_request_async", fake_post_token_request_async)

    provider = ClientCredentialsTokenProvider(client_id="client-id", client_secret="secret")
    provider._saslogon_client = object()  # never build a real SASLogon client

    for _ in range(3):
        provider.invalidate()  # force the refresh (locked) path on each loop
        assert asyncio.run(provider.get_token_async()) == "fresh-token"

    gc.collect()
    # Each asyncio.run() used a fresh, now-closed loop; weak keying means the
    # dead loops' entries are collected instead of accumulating forever.
    assert len(provider._async_locks) == 0


def test_async_lock_map_garbage_collected_for_to_thread_providers(monkeypatch) -> None:
    """Same weak-keyed lock map for the asyncio.to_thread providers."""

    import gc

    from sasvi import auth as auth_module

    def fake_post_token_request(**kwargs: Any) -> dict[str, Any]:
        return {"access_token": "fresh-token", "expires_in": 3600}

    monkeypatch.setattr(auth_module, "_post_token_request", fake_post_token_request)

    provider = UsernamePasswordTokenProvider(username="user", password="pass")
    provider._saslogon_client = object()

    for _ in range(2):
        provider.invalidate()
        assert asyncio.run(provider.get_token_async()) == "fresh-token"

    gc.collect()
    assert len(provider._async_locks) == 0


def test_bearer_auth_does_not_claim_response_body_buffering() -> None:
    """BearerTokenAuth overrides the auth flows directly, so the
    inherited httpx2 flags must stay at their (inert) base-class defaults."""

    from sasvi.auth import BearerTokenAuth

    assert "requires_response_body" not in BearerTokenAuth.__dict__
    assert "requires_request_body" not in BearerTokenAuth.__dict__
    adapter = BearerTokenAuth(StaticTokenProvider("token"))
    assert adapter.requires_response_body is False
    assert adapter.requires_request_body is False


class _FakeSyncSasLogonClient:
    def __init__(self, handler: Any) -> None:
        self._client = httpx2.Client(
            base_url="https://viya.example.test/SASLogon",
            transport=httpx2.MockTransport(handler),
        )

    def get_httpx_client(self) -> httpx2.Client:
        return self._client


class _FakeAsyncSasLogonClient:
    def __init__(self, handler: Any) -> None:
        self._client = httpx2.AsyncClient(
            base_url="https://viya.example.test/SASLogon",
            transport=httpx2.MockTransport(handler),
        )

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return self._client


def test_post_token_request_raises_typed_error_on_non_2xx_without_leaking_token() -> None:
    """A non-2xx token POST raises AuthConfigurationError redacted to the
    status only. The SAS Logon error body can echo the submitted grant or a
    freshly minted token, so none of it may reach the exception message."""

    leaky_body = {
        "error": "invalid_grant",
        "access_token": "leaked-token-value",
        "refresh_token": "leaked-refresh-value",
    }

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json=leaky_body)

    body = _RefreshTokenBody(refresh_token="super-secret-refresh")

    with pytest.raises(AuthConfigurationError) as excinfo:
        _post_token_request(
            client=_FakeSyncSasLogonClient(handler),
            body=body,
            authorization="Basic redacted",
        )

    err = excinfo.value
    assert err.status_code == 401
    rendered = f"{err} {err.remediation}"
    assert "leaked-token-value" not in rendered
    assert "leaked-refresh-value" not in rendered
    assert "super-secret-refresh" not in rendered
    assert "invalid_grant" not in rendered


def test_post_token_request_async_raises_typed_error_on_non_2xx() -> None:
    """The async token POST mirrors the sync redaction contract."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"access_token": "leaked-token-value"})

    async def run() -> AuthConfigurationError:
        with pytest.raises(AuthConfigurationError) as excinfo:
            await _post_token_request_async(
                client=_FakeAsyncSasLogonClient(handler),
                body=_RefreshTokenBody(refresh_token="secret-refresh"),
                authorization="Basic redacted",
            )
        return excinfo.value

    err = asyncio.run(run())
    assert err.status_code == 500
    assert "leaked-token-value" not in str(err)


def test_post_token_request_raises_typed_error_on_non_dict_payload() -> None:
    """A 2xx response with a non-object body is a configuration error, not a
    raw ValueError leaking to the caller."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json=["not", "an", "object"])

    with pytest.raises(AuthConfigurationError, match="unexpected token response"):
        _post_token_request(
            client=_FakeSyncSasLogonClient(handler),
            body=_RefreshTokenBody(refresh_token="secret-refresh"),
            authorization="Basic redacted",
        )

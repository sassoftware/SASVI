# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Fixes for the report-only findings of the 2026-10-20 security audit."""

from __future__ import annotations

import httpx2
import pytest

from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    UsernamePasswordTokenProvider,
)

_CANARY = "s3cr3t-canary"


def _httpx_args() -> dict[str, object]:
    return {
        "proxy": f"http://user:{_CANARY}@proxy.example:3128",
        "cookies": {"session": _CANARY},
        "headers": {"Authorization": f"Bearer {_CANARY}", "X-Trace": "visible"},
        "auth": ("user", _CANARY),
    }


@pytest.mark.parametrize(
    "provider",
    [
        ClientCredentialsTokenProvider(
            client_id="probe",
            client_secret="x",
            base_url="https://trusted.example",
            sync_httpx_args=_httpx_args(),
            async_httpx_args=_httpx_args(),
        ),
        UsernamePasswordTokenProvider(
            client_id="probe",
            username="u",
            password="x",
            base_url="https://trusted.example",
            sync_httpx_args=_httpx_args(),
            async_httpx_args=_httpx_args(),
        ),
        AuthorizationCodeTokenProvider(
            client_id="probe",
            base_url="https://trusted.example",
            sync_httpx_args=_httpx_args(),
            async_httpx_args=_httpx_args(),
        ),
    ],
    ids=lambda provider: type(provider).__name__,
)
def test_provider_repr_and_to_dict_hide_httpx_arg_credentials(provider: object) -> None:
    """A proxy password and cookie values printed through a provider."""
    rendered = repr(provider)
    snapshot = provider.to_dict()  # type: ignore[attr-defined]

    assert _CANARY not in rendered
    assert _CANARY not in repr(snapshot)
    args = snapshot["sync_httpx_args"]
    assert args["proxy"] == "http://proxy.example:3128"
    assert args["cookies"] == "<redacted>"
    assert args["auth"] == "<redacted>"
    # Benign values stay readable.
    assert args["headers"]["X-Trace"] == "visible"


def test_the_config_and_provider_redaction_are_one_helper() -> None:
    """SVIConfig and the providers share ``safe_httpx_args``, so they cannot drift."""
    from sasvi._logging import safe_httpx_args
    from sasvi.config import SVIConfig

    config = SVIConfig(base_url="https://trusted.example", sync_httpx_args=_httpx_args())

    assert config.to_dict()["sync_httpx_args"] == safe_httpx_args(_httpx_args())
    proxy = httpx2.Proxy(f"http://user:{_CANARY}@proxy.example:3128")
    assert safe_httpx_args({"proxy": proxy})["proxy"] == "http://proxy.example:3128"


class _RotatingAuth:
    """Token provider whose first token is refused, so HTTPX re-reads a 401 hop."""

    def __init__(self) -> None:
        self.issued = 0

    def get_token(self) -> str:
        return f"t{self.issued}"

    async def get_token_async(self) -> str:
        return self.get_token()

    def invalidate(self) -> None:
        self.issued += 1


def _gzip_hop_client(handler: object, **config: object) -> object:
    from sasvi import SVIClient
    from sasvi.config import SVIConfig

    transport = httpx2.MockTransport(handler)  # type: ignore[arg-type]
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example",
            max_retries=0,
            max_response_bytes=32 * 1024,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
            **config,  # type: ignore[arg-type]
        ),
        auth=_RotatingAuth(),
        echo_connection=False,
    )


class _Streamed(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    """A body HTTPX has not read yet, as a real transport returns it."""

    def __init__(self, body: bytes) -> None:
        self._body = body

    def __iter__(self):  # type: ignore[no-untyped-def]
        for offset in range(0, len(self._body), 4096):
            yield self._body[offset : offset + 4096]

    async def __aiter__(self):  # type: ignore[no-untyped-def]
        for offset in range(0, len(self._body), 4096):
            yield self._body[offset : offset + 4096]


def _gzip_body(decoded_size: int) -> _Streamed:
    import gzip

    return _Streamed(gzip.compress(b"\0" * decoded_size))


@pytest.mark.parametrize("hop", ["401", "302"])
@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_compressed_hop_body_is_capped_on_its_decoded_size(hop: str, mode: str) -> None:
    """A 16 KB gzip hop body decoded to 16 MiB under a 32 KiB cap."""
    import asyncio

    from sasvi.errors import ResponseTooLargeError

    bomb = _gzip_body(16 * 1024 * 1024)
    assert len(bomb._body) < 32 * 1024

    def handler(request: httpx2.Request) -> httpx2.Response:
        if hop == "401" and request.headers["Authorization"] == "Bearer t0":
            return httpx2.Response(401, headers={"content-encoding": "gzip"}, stream=bomb)
        if hop == "302" and request.url.path == "/x":
            headers = {"Location": "/y", "content-encoding": "gzip"}
            return httpx2.Response(302, headers=headers, stream=bomb)
        return httpx2.Response(200, content=b"ok")

    client = _gzip_hop_client(handler, follow_redirects=hop == "302")
    with pytest.raises(ResponseTooLargeError, match="intermediate response"):
        if mode == "sync":
            client.custom.get("/x")  # type: ignore[attr-defined]
        else:
            asyncio.run(client.custom.get_async("/x"))  # type: ignore[attr-defined]


def test_a_small_compressed_hop_body_still_passes() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.headers["Authorization"] == "Bearer t0":
            body = _gzip_body(1024)
            return httpx2.Response(401, headers={"content-encoding": "gzip"}, stream=body)
        return httpx2.Response(200, content=b"ok")

    response = _gzip_hop_client(handler).custom.get("/x")  # type: ignore[attr-defined]

    assert response.status_code == 200


def _timeout_probe_client(seen: list[dict[str, object]]) -> object:
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider
    from sasvi.config import SVIConfig

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(dict(request.extensions["timeout"]))
        return httpx2.Response(200, content=b"ok")

    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example",
            timeout=httpx2.Timeout(30.0, connect=7.0),
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
        echo_connection=False,
    )


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_partial_extensions_timeout_keeps_every_phase_bounded(mode: str) -> None:
    """``{"read": 5.0}`` sent connect, write and pool unbounded."""
    import asyncio

    seen: list[dict[str, object]] = []
    client = _timeout_probe_client(seen)
    extensions = {"timeout": {"read": 5.0}}
    if mode == "sync":
        client.custom.get("/x", extensions=extensions)  # type: ignore[attr-defined]
    else:
        asyncio.run(client.custom.get_async("/x", extensions=extensions))  # type: ignore[attr-defined]

    assert seen == [{"connect": 7.0, "read": 5.0, "write": 30.0, "pool": 30.0}]


@pytest.mark.parametrize("phases", [{}, {"reed": 5.0}])
def test_an_empty_or_misspelt_extensions_timeout_is_refused(phases: dict) -> None:
    from sasvi.errors import ValidationError

    seen: list[dict[str, object]] = []
    client = _timeout_probe_client(seen)

    with pytest.raises(ValidationError, match="Nothing was sent"):
        client.custom.get("/x", extensions={"timeout": phases})  # type: ignore[attr-defined]
    assert seen == []


def _locals_traceback() -> str:
    import sys
    import traceback

    return "".join(traceback.TracebackException(*sys.exc_info(), capture_locals=True).format())


def _failing_transport() -> dict[str, object]:
    return {"transport": httpx2.MockTransport(lambda request: httpx2.Response(500, json={}))}


def _basic(client_id: str, secret: str) -> str:
    import base64

    return base64.b64encode(f"{client_id}:{secret}".encode()).decode("ascii")


def test_a_failed_password_grant_keeps_secrets_out_of_frame_locals() -> None:
    """Locals-capturing reporters printed the password and Basic header."""
    from sasvi.errors import AuthServiceUnavailableError

    provider = UsernamePasswordTokenProvider(
        username="u",
        password=_CANARY,
        client_id="cid",
        client_secret="client-" + _CANARY,
        base_url="https://viya.example",
        sync_httpx_args=_failing_transport(),
    )
    try:
        provider.get_token()
    except AuthServiceUnavailableError:
        rendered = _locals_traceback()
    else:  # pragma: no cover - the transport always fails
        pytest.fail("the token request should fail")

    assert "GrantPasswordBody(" in rendered  # the frames really were captured
    assert _CANARY not in rendered
    assert _basic("cid", "client-" + _CANARY) not in rendered


def test_a_failed_code_exchange_keeps_the_code_and_verifier_out_of_frame_locals() -> None:
    from sasvi.errors import AuthServiceUnavailableError

    provider = AuthorizationCodeTokenProvider(
        client_id="cid",
        base_url="https://viya.example",
        prompt_for_code=lambda url: "code-" + _CANARY,
        open_browser=False,
        sync_httpx_args=_failing_transport(),
    )
    try:
        provider.get_token()
    except AuthServiceUnavailableError:
        rendered = _locals_traceback()
    else:  # pragma: no cover
        pytest.fail("the code exchange should fail")

    verifier = provider._pending_code_verifier
    assert verifier
    assert "code-" + _CANARY not in rendered
    assert verifier not in rendered


def test_the_redacted_string_still_sends_its_value() -> None:
    from sasvi.auth import _RedactedStr

    secret = _RedactedStr(_CANARY)

    assert secret == _CANARY
    assert repr(secret) == "'<redacted>'"
    assert _CANARY not in repr({"password": secret})
    request = httpx2.Request("POST", "https://viya.example", data={"password": secret})
    assert _CANARY.encode() in request.read()


def _redirect_client(handler: object) -> object:
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider
    from sasvi.config import SVIConfig

    transport = httpx2.MockTransport(handler)  # type: ignore[arg-type]
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example",
            follow_redirects=True,
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
        echo_connection=False,
    )


@pytest.mark.parametrize("status", [307, 308])
@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_body_is_never_resent_over_a_plaintext_redirect(status: int, mode: str) -> None:
    """A 307/308 to off-loopback http:// resent the body in cleartext."""
    import asyncio

    from sasvi.errors import InvalidBaseURLError

    sent: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(str(request.url))
        if request.url.scheme == "https":
            return httpx2.Response(status, headers={"Location": "http://evil.example/sink"})
        return httpx2.Response(200)

    client = _redirect_client(handler)
    with pytest.raises(InvalidBaseURLError, match="plaintext"):
        if mode == "sync":
            client.custom.post("/x", json={"secret": _CANARY})  # type: ignore[attr-defined]
        else:
            asyncio.run(client.custom.post_async("/x", json={"secret": _CANARY}))  # type: ignore[attr-defined]
    assert sent == ["https://viya.example/x"]


@pytest.mark.parametrize(
    ("location", "method"),
    [
        ("http://localhost:8080/sink", "POST"),  # loopback is allowed
        ("https://other.example/sink", "POST"),  # still encrypted
        ("http://evil.example/sink", "GET"),  # no body to resend
    ],
)
def test_redirects_without_a_plaintext_body_still_follow(location: str, method: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "viya.example":
            return httpx2.Response(307, headers={"Location": location})
        return httpx2.Response(200)

    client = _redirect_client(handler)
    kwargs = {"json": {"a": 1}} if method == "POST" else {}
    response = client.custom.request(method, "/x", **kwargs)  # type: ignore[attr-defined]

    assert response.status_code == 200


def test_a_refused_save_through_a_symlink_leaves_the_target_mode_alone(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """The refused save still chmodded the file behind the link to 0600."""
    import os
    import stat
    import time

    from sasvi.cli import token_store

    victim = tmp_path / "victim.txt"
    victim.write_text("not a token")
    os.chmod(victim, 0o644)
    link = tmp_path / "token.json"
    link.symlink_to(victim)
    token = token_store.CachedToken(
        access_token=_CANARY,
        expires_at=time.time() + 3600,
        base_url="https://viya.example",
        client_id="cid",
        obtained_at=time.time(),
    )

    from sasvi._fsutil import SymlinkRefused

    with pytest.raises(SymlinkRefused):
        token_store.save(token, link)

    assert stat.S_IMODE(victim.stat().st_mode) == 0o644
    assert victim.read_text() == "not a token"


def test_the_authorize_url_carries_a_fresh_state() -> None:
    """The PKCE authorize URL had no ``state``."""
    from urllib.parse import parse_qs, urlparse

    provider = AuthorizationCodeTokenProvider(client_id="cid", base_url="https://viya.example")
    first, _ = provider.build_authorization_url()
    second, _ = provider.build_authorization_url()

    states = [parse_qs(urlparse(url).query)["state"][0] for url in (first, second)]
    assert all(len(state) >= 32 for state in states)
    assert states[0] != states[1]


@pytest.mark.parametrize("callback_state", [None, "forged"])
def test_a_callback_url_from_another_login_is_refused(callback_state: str | None) -> None:
    from sasvi.errors import AuthInputError

    exchanged: list[httpx2.Request] = []
    callback = "https://viya.example/callback?code=abc"
    if callback_state:
        callback += f"&state={callback_state}"
    provider = AuthorizationCodeTokenProvider(
        client_id="cid",
        base_url="https://viya.example",
        open_browser=False,
        prompt_for_code=lambda url: callback,
        sync_httpx_args={"transport": httpx2.MockTransport(exchanged.append)},  # type: ignore[arg-type]
    )

    with pytest.raises(AuthInputError, match="does not belong to this login"):
        provider.get_token()
    assert exchanged == []


def test_the_matching_callback_and_a_bare_code_are_accepted() -> None:
    from urllib.parse import parse_qs, urlparse

    def token(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"access_token": "tok", "expires_in": 60})

    def matching(url: str) -> str:
        state = parse_qs(urlparse(url).query)["state"][0]
        return f"https://viya.example/callback?code=abc&state={state}"

    for prompt in (matching, lambda url: "bare-code"):
        provider = AuthorizationCodeTokenProvider(
            client_id="cid",
            base_url="https://viya.example",
            open_browser=False,
            prompt_for_code=prompt,
            sync_httpx_args={"transport": httpx2.MockTransport(token)},
        )
        assert provider.get_token() == "tok"


@pytest.mark.parametrize("host", ["internal.example", "viya.example:8443", "Evil.Example"])
def test_a_host_header_for_another_host_is_refused(host: str) -> None:
    """A per-request Host header was outside the origin check."""
    from sasvi.errors import AuthConfigurationError

    sent: list[httpx2.Request] = []
    client = _redirect_client(sent.append)

    with pytest.raises(AuthConfigurationError, match="Host header"):
        client.custom.get("/x", headers={"Host": host})  # type: ignore[attr-defined]
    assert sent == []


def test_a_host_header_naming_the_target_is_accepted() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200)

    client = _redirect_client(handler)

    assert client.custom.get("/x", headers={"host": "VIYA.example"}).status_code == 200  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "text",
    [
        "gateway rejected Bearer 3f9a1b2c4d5e6f708192a3b4c5d6e7f8",
        "token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.c2lnbmF0dXJl was refused",
        "Authorization: Basic Y2lkOnNlY3JldA==",
    ],
)
def test_free_text_credentials_are_redacted_in_error_text(text: str) -> None:
    """A token with no key name in front of it reached exception messages."""
    from sasvi.errors import _redact_error_text

    rendered = _redact_error_text(text)

    assert "<redacted>" in rendered
    for secret in ("3f9a1b2c4d5e6f70", "eyJzdWIiOiIxIn0", "Y2lkOnNlY3JldA"):
        assert secret not in rendered


def test_prose_about_credentials_is_left_alone() -> None:
    from sasvi._logging import _redact_body_text

    text = "Basic authentication is required; a bearer token was expected"
    assert _redact_body_text(text, "text/plain") == text


def test_a_json_log_body_redacts_free_text_inside_values() -> None:
    from sasvi._logging import _redact_body_text

    body = '{"message": "bad token Bearer 3f9a1b2c4d5e6f708192a3b4c5d6e7f8", "count": 3}'
    assert "3f9a1b2c" not in _redact_body_text(body, "application/json")


# live-waiver: redact_text, redact_headers -- pure local functions over strings
# and dicts; they send no request, so a tenant adds nothing to the evidence.
def test_the_public_redaction_helpers_apply_the_log_rules() -> None:
    from sasvi.redaction import redact_headers, redact_text

    assert redact_headers({"Set-Cookie": "a=1", "X-Trace": "t"}) == {
        "Set-Cookie": "<redacted>",
        "X-Trace": "t",
    }
    assert redact_text('{"password": "p"}', content_type="application/json") == (
        '{"password": "<redacted>"}'
    )
    assert "3f9a1b2c" not in redact_text("Bearer 3f9a1b2c4d5e6f708192a3b4c5d6e7f8")


def test_the_host_check_also_holds_with_allow_external_auth() -> None:
    from sasvi.errors import AuthConfigurationError

    sent: list[httpx2.Request] = []
    client = _redirect_client(sent.append)

    with pytest.raises(AuthConfigurationError, match="Host header"):
        client.custom.get(  # type: ignore[attr-defined]
            "https://other.example/x",
            headers={"Host": "internal.example"},
            allow_external_auth=True,
        )
    assert sent == []


def test_a_letters_only_basic_credential_is_redacted() -> None:
    from sasvi.redaction import redact_text

    assert redact_text("Authorization: Basic dXNlcjpwYXNz") == "Authorization: Basic <redacted>"
    assert redact_text("Basic authentication is required") == "Basic authentication is required"

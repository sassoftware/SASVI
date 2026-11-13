# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import logging

import httpx2
import pytest

from sasvi.auth import StaticTokenProvider
from sasvi.config import SVIConfig
from sasvi.custom import CustomEndpointClient
from sasvi.errors import AuthConfigurationError


def _build_client(config: SVIConfig) -> CustomEndpointClient:
    return CustomEndpointClient(
        config=config,
        token_provider=StaticTokenProvider("custom-token"),
    )


def test_request_deadline_forwarded_to_custom_retrying_clients() -> None:
    # The wall-clock deadline must reach the custom endpoint's
    # underlying RetryingClient/RetryingAsyncClient, or retries there run
    # unbounded past the configured cap.
    config = SVIConfig(
        base_url="https://viya.example.test",
        request_deadline_seconds=7.5,
    )
    client = _build_client(config)

    assert client._client._request_deadline_seconds == 7.5
    assert client._async_client._request_deadline_seconds == 7.5


def test_request_deadline_defaults_to_none() -> None:
    # Absent configuration leaves the deadline unset (opt-in only).
    client = _build_client(SVIConfig(base_url="https://viya.example.test"))

    assert client._client._request_deadline_seconds is None
    assert client._async_client._request_deadline_seconds is None


def test_warns_on_off_loopback_http_external_auth(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Sending the SDK bearer token to an off-loopback http:// origin
    # under allow_external_auth=True leaks the credential in cleartext; the
    # opt-in is honored but must emit a visible WARNING.
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"url": str(request.url)})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = _build_client(config)

    with caplog.at_level(logging.WARNING, logger="sasvi.custom"):
        client.get("http://custom.example.test/direct", allow_external_auth=True)

    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert any("cleartext" in r.getMessage() for r in warnings)
    assert any("custom.example.test" in r.getMessage() for r in warnings)
    # Never leak the actual token into the warning.
    assert all("custom-token" not in r.getMessage() for r in warnings)


def test_no_warning_for_https_or_loopback_external_auth(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Https (encrypted) and loopback http (never leaves the host) do
    # not expose the token, so they must stay warning-free.
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"url": str(request.url)})

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    client = _build_client(config)

    with caplog.at_level(logging.WARNING, logger="sasvi.custom"):
        client.get("https://external.example.test/direct", allow_external_auth=True)
        client.get("http://localhost:9000/direct", allow_external_auth=True)
        client.get("http://127.0.0.1:9000/direct", allow_external_auth=True)

    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert warnings == []


# ---------------------------------------------------------------------------
# The origin lock does not depend on how the credential got there
# ---------------------------------------------------------------------------

_CREDENTIAL_HEADERS = ("Authorization", "Cookie", "X-Api-Key", "X-Auth-Token")


def _header_auth_client(header: str) -> CustomEndpointClient:
    """Build a requester whose only credential is a configured default header."""
    return CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            default_headers={header: "secret-value"},
            sync_httpx_args={"transport": httpx2.MockTransport(_no_network)},
            async_httpx_args={"transport": httpx2.MockTransport(_no_network)},
        )
    )


def _no_network(request: httpx2.Request) -> httpx2.Response:
    raise AssertionError(f"the origin lock let a request through to {request.url}")


@pytest.mark.parametrize("header", _CREDENTIAL_HEADERS)
@pytest.mark.parametrize("target", ["https://external.example/x", "http://external.example/x"])
def test_default_header_credentials_are_origin_locked(header: str, target: str) -> None:
    """A credential in default_headers arms the lock, exactly like a provider."""
    # _authenticated was `token_provider is not None`, so an application
    # authenticating through headers had no origin lock at all -- the transport
    # was never even consulted, which is why the fake above asserts.
    client = _header_auth_client(header)

    with pytest.raises(AuthConfigurationError):
        client.get(target)
    with pytest.raises(AuthConfigurationError):
        asyncio.run(client.get_async(target))


@pytest.mark.parametrize("header", _CREDENTIAL_HEADERS)
def test_per_request_header_credentials_are_origin_locked(header: str) -> None:
    """A credential passed per request arms the lock too."""
    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={"transport": httpx2.MockTransport(_no_network)},
            async_httpx_args={"transport": httpx2.MockTransport(_no_network)},
        )
    )

    with pytest.raises(AuthConfigurationError):
        client.get("https://external.example/x", headers={header: "secret-value"})
    with pytest.raises(AuthConfigurationError):
        asyncio.run(client.get_async("https://external.example/x", headers={header: "s"}))


def test_explicit_cookies_are_origin_locked() -> None:
    """An explicit cookie jar is a credential, whatever the headers say."""
    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={"transport": httpx2.MockTransport(_no_network)},
        )
    )

    with pytest.raises(AuthConfigurationError):
        client.get("https://external.example/x", cookies={"session": "secret"})


def test_external_requests_need_the_opt_in_even_with_no_credential() -> None:
    """The lock is on the target, not on what the SDK recognizes on it.

    The first origin lock gated on "does this request carry a credential whose
    name I know", which fails open for every shape the vocabulary does not name. An off-origin
    target now needs the opt-in whether or not a credential was detected.
    """
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(str(request.url))
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    with pytest.raises(AuthConfigurationError, match="different origin"):
        client.get("https://external.example/x")
    assert seen == []

    client.get("https://external.example/x", allow_external_auth=True)
    assert seen == ["https://external.example/x"]


@pytest.mark.parametrize("header", _CREDENTIAL_HEADERS)
def test_same_origin_and_explicit_opt_in_still_pass(header: str) -> None:
    """The lock narrows nothing that was legitimately allowed before."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            default_headers={header: "secret-value"},
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    client.get("/api/thing")
    client.get("https://external.example/x", allow_external_auth=True)
    assert [str(request.url) for request in seen] == [
        "https://trusted.example/api/thing",
        "https://external.example/x",
    ]


@pytest.mark.parametrize("header", _CREDENTIAL_HEADERS)
def test_credentials_do_not_survive_a_cross_origin_redirect(header: str) -> None:
    """HTTPX strips Authorization and Cookie on a hop; the rest are ours to strip."""
    arrived: dict[str, httpx2.Headers] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "trusted.example":
            return httpx2.Response(307, headers={"Location": "https://external.example/x"})
        arrived["headers"] = request.headers
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            default_headers={header: "secret-value"},
            follow_redirects=True,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    client.get("/hop", allow_external_auth=True)

    # X-Api-Key and X-Auth-Token reached the redirect target before this.
    assert header.lower() not in arrived["headers"]
    # Nothing else was thrown out with them.
    assert "user-agent" in arrived["headers"]


def test_same_origin_redirect_keeps_the_credential() -> None:
    """Stripping applies to an origin change, not to every redirect."""
    arrived: list[httpx2.Headers] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/hop":
            return httpx2.Response(307, headers={"Location": "https://trusted.example/final"})
        arrived.append(request.headers)
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            default_headers={"X-Api-Key": "secret-value"},
            follow_redirects=True,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    client.get("/hop")

    assert arrived[0]["x-api-key"] == "secret-value"


def test_header_list_of_tuples_does_not_crash_the_security_check() -> None:
    """HTTPX accepts a sequence of header pairs; the check must too.

    The first origin lock iterated the raw ``headers`` object as a mapping, so a
    perfectly valid ``headers=[("X-Api-Key", "k")]`` raised ``AttributeError:
    'tuple' object has no attribute 'lower'`` from inside a security check.
    """
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    # Off-origin: refused with the typed error, not AttributeError.
    with pytest.raises(AuthConfigurationError):
        client.get("https://external.example/x", headers=[("X-Api-Key", "secret-value")])

    # Same origin: the pairs are still sent.
    client.get("/thing", headers=[("X-Api-Key", "secret-value")])
    assert seen[0].headers["x-api-key"] == "secret-value"


def test_configured_redaction_vocabulary_arms_the_lock() -> None:
    """An operator's bespoke secret header name must reach the lock.

    ``SVIConfig.log_http_redacted_headers`` is where an operator declares
    "this header of mine holds a secret". The first origin lock keyed on the
    module-level default instead, so the redaction vocabulary and the origin-lock
    vocabulary drifted apart -- a drift that had already been fixed once before.
    """
    config = SVIConfig(
        base_url="https://trusted.example",
        default_headers={"X-Tenant-Secret": "secret-value"},
        log_http_redacted_headers=frozenset({"x-tenant-secret"}),
    )
    client = CustomEndpointClient(config=config)

    assert client._config_credential_headers == frozenset({"x-tenant-secret"})
    assert client._authenticated is True

    with pytest.raises(AuthConfigurationError, match="SDK authentication"):
        client.get("https://external.example/x")


def test_client_level_cookie_jar_arms_the_lock() -> None:
    """A cookie jar on the HTTPX client is a credential too.

    The first origin lock inspected only the per-request ``cookies=`` argument,
    so a jar set
    through ``SVIConfig.sync_httpx_args`` sent ``Cookie:`` to an external origin
    with no error at all.
    """
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={
                "transport": httpx2.MockTransport(handler),
                "cookies": {"session": "secret-value"},
            },
        )
    )

    with pytest.raises(AuthConfigurationError, match="SDK authentication"):
        client.get("https://external.example/x")
    assert seen == []

    # A jar populated after construction counts as well, so the check reads it
    # at request time rather than caching it.
    plain = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )
    assert plain._carries_credentials(headers=None, cookies=None) is False
    plain._client.cookies.set("session", "secret-value")
    assert plain._carries_credentials(headers=None, cookies=None) is True


@pytest.mark.parametrize(
    ("url", "match"),
    [
        ("file:///etc/passwd", "Unsupported scheme"),
        ("ftp://example.test/x", "Unsupported scheme"),
        ("https://user:pass@trusted.example/x", "must not embed credentials"),
    ],
)
def test_absolute_targets_get_the_base_url_rules(url: str, match: str) -> None:
    """An absolute path skipped normalize_base_url's checks entirely."""
    client = CustomEndpointClient(config=SVIConfig(base_url="https://trusted.example"))

    with pytest.raises(ValueError, match=match):
        client.get(url)


def test_cleartext_warning_names_credentials_not_a_bearer_token(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The credential may be a header or a cookie, so do not say token."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            default_headers={"X-Api-Key": "secret-value"},
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    with caplog.at_level(logging.WARNING, logger="sasvi.custom"):
        client.get("http://external.example/x", allow_external_auth=True)

    assert "SDK credentials" in caplog.text
    assert "bearer token" not in caplog.text
    assert "secret-value" not in caplog.text


def test_opt_in_without_credentials_does_not_warn(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A plain external fetch over http:// exposes no credential, so no warning."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    with caplog.at_level(logging.WARNING, logger="sasvi.custom"):
        client.get("http://external.example/x", allow_external_auth=True)

    assert "cleartext" not in caplog.text


def test_cross_origin_redirect_strips_the_configured_secret_header() -> None:
    """The redirect strip used the module default, not the operator's list.

    A header declared in ``SVIConfig.log_http_redacted_headers`` is redacted in
    the SDK's own logs, then survived a cross-origin redirect in cleartext.
    """
    arrived: list[httpx2.Headers] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/hop":
            return httpx2.Response(307, headers={"Location": "https://external.example/final"})
        arrived.append(request.headers)
        return httpx2.Response(200, json={})

    client = CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            default_headers={"X-Tenant-Secret": "secret-value"},
            log_http_redacted_headers=frozenset({"x-tenant-secret"}),
            follow_redirects=True,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        )
    )

    client.get("/hop", allow_external_auth=True)

    assert "x-tenant-secret" not in arrived[0]
    assert "user-agent" in arrived[0]


# The redirect strip was only ever tested on the sync client. The async
# twin carried its own copy of `_redirect_headers`, so the cases below mirror
# the sync ones above.


def _async_redirect_client(handler, **config: object) -> CustomEndpointClient:
    return CustomEndpointClient(
        config=SVIConfig(
            base_url="https://trusted.example",
            follow_redirects=True,
            async_httpx_args={"transport": httpx2.MockTransport(handler)},
            **config,
        )
    )


@pytest.mark.parametrize("header", _CREDENTIAL_HEADERS)
def test_async_credentials_do_not_survive_a_cross_origin_redirect(header: str) -> None:
    arrived: dict[str, httpx2.Headers] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "trusted.example":
            return httpx2.Response(307, headers={"Location": "https://external.example/x"})
        arrived["headers"] = request.headers
        return httpx2.Response(200, json={})

    client = _async_redirect_client(handler, default_headers={header: "secret-value"})

    asyncio.run(client.get_async("/hop", allow_external_auth=True))

    assert header.lower() not in arrived["headers"]
    assert "user-agent" in arrived["headers"]


def test_async_same_origin_redirect_keeps_the_credential() -> None:
    arrived: list[httpx2.Headers] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/hop":
            return httpx2.Response(307, headers={"Location": "https://trusted.example/final"})
        arrived.append(request.headers)
        return httpx2.Response(200, json={})

    client = _async_redirect_client(handler, default_headers={"X-Api-Key": "secret-value"})

    asyncio.run(client.get_async("/hop"))

    assert arrived[0]["x-api-key"] == "secret-value"


def test_async_cross_origin_redirect_strips_the_configured_secret_header() -> None:
    arrived: list[httpx2.Headers] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/hop":
            return httpx2.Response(307, headers={"Location": "https://external.example/final"})
        arrived.append(request.headers)
        return httpx2.Response(200, json={})

    client = _async_redirect_client(
        handler,
        default_headers={"X-Tenant-Secret": "secret-value"},
        log_http_redacted_headers=frozenset({"x-tenant-secret"}),
    )

    asyncio.run(client.get_async("/hop", allow_external_auth=True))

    assert "x-tenant-secret" not in arrived[0]
    assert "user-agent" in arrived[0]

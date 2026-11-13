# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: every transport failure leaves as an SVIError.

A dead tenant, a proxy hiccup or a bad TLS chain used to surface as a raw
``httpx2`` exception, so callers that wrapped SDK calls in ``except SVIError``
saw nothing and the CLI exited 70 ("unexpected error"). These tests pin the
mapping, the retry rules that follow from it, and the outcome flag a caller
needs before resending a non-idempotent request.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider, UsernamePasswordTokenProvider
from sasvi.cli.errors import _classify
from sasvi.errors import (
    AuthConfigurationError,
    DeadlineExceededError,
    MalformedResponseError,
    NetworkError,
    ServiceUnreachableError,
    SVIError,
    TLSError,
    TransientError,
    ValidationError,
)

BASE_URL = "https://viya.example.test"


def _client(handler: Any, **overrides: Any) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url=BASE_URL,
        retry_backoff_seconds=0.0,
        max_retries=overrides.pop("max_retries", 0),
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
        **overrides,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _raising_handler(failure: Exception) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if isinstance(failure, httpx2.RequestError):
            failure.request = request
        raise failure

    return handler


def _tls_failure() -> httpx2.ConnectError:
    import ssl

    error = httpx2.ConnectError("tls handshake failed")
    error.__context__ = ssl.SSLError("CERTIFICATE_VERIFY_FAILED")
    return error


_MAPPING: list[tuple[str, Exception, type[SVIError], bool | None]] = [
    ("connect refused", httpx2.ConnectError("refused"), ServiceUnreachableError, False),
    ("connect timeout", httpx2.ConnectTimeout("too slow"), ServiceUnreachableError, False),
    ("proxy", httpx2.ProxyError("bad proxy"), ServiceUnreachableError, False),
    ("pool timeout", httpx2.PoolTimeout("no free connection"), NetworkError, False),
    ("read timeout", httpx2.ReadTimeout("no body"), NetworkError, True),
    ("write timeout", httpx2.WriteTimeout("stalled"), NetworkError, True),
    ("read error", httpx2.ReadError("reset"), NetworkError, True),
    ("remote protocol", httpx2.RemoteProtocolError("server disconnected"), NetworkError, True),
    ("unsupported protocol", httpx2.UnsupportedProtocol("gopher"), ValidationError, None),
    ("local protocol", httpx2.LocalProtocolError("bad header"), ValidationError, None),
    ("decoding", httpx2.DecodingError("bad gzip"), MalformedResponseError, None),
    ("too many redirects", httpx2.TooManyRedirects("loop"), MalformedResponseError, None),
]


@pytest.mark.parametrize(("label", "failure", "expected", "outcome_unknown"), _MAPPING)
def test_sync_transport_failures_map_to_typed_errors(
    label: str,
    failure: Exception,
    expected: type[SVIError],
    outcome_unknown: bool | None,
) -> None:
    with _client(_raising_handler(failure)) as client:
        with pytest.raises(expected) as raised:
            client.documents.list(entity_type_name="person")

    assert isinstance(raised.value, SVIError), label
    assert raised.value.__cause__ is failure
    if outcome_unknown is None:
        assert not isinstance(raised.value, TransientError)
    else:
        assert isinstance(raised.value, TransientError)
        assert raised.value.outcome_unknown is outcome_unknown  # type: ignore[attr-defined]


@pytest.mark.parametrize(("label", "failure", "expected", "outcome_unknown"), _MAPPING)
def test_async_transport_failures_map_to_typed_errors(
    label: str,
    failure: Exception,
    expected: type[SVIError],
    outcome_unknown: bool | None,
) -> None:
    async def run() -> None:
        with _client(_raising_handler(failure)) as client:
            with pytest.raises(expected):
                await client.documents.list_async(entity_type_name="person")

    asyncio.run(run())


def test_tls_failure_is_typed_and_never_transient() -> None:
    with _client(_raising_handler(_tls_failure()), max_retries=3) as client:
        with pytest.raises(TLSError) as raised:
            client.documents.list(entity_type_name="person")

    # A TLS failure is an operator signal, not something to retry past.
    assert not isinstance(raised.value, TransientError)
    assert raised.value.attempts == 1
    assert raised.value.method == "GET"
    assert "viya.example.test" in (raised.value.url or "")


def test_network_errors_retry_idempotent_methods_then_raise_typed() -> None:
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        raise httpx2.ConnectError("refused", request=request)

    with _client(handler, max_retries=2) as client:
        with pytest.raises(ServiceUnreachableError) as raised:
            client.documents.list(entity_type_name="person")

    assert attempts["count"] == 3
    assert raised.value.attempts == 3


def test_unsendable_requests_are_not_retried() -> None:
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        raise httpx2.LocalProtocolError("bad header")

    with _client(handler, max_retries=3) as client:
        with pytest.raises(ValidationError):
            client.documents.list(entity_type_name="person")

    assert attempts["count"] == 1


def test_custom_endpoint_transport_failures_are_typed() -> None:
    with _client(_raising_handler(httpx2.ConnectError("refused"))) as client:
        with pytest.raises(ServiceUnreachableError):
            client.custom.get("/identities/users/@currentUser")


def test_token_request_transport_failure_is_typed_and_scoped_to_the_call() -> None:
    # The nested SASLogon client fails, so the data request never left the
    # client: the caller must be told the outcome is knowable.
    provider = UsernamePasswordTokenProvider(
        username="sas",
        password="fictional",
        base_url=BASE_URL,
        sync_httpx_args={
            "transport": httpx2.MockTransport(_raising_handler(httpx2.ConnectError("refused")))
        },
    )
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={
            "transport": httpx2.MockTransport(lambda request: httpx2.Response(200, json=[]))
        },
    )
    with SVIClient(config=config, auth=provider) as client:
        with pytest.raises(ServiceUnreachableError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.outcome_unknown is False
    assert "Authentication token request failed" in str(raised.value)


def test_token_request_transport_failure_is_retried_under_the_outer_policy() -> None:
    token_attempts = {"count": 0}

    def token_handler(request: httpx2.Request) -> httpx2.Response:
        token_attempts["count"] += 1
        if token_attempts["count"] == 1:
            raise httpx2.ConnectError("refused", request=request)
        return httpx2.Response(200, json={"access_token": "t", "expires_in": 3600})

    provider = UsernamePasswordTokenProvider(
        username="sas",
        password="fictional",
        base_url=BASE_URL,
        sync_httpx_args={"transport": httpx2.MockTransport(token_handler)},
    )
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=1,
        retry_backoff_seconds=0.0,
        sync_httpx_args={
            "transport": httpx2.MockTransport(lambda request: httpx2.Response(200, json=[]))
        },
    )
    with SVIClient(config=config, auth=provider) as client:
        assert client.documents.list(entity_type_name="person") == []

    assert token_attempts["count"] == 2


def test_cli_classifies_unreachable_and_tls_failures_as_exit_three() -> None:
    unreachable = ServiceUnreachableError("Could not reach GET https://viya.example.test")
    tls = TLSError("TLS failure during GET https://viya.example.test")
    network = NetworkError("GET https://viya.example.test failed", outcome_unknown=True)

    assert _classify(unreachable)[0] == 3
    assert _classify(tls)[0] == 3
    # A mid-flight network failure is a connectivity failure too. It
    # keeps its own message instead of the "cannot reach" one.
    assert _classify(network)[0] == 3
    assert "Cannot reach" not in _classify(network)[1]
    assert _classify(DeadlineExceededError("budget spent"))[0] == 1
    # Regression for the reason this finding mattered: exit 70 meant "unexpected".
    assert _classify(AuthConfigurationError("no auth"))[0] == 2

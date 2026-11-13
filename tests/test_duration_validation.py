# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every duration the SDK honours is a finite positive number.

NaN, infinity and booleans passed the configuration checks: a NaN deadline
compares false against the clock and switched the deadline off, and infinity
reached the socket as a raw ``OverflowError``. A per-call
``timeout=httpx2.Timeout(None)`` reached the transport with no timeout at all.
``SVIClient.from_env(timeout=5)`` also failed on a malformed ``SASVI_TIMEOUT``
it was replacing.
"""

from __future__ import annotations

import math

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import ClientCredentialsTokenProvider, StaticTokenProvider
from sasvi.errors import SVIConfigurationError, ValidationError

_BASE = "https://viya.example"


@pytest.mark.parametrize(
    "settings",
    [
        {"timeout": math.nan},
        {"timeout": math.inf},
        {"timeout": True},
        {"timeout": httpx2.Timeout(5.0, read=-3)},
        {"timeout": httpx2.Timeout(5.0, connect=math.inf)},
        {"request_deadline_seconds": math.nan},
        {"request_deadline_seconds": math.inf},
        {"retry_backoff_seconds": math.nan},
        {"log_slow_request_seconds": math.inf},
    ],
)
def test_a_non_finite_or_boolean_duration_is_refused(settings: dict[str, object]) -> None:
    with pytest.raises(SVIConfigurationError):
        SVIConfig(base_url=_BASE, **settings)  # type: ignore[arg-type]


def test_zero_backoff_and_slow_threshold_are_still_allowed() -> None:
    SVIConfig(base_url=_BASE, retry_backoff_seconds=0, log_slow_request_seconds=0)


@pytest.mark.parametrize(
    "call",
    [
        {"timeout": httpx2.Timeout(None)},
        {"timeout": math.nan},
        {"extensions": {"timeout": {"connect": None, "read": None, "write": None, "pool": None}}},
    ],
)
def test_a_per_call_timeout_without_a_bound_is_refused_before_sending(
    call: dict[str, object],
) -> None:
    sent: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return httpx2.Response(200, json={})

    transport = httpx2.MockTransport(handler)
    with (
        SVIClient(
            base_url=_BASE,
            auth=StaticTokenProvider("t"),
            sync_httpx_args={"transport": transport},
        ) as client,
        pytest.raises(ValidationError, match="Nothing was sent"),
    ):
        client.custom.get("/x", **call)  # type: ignore[arg-type]
    assert sent == []


@pytest.mark.parametrize("value", ["inf", "nan", "-inf"])
def test_a_non_finite_timeout_variable_is_refused(
    value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SASVI_TIMEOUT", value)
    with pytest.raises(SVIConfigurationError, match="finite"):
        SVIClient.from_env(base_url=_BASE, auth=StaticTokenProvider("t"))


def test_an_explicit_override_does_not_parse_the_variable_it_replaces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SASVI_TIMEOUT", "abc")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "maybe")
    client = SVIClient.from_env(
        base_url=_BASE, auth=StaticTokenProvider("t"), timeout=5, verify_ssl=True
    )
    client.close()


def test_an_explicit_override_does_not_parse_the_variable_for_env_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The provider built from SASVI_CLIENT_ID/SECRET parsed the variables itself.
    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("SASVI_CLIENT_ID", "client-id")
    monkeypatch.setenv("SASVI_CLIENT_SECRET", "Fict1onal")
    monkeypatch.setenv("SASVI_TIMEOUT", "abc")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "maybe")
    client = SVIClient.from_env(base_url=_BASE, timeout=5, verify_ssl=True)
    try:
        assert isinstance(client.auth, ClientCredentialsTokenProvider)
        assert client.auth.timeout == 5
    finally:
        client.close()

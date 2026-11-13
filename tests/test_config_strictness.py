# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Configuration mistakes fail loudly, and as SDK errors.

``SVIClient(config=cfg, timeout=5)`` used to drop ``timeout`` without a word,
because the constructor read ``config or SVIConfig(...)``. A caller adding
``request_deadline_seconds=`` next to an existing ``config=`` got no deadline
and no signal. Separately, a bad ``base_url`` raised a bare ``ValueError`` and a
negative ``max_retries`` was accepted, then sent nothing and failed with
"retry loop exited unexpectedly".
"""

from __future__ import annotations

import logging
import math

import httpx2
import pytest

import sasvi
from sasvi.auth import AuthorizationCodeTokenProvider, _saslogon_service_url
from sasvi.config import SVIConfig, normalize_base_url
from sasvi.errors import (
    AuthConfigurationError,
    AuthInputError,
    InvalidBaseURLError,
    SVIConfigurationError,
    SVIError,
)

BASE = "https://viya.example.test"


def _config() -> SVIConfig:
    return SVIConfig(base_url=BASE)


@pytest.mark.parametrize(
    "extra",
    [
        {"timeout": 5.0},
        {"max_retries": 0},
        {"verify_ssl": False},
        {"request_deadline_seconds": 2.0},
        {"base_url": "https://other.example.test"},
        {"default_headers": {"X-A": "1"}},
        {"service_urls": {"sand": "https://sand.example.test"}},
        {"sync_httpx_args": {"trust_env": False}},
        {"log_level": "DEBUG"},
    ],
    ids=lambda extra: next(iter(extra)),
)
def test_config_with_a_sibling_connection_kwarg_is_refused(extra: dict[str, object]) -> None:
    with pytest.raises(SVIConfigurationError) as caught:
        sasvi.SVIClient(config=_config(), auth=sasvi.StaticTokenProvider("t"), **extra)  # type: ignore[arg-type]

    message = str(caught.value)
    assert next(iter(extra)) in message
    assert "dataclasses.replace" in message


def test_config_alone_and_non_config_kwargs_still_work() -> None:
    client = sasvi.SVIClient(
        config=_config(),
        auth=sasvi.StaticTokenProvider("t"),
        echo_connection=False,
        upload_folder_path="/elsewhere",
    )
    try:
        assert client.runtime_config.base_url == BASE
    finally:
        client.close()


def test_from_env_with_config_lets_the_config_win(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", BASE)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "t")
    monkeypatch.setenv("SASVI_TIMEOUT", "7")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")
    config = SVIConfig(base_url=BASE, timeout=11.0)

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        client = sasvi.SVIClient.from_env(config=config)
    try:
        assert client.runtime_config.timeout == 11.0
        assert client.runtime_config.verify_ssl is True
    finally:
        client.close()

    warning = "\n".join(record.getMessage() for record in caplog.records)
    assert "SASVI_TIMEOUT" in warning
    assert "SASVI_VERIFY_SSL" in warning


def test_negative_max_retries_is_rejected_at_construction() -> None:
    with pytest.raises(SVIConfigurationError, match="max_retries"):
        SVIConfig(base_url=BASE, max_retries=-1)


def test_negative_backoff_is_rejected_at_construction() -> None:
    with pytest.raises(SVIConfigurationError, match="backoff_seconds"):
        SVIConfig(base_url=BASE, retry_backoff_seconds=-0.1)


@pytest.mark.parametrize(
    "url",
    ["ftp://viya.example.test", "https://user:pw@viya.example.test", "http://viya.example.test"],
)
def test_a_bad_base_url_is_an_sdk_error_and_still_a_value_error(
    url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SASVI_ALLOW_INSECURE", raising=False)

    with pytest.raises(InvalidBaseURLError) as caught:
        normalize_base_url(url)

    assert isinstance(caught.value, SVIError)
    assert isinstance(caught.value, SVIConfigurationError)
    assert isinstance(caught.value, ValueError)


def test_custom_endpoint_target_errors_are_sdk_errors() -> None:
    client = sasvi.SVIClient(
        base_url=BASE,
        auth=sasvi.StaticTokenProvider("t"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda _r: httpx2.Response(200))},
    )
    try:
        with pytest.raises(InvalidBaseURLError):
            client.custom.get("ftp://viya.example.test/x")
    finally:
        client.close()


def test_auth_input_failures_are_auth_configuration_errors() -> None:
    with pytest.raises(AuthInputError) as caught:
        _saslogon_service_url(base_url=None, authorize_url="/relative", token_url=None)
    assert isinstance(caught.value, AuthConfigurationError)
    assert isinstance(caught.value, ValueError)

    provider = AuthorizationCodeTokenProvider(base_url=BASE, client_id="app")
    with pytest.raises(AuthInputError, match="Authorization code is required"):
        provider.authorize(code="   ")
    with pytest.raises(AuthInputError, match="No refresh token"):
        provider._refresh()


def test_from_env_fills_a_config_that_names_no_tenant(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", BASE)
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "t")

    client = sasvi.SVIClient.from_env(config=SVIConfig(timeout=11.0))
    try:
        assert client.runtime_config.base_url == BASE
        assert client.runtime_config.timeout == 11.0
    finally:
        client.close()


def test_from_env_refuses_two_tenant_urls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SASVI_ACCESS_TOKEN", "t")

    with pytest.raises(SVIConfigurationError, match="base_url"):
        sasvi.SVIClient.from_env(config=_config(), base_url="https://other.example.test")


# An invalid log level name is a configuration error, not a bare ValueError.
@pytest.mark.parametrize(
    "setting",
    [
        pytest.param({"log_level": "chatty"}, id="log_level-name"),
        pytest.param({"log_http_level": "verbose"}, id="log_http_level-name"),
        pytest.param({"log_http_level": ""}, id="log_http_level-empty"),
    ],
)
def test_an_invalid_log_level_is_a_configuration_error(setting: dict[str, str]) -> None:
    with pytest.raises(SVIConfigurationError, match="log_level") as caught:
        SVIConfig(base_url=BASE, **setting)  # type: ignore[arg-type]
    assert isinstance(caught.value, SVIError)
    with pytest.raises(SVIConfigurationError, match="log_level"):
        sasvi.SVIClient(base_url=BASE, auth=sasvi.StaticTokenProvider("t"), **setting)  # type: ignore[arg-type]


def test_an_invalid_log_level_variable_is_a_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SASVI_LOG_LEVEL", "chatty")
    with pytest.raises(SVIConfigurationError, match="log_level"):
        sasvi.SVIClient.from_env(base_url=BASE, auth=sasvi.StaticTokenProvider("t"))


def _client_credentials_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("SASVI_BASE_URL", BASE)
    monkeypatch.setenv("SASVI_CLIENT_ID", "client-id")
    monkeypatch.setenv("SASVI_CLIENT_SECRET", "Fict1onal")


# The provider built from the credential variables runs with the settings
# the client ends up with, so "the config wins" holds for the SAS Logon calls too.
def test_from_env_with_config_builds_the_env_provider_from_the_config(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _client_credentials_env(monkeypatch)
    monkeypatch.setenv("SASVI_TIMEOUT", "60")
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")
    config = SVIConfig(base_url=BASE, timeout=11.0)

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        client = sasvi.SVIClient.from_env(config=config)
    try:
        assert client.runtime_config.verify_ssl is True
        assert isinstance(client.auth, sasvi.ClientCredentialsTokenProvider)
        assert client.auth.verify_ssl is True
        assert client.auth.timeout == 11.0
    finally:
        client.close()
    warnings = "\n".join(record.getMessage() for record in caplog.records)
    assert "ignoring" in warnings and "SASVI_VERIFY_SSL" in warnings
    assert "differs from SVIClient" not in warnings


def test_from_env_overrides_reach_the_env_provider(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _client_credentials_env(monkeypatch)
    monkeypatch.setenv("SASVI_TIMEOUT", "60")
    with caplog.at_level(logging.WARNING, logger="sasvi"):
        client = sasvi.SVIClient.from_env(timeout=5, verify_ssl=False)
    try:
        assert client.runtime_config.timeout == 5
        assert isinstance(client.auth, sasvi.ClientCredentialsTokenProvider)
        assert client.auth.timeout == 5
        assert client.auth.verify_ssl is False
    finally:
        client.close()
    assert "inheriting" not in caplog.text


def test_from_env_variables_reach_the_env_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    _client_credentials_env(monkeypatch)
    monkeypatch.setenv("SASVI_TIMEOUT", "60")
    client = sasvi.SVIClient.from_env()
    try:
        assert isinstance(client.auth, sasvi.ClientCredentialsTokenProvider)
        assert client.auth.timeout == 60.0
        assert client.runtime_config.timeout == 60.0
    finally:
        client.close()


def test_a_per_phase_timeout_leaves_the_env_provider_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _client_credentials_env(monkeypatch)
    config = SVIConfig(base_url=BASE, timeout=httpx2.Timeout(4.0))
    client = sasvi.SVIClient.from_env(config=config)
    try:
        assert isinstance(client.auth, sasvi.ClientCredentialsTokenProvider)
        assert client.auth.timeout == 10.0
    finally:
        client.close()


# Whole-number settings are type-checked, and every duration is finite.
@pytest.mark.parametrize(
    "settings",
    [
        {"max_retries": 1.5},
        {"max_retries": "3"},
        {"max_retries": True},
        {"log_http_body_limit": 2.5},
        {"log_http_body_limit": False},
        {"max_response_bytes": 1024.0},
        {"max_response_bytes": True},
    ],
)
def test_a_non_integer_whole_number_setting_is_rejected(settings: dict[str, object]) -> None:
    name = next(iter(settings))
    with pytest.raises(SVIConfigurationError, match=name):
        SVIConfig(base_url=BASE, **settings)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [1.5, "3", True, -1])
def test_http_log_policy_rejects_a_bad_body_limit(value: object) -> None:
    with pytest.raises(SVIConfigurationError, match="body_limit"):
        sasvi.HTTPLogPolicy(body_limit=value)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [math.nan, math.inf, -1.0, True])
def test_http_log_policy_rejects_a_non_finite_slow_threshold(value: object) -> None:
    with pytest.raises(SVIConfigurationError, match="slow_request_seconds"):
        sasvi.HTTPLogPolicy(slow_request_seconds=value)  # type: ignore[arg-type]


def test_a_fractional_max_retries_no_longer_fails_the_first_request() -> None:
    with pytest.raises(SVIConfigurationError, match="max_retries"):
        sasvi.SVIClient(base_url=BASE, auth=sasvi.StaticTokenProvider("t"), max_retries=1.5)  # type: ignore[arg-type]


def test_retry_policy_defaults_match_the_config_defaults() -> None:
    # C13-7: RetryPolicy restates SVIConfig's retry defaults; this pins them together.
    assert sasvi.RetryPolicy() == SVIConfig(base_url=BASE).retry_policy()

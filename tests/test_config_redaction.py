# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: SVIConfig.to_dict / __repr__ secret redaction."""

from __future__ import annotations

import httpx2
import pytest

from sasvi.config import SVIConfig
from sasvi.errors import SVIConfigurationError


def test_to_dict_redacts_authorization_header() -> None:
    """``SVIConfig.to_dict()['default_headers']`` must redact ``Authorization``."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        default_headers={"Authorization": "Bearer BEARER_SENTINEL"},
    )
    rendered = cfg.to_dict()["default_headers"]
    assert "BEARER_SENTINEL" not in str(rendered)
    assert rendered == {"Authorization": "<redacted>"}


def test_to_dict_redacts_cookie_header() -> None:
    """``Cookie`` headers must also redact via ``DEFAULT_REDACTED_HEADERS``."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        default_headers={"Cookie": "sid=COOKIE_SENTINEL"},
    )
    rendered = cfg.to_dict()["default_headers"]
    assert "COOKIE_SENTINEL" not in str(rendered)


def test_to_dict_preserves_non_sensitive_headers() -> None:
    """Headers outside the redacted set must pass through unchanged."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        default_headers={"Authorization": "Bearer X", "X-Custom": "visible-value"},
    )
    rendered = cfg.to_dict()["default_headers"]
    assert rendered["X-Custom"] == "visible-value"


def test_repr_redacts_authorization_header() -> None:
    """``repr(SVIConfig(default_headers={"Authorization": ...}))`` must not contain the sentinel."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        default_headers={"Authorization": "Bearer REPR_SENTINEL"},
    )
    assert "REPR_SENTINEL" not in repr(cfg)


def test_to_dict_redacts_nested_headers_in_sync_httpx_args() -> None:
    """``sync_httpx_args['headers']['Authorization']`` must redact via the splat path."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        sync_httpx_args={"headers": {"Authorization": "Bearer NESTED_SENTINEL"}},
    )
    rendered = cfg.to_dict()["sync_httpx_args"]
    assert "NESTED_SENTINEL" not in str(rendered)
    assert rendered["headers"]["Authorization"] == "<redacted>"


def test_to_dict_redacts_nested_headers_in_async_httpx_args() -> None:
    """``async_httpx_args['headers']`` parity with sync."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        async_httpx_args={"headers": {"Authorization": "Bearer ASYNC_SENTINEL"}},
    )
    assert "ASYNC_SENTINEL" not in str(cfg.to_dict()["async_httpx_args"])


def test_to_dict_respects_custom_redacted_headers() -> None:
    """A caller-supplied ``log_http_redacted_headers`` set must also redact ``to_dict``."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        default_headers={"X-Tenant-Token": "TENANT_SENTINEL"},
        log_http_redacted_headers=frozenset({"x-tenant-token"}),
    )
    rendered = cfg.to_dict()["default_headers"]
    assert "TENANT_SENTINEL" not in str(rendered)


@pytest.mark.parametrize("header", ["X-Api-Key", "X-Auth-Token"])
def test_to_dict_redacts_api_key_and_auth_token_headers(header: str) -> None:
    """``x-api-key``/``x-auth-token`` redact in headers, as they do as body keys."""

    cfg = SVIConfig(
        base_url="https://viya.example",
        default_headers={header: "HEADER_SECRET_SENTINEL"},
    )
    rendered = cfg.to_dict()["default_headers"]
    assert "HEADER_SECRET_SENTINEL" not in str(rendered)
    assert rendered == {header: "<redacted>"}


@pytest.mark.parametrize(
    "timeout",
    [httpx2.Timeout(None), httpx2.Timeout(10.0, read=None), httpx2.Timeout(10.0, pool=None)],
)
def test_httpx_timeout_with_none_phase_rejected(timeout: httpx2.Timeout) -> None:
    """An httpx2.Timeout with any None phase is the hang and must raise."""

    with pytest.raises(SVIConfigurationError, match="disable any phase"):
        SVIConfig(base_url="https://viya.example", timeout=timeout)


def test_httpx_timeout_all_phases_finite_accepted() -> None:
    """A fully-specified httpx2.Timeout is still valid."""

    SVIConfig(base_url="https://viya.example", timeout=httpx2.Timeout(10.0))

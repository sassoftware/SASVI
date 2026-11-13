# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: base_url scheme enforcement.

Also covers User-Agent expansion, for proximity.
"""

from __future__ import annotations

import logging

import pytest

from sasvi.config import SVIConfig, normalize_base_url
from sasvi.errors import InvalidBaseURLError, SVIConfigurationError


def test_normalize_rejects_non_http_schemes() -> None:
    with pytest.raises(ValueError, match="Unsupported scheme"):
        normalize_base_url("ftp://x.example")
    with pytest.raises(ValueError, match="Unsupported scheme"):
        normalize_base_url("file:///etc/passwd")


def test_normalize_rejects_http_for_remote_host_by_default() -> None:
    with pytest.raises(ValueError, match="plaintext"):
        normalize_base_url("http://viya.example")


def test_normalize_allows_loopback_http() -> None:
    assert normalize_base_url("http://127.0.0.1:8443") == "http://127.0.0.1:8443"
    assert normalize_base_url("http://localhost:8000") == "http://localhost:8000"


def test_normalize_allows_http_with_explicit_opt_in(caplog) -> None:
    with caplog.at_level(logging.WARNING, logger="sasvi.config"):
        result = normalize_base_url("http://viya.example", allow_insecure=True)
    assert result == "http://viya.example"
    assert any("plaintext" in record.message for record in caplog.records), (
        "Expected WARNING on http:// opt-in"
    )


def test_normalize_allows_http_via_env_var(monkeypatch) -> None:
    monkeypatch.setenv("SASVI_ALLOW_INSECURE", "true")
    assert normalize_base_url("http://viya.example") == "http://viya.example"


def test_normalize_rejects_userinfo() -> None:
    with pytest.raises(ValueError, match="must not embed credentials"):
        normalize_base_url("https://user:pw@viya.example")
    with pytest.raises(ValueError, match="must not embed credentials"):
        normalize_base_url("https://user@viya.example")


def test_normalize_handles_host_port_shorthand() -> None:
    assert normalize_base_url("viya.example:8443") == "https://viya.example:8443"
    assert normalize_base_url("viya.example") == "https://viya.example"


def test_normalize_preserves_path_and_query() -> None:
    assert normalize_base_url("https://viya.example/api?x=1") == "https://viya.example/api?x=1"


def test_normalize_passes_none_and_empty() -> None:
    assert normalize_base_url(None) is None
    assert normalize_base_url("") == ""


def test_svi_config_userinfo_rejected_at_post_init() -> None:
    with pytest.raises(ValueError, match="must not embed credentials"):
        SVIConfig(base_url="https://u:p@viya.example")


def test_service_urls_userinfo_rejected_at_post_init() -> None:
    # Overrides go through the same normalizer as base_url.
    with pytest.raises(ValueError, match="must not embed credentials"):
        SVIConfig(
            base_url="https://ok.example",
            service_urls={"sand": "https://u:p@evil.example"},
        )


def test_service_urls_http_off_loopback_rejected(monkeypatch) -> None:
    monkeypatch.delenv("SASVI_ALLOW_INSECURE", raising=False)
    with pytest.raises(ValueError, match="plaintext"):
        SVIConfig(
            base_url="https://ok.example",
            service_urls={"sand": "http://remote.example"},
        )


def test_service_urls_http_allowed_via_env_var(monkeypatch, caplog) -> None:
    monkeypatch.setenv("SASVI_ALLOW_INSECURE", "true")
    with caplog.at_level(logging.WARNING, logger="sasvi.config"):
        config = SVIConfig(
            base_url="https://ok.example",
            service_urls={"sand": "http://remote.example"},
        )
    assert config.service_url("sand", "/x") == "http://remote.example"
    assert any("plaintext" in record.message for record in caplog.records)


def test_service_urls_loopback_http_allowed_and_normalized() -> None:
    config = SVIConfig(
        base_url="https://ok.example",
        service_urls={"sand": "http://127.0.0.1:8080/sand/"},
    )
    assert config.service_url("sand", "/x") == "http://127.0.0.1:8080/sand"


def test_service_urls_bare_host_defaults_to_https() -> None:
    config = SVIConfig(
        base_url="https://ok.example",
        service_urls={"sand": "sand.example:8443"},
    )
    assert config.service_url("sand", "/x") == "https://sand.example:8443"


def test_service_urls_unsupported_scheme_rejected() -> None:
    with pytest.raises(ValueError, match="Unsupported scheme"):
        SVIConfig(base_url="https://ok.example", service_urls={"sand": "ftp://x.example"})


def test_max_response_bytes_validation_and_snapshot() -> None:
    # Non-positive caps are misconfigurations.
    # The default used to be None -- no bound at all -- so the guard
    # existed only for deployments that knew to ask for it. It is now 1 GiB,
    # well above anything the SDK legitimately buffers, and `None` remains the
    # explicit opt-out.
    config = SVIConfig(base_url="https://viya.example")
    assert config.max_response_bytes == 1024 * 1024 * 1024
    assert config.to_dict()["max_response_bytes"] == 1024 * 1024 * 1024

    capped = SVIConfig(base_url="https://viya.example", max_response_bytes=1024)
    assert capped.to_dict()["max_response_bytes"] == 1024

    unbounded = SVIConfig(base_url="https://viya.example", max_response_bytes=None)
    assert unbounded.max_response_bytes is None
    assert unbounded.to_dict()["max_response_bytes"] is None

    for bad in (0, -1):
        with pytest.raises(SVIConfigurationError, match="max_response_bytes must be > 0"):
            SVIConfig(base_url="https://viya.example", max_response_bytes=bad)


def test_default_user_agent_includes_versions() -> None:
    """The default UA must include python and httpx2 versions."""

    ua = SVIConfig(base_url="https://viya.example").user_agent
    assert ua.startswith("sasvi/")
    assert "python/" in ua
    assert "httpx2/" in ua


def test_user_agent_override_via_constructor() -> None:
    """Operators can override the User-Agent for embedded-product identification."""

    ua = SVIConfig(base_url="https://viya.example", user_agent="my-product/1.0").user_agent
    assert ua == "my-product/1.0"


# A path-only override is refused rather than turned into a host.
@pytest.mark.parametrize("value", ["/svi-datahub", "//svi-datahub", "/", " /x "])
def test_a_relative_service_url_override_is_rejected(value: str) -> None:
    with pytest.raises(InvalidBaseURLError, match="has no host"):
        SVIConfig(base_url="https://viya.example", service_urls={"datahub": value})
    with pytest.raises(InvalidBaseURLError, match="has no host"):
        normalize_base_url(value)
    with pytest.raises(InvalidBaseURLError, match="has no host"):
        SVIConfig(base_url=value)

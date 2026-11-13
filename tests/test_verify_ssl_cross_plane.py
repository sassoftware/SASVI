# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: verify_ssl cross-plane handling.

- ``_bind_auth_base_url`` must NOT mutate the caller-supplied token
  provider in place. It must return a ``dataclasses.replace`` copy so the
  caller's reference is untouched and the TLS posture cannot propagate
  beyond the immediate ``SVIClient`` construction.
- When the data-plane ``verify_ssl=True`` but the auth provider has a
  weaker setting, the SDK must NOT silently downgrade the data plane. The
  runtime keeps ``verify_ssl=True`` and emits a WARNING.
"""

from __future__ import annotations

import logging

from sasvi._client import SVIClient, _bind_auth_base_url
from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
)
from sasvi.config import SVIConfig


def test_bind_auth_base_url_returns_replaced_provider_not_mutated() -> None:
    """``_bind_auth_base_url`` must not mutate the caller-supplied provider."""

    provider = ClientCredentialsTokenProvider(client_id="cid", client_secret="cs")
    config = SVIConfig(base_url="https://viya.example", verify_ssl="/ca/bundle.pem")
    bound = _bind_auth_base_url(provider, config)
    # Caller's reference: unchanged.
    assert provider.base_url is None
    assert provider.verify_ssl is True
    # Returned reference: bound with the new config-derived values.
    assert bound is not provider
    assert isinstance(bound, ClientCredentialsTokenProvider)
    assert bound.base_url == "https://viya.example"


def test_bind_auth_base_url_warns_on_verify_ssl_downgrade(caplog) -> None:
    """Cross-plane verify_ssl downgrade must emit a WARNING, not happen silently."""

    provider = AuthorizationCodeTokenProvider(client_id="cid")
    config = SVIConfig(base_url="https://viya.example", verify_ssl=False)
    with caplog.at_level(logging.WARNING, logger="sasvi._client"):
        bound = _bind_auth_base_url(provider, config)
    assert isinstance(bound, AuthorizationCodeTokenProvider)
    assert bound.verify_ssl is False
    assert any("verify_ssl" in record.message for record in caplog.records), (
        "Expected a WARNING on verify_ssl downgrade"
    )


def test_bind_auth_base_url_passthrough_for_static_provider() -> None:
    """``StaticTokenProvider`` has no binding fields; helper returns it unchanged."""

    provider = StaticTokenProvider(token="tok")
    config = SVIConfig(base_url="https://viya.example", verify_ssl=False)
    bound = _bind_auth_base_url(provider, config)
    # Static provider has no binding fields, so the same instance is returned.
    assert bound is provider


def test_sviclient_does_not_silently_downgrade_data_plane_verify_ssl(caplog) -> None:
    """When SVIClient(verify_ssl=True) is paired with a provider whose
    verify_ssl is False, the data plane must NOT be silently downgraded.
    """

    provider = AuthorizationCodeTokenProvider(
        client_id="cid",
        verify_ssl=False,
        prompt_for_code=lambda _: "code",
    )
    with caplog.at_level(logging.WARNING, logger="sasvi._client"):
        client = SVIClient(
            base_url="https://viya.example.test",
            auth=provider,
            verify_ssl=True,
        )
    # Data plane stays at True.
    assert client.runtime_config.verify_ssl is True
    # WARNING surfaces the misconfiguration.
    assert any(
        "differs from SVIClient verify_ssl" in record.message for record in caplog.records
    ), "Expected a WARNING when auth provider verify_ssl conflicts with data-plane"


def test_sviclient_constructor_does_not_mutate_caller_provider() -> None:
    """The caller's provider reference must remain unchanged after ``SVIClient(...)`` returns."""

    provider = ClientCredentialsTokenProvider(client_id="cid", client_secret="cs")
    SVIClient(
        base_url="https://viya.example.test",
        auth=provider,
        verify_ssl=False,
    )
    # Original provider stays at defaults.
    assert provider.base_url is None
    assert provider.token_url is None
    assert provider.verify_ssl is True

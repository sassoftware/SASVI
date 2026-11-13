# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: token-provider repr() redaction.

The four hand-written token providers must redact ``client_secret``, ``password``
and bearer ``token`` in their ``__repr__`` so notebook autorepr, ``logger.debug``
with ``%r``, and locals-capture tracebacks (Sentry / structlog / rich) never
leak credentials.
"""

from __future__ import annotations

import logging
import traceback

import pytest

from sasvi.auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    UsernamePasswordTokenProvider,
)

SENTINEL_TOKEN = "redact-me-token-S3NT1NEL"
SENTINEL_CLIENT_SECRET = "redact-me-clientsecret-S3NT1NEL"
SENTINEL_PASSWORD = "redact-me-password-S3NT1NEL"


def test_static_token_provider_repr_redacts_token() -> None:
    """``StaticTokenProvider.__repr__`` must replace the token with ``<redacted>``."""

    provider = StaticTokenProvider(token=SENTINEL_TOKEN)
    rendered = repr(provider)
    assert SENTINEL_TOKEN not in rendered
    assert "<redacted>" in rendered


def test_client_credentials_repr_redacts_client_secret() -> None:
    """``ClientCredentialsTokenProvider.__repr__`` must hide the OAuth client secret."""

    provider = ClientCredentialsTokenProvider(
        client_id="cid",
        client_secret=SENTINEL_CLIENT_SECRET,
    )
    rendered = repr(provider)
    assert SENTINEL_CLIENT_SECRET not in rendered
    assert "client_id='cid'" in rendered


def test_username_password_repr_redacts_password_and_client_secret() -> None:
    """``UsernamePasswordTokenProvider.__repr__`` must hide password and client_secret."""

    provider = UsernamePasswordTokenProvider(
        username="u",
        password=SENTINEL_PASSWORD,
        client_secret=SENTINEL_CLIENT_SECRET,
    )
    rendered = repr(provider)
    assert SENTINEL_PASSWORD not in rendered
    assert SENTINEL_CLIENT_SECRET not in rendered


def test_authorization_code_repr_redacts_client_secret() -> None:
    """``AuthorizationCodeTokenProvider.__repr__`` must hide the OAuth client secret."""

    provider = AuthorizationCodeTokenProvider(
        client_id="cid",
        client_secret=SENTINEL_CLIENT_SECRET,
    )
    rendered = repr(provider)
    assert SENTINEL_CLIENT_SECRET not in rendered


@pytest.mark.parametrize(
    "provider_factory, sentinel",
    [
        (lambda s: StaticTokenProvider(token=s), SENTINEL_TOKEN),
        (
            lambda s: ClientCredentialsTokenProvider(client_id="cid", client_secret=s),
            SENTINEL_CLIENT_SECRET,
        ),
        (
            lambda s: UsernamePasswordTokenProvider(username="u", password=s),
            SENTINEL_PASSWORD,
        ),
        (
            lambda s: AuthorizationCodeTokenProvider(client_id="cid", client_secret=s),
            SENTINEL_CLIENT_SECRET,
        ),
    ],
)
def test_provider_repr_never_contains_sentinel(provider_factory, sentinel) -> None:
    """No provider repr may contain its configured secret value, for any field."""

    provider = provider_factory(sentinel)
    assert sentinel not in repr(provider)


def test_traceback_with_capture_locals_does_not_leak_secret() -> None:
    """A traceback formatted with ``capture_locals=True`` must not leak the password.

    This is the dominant exfiltration path, and the reason the token paths drop
    ``exc_info=True``; the repr redaction is necessary for it to hold.
    """

    provider = UsernamePasswordTokenProvider(
        username="u",
        password=SENTINEL_PASSWORD,
    )

    def failing_call(provider_local: UsernamePasswordTokenProvider) -> None:
        raise RuntimeError("simulated refresh failure")

    try:
        failing_call(provider)
    except RuntimeError:
        formatted = "".join(
            traceback.TracebackException(*_capture_exc_info(), capture_locals=True).format()
        )
    assert SENTINEL_PASSWORD not in formatted


def test_logger_debug_with_repr_does_not_leak_secret(caplog) -> None:
    """``logger.debug('%r', provider)`` must not leak the secret in the captured record."""

    provider = ClientCredentialsTokenProvider(
        client_id="cid",
        client_secret=SENTINEL_CLIENT_SECRET,
    )
    logger = logging.getLogger("test_auth_repr_redaction")
    with caplog.at_level(logging.DEBUG, logger="test_auth_repr_redaction"):
        logger.debug("auth=%r", provider)
    assert SENTINEL_CLIENT_SECRET not in caplog.text


def _capture_exc_info():
    """Return ``sys.exc_info`` shaped tuple for ``TracebackException``.

    Helper kept here so ``test_traceback_with_capture_locals_does_not_leak_secret``
    reads top-down.
    """

    import sys

    return sys.exc_info()

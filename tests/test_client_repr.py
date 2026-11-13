# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: SVIClient.__repr__ + connection banner safe_url."""

from __future__ import annotations

import io
import sys

from sasvi._client import SVIClient
from sasvi.auth import StaticTokenProvider


def test_repr_strips_base_url_userinfo() -> None:
    """``repr(SVIClient(...))`` must not contain URL-embedded credentials.

    normalize_base_url rejects userinfo at construction time. To
    exercise the repr-level defense we install the userinfo URL onto the
    frozen ``runtime_config`` AFTER the constructor returns. This pins the
    safe_url-based redaction independently of the input-validation guard.
    """

    client = SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("X"),
        echo_connection=False,
    )
    # Bypass SVIConfig.__post_init__ to install a userinfo URL post-construction
    # — the input-validation guard is exercised by tests/test_config_scheme.py.
    object.__setattr__(
        client.runtime_config,
        "base_url",
        "https://user:URLCRED_SENTINEL@viya.example",
    )
    rendered = repr(client)
    assert "URLCRED_SENTINEL" not in rendered
    assert "viya.example" in rendered


def test_repr_preserves_host_for_diagnostics() -> None:
    """A normal base URL must still appear in ``repr`` for support diagnostics."""

    client = SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("X"),
        echo_connection=False,
    )
    assert "viya.example" in repr(client)


def test_connection_banner_strips_userinfo(monkeypatch) -> None:
    """Stdout banner must not contain URL-embedded credentials.

    Same construction trick as ``test_repr_strips_base_url_userinfo``
    blocks the userinfo URL at constructor time, so we install it after.
    """

    client = SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("X"),
        echo_connection=True,
    )
    object.__setattr__(
        client.runtime_config,
        "base_url",
        "https://user:BANNER_SENTINEL@viya.example",
    )
    client._connection_verified = True

    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    client._echo_connection_banner()
    written = buf.getvalue()
    assert "BANNER_SENTINEL" not in written
    assert "viya.example" in written


def test_connection_banner_omitted_when_not_verified() -> None:
    """The banner must not print before ``verify_connection`` succeeds."""

    client = SVIClient(
        base_url="https://viya.example",
        auth=StaticTokenProvider("X"),
        echo_connection=True,
    )
    buf = io.StringIO()
    sys_stdout_was = sys.stdout
    try:
        sys.stdout = buf
        client._echo_connection_banner()
    finally:
        sys.stdout = sys_stdout_was
    assert buf.getvalue() == ""

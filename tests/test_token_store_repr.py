# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""CachedToken must never surface token material in ``repr()``.

The dataclass persists real token strings via ``to_dict``/``from_dict`` (i.e.
``asdict``), but ``repr()`` — which reaches logs, tracebacks, and debuggers —
must redact ``access_token``. The cache no longer stores ``refresh_token``.
"""

from __future__ import annotations

from dataclasses import asdict

from sasvi.cli.token_store import CachedToken


def _sample() -> CachedToken:
    return CachedToken(
        access_token="SENTINEL-ACCESS-TOKEN-abc123",
        expires_at=1_700_000_030.0,
        base_url="https://example.sas.com",
        client_id="svi-cli",
        obtained_at=1_700_000_000.0,
        verify_ssl=False,
    )


def test_repr_does_not_leak_token_material() -> None:
    # Token material must never appear in repr()/logs/tracebacks.
    token = _sample()
    text = repr(token)
    assert "SENTINEL-ACCESS-TOKEN-abc123" not in text
    # Non-secret fields are still useful for debugging.
    assert "svi-cli" in text
    assert "example.sas.com" in text


def test_persistence_preserves_real_values() -> None:
    # Redaction is repr-only; serialization must keep the real values.
    token = _sample()
    data = asdict(token)
    assert data["access_token"] == "SENTINEL-ACCESS-TOKEN-abc123"
    assert "refresh_token" not in data

    restored = CachedToken(
        access_token=str(data["access_token"]),
        expires_at=float(data["expires_at"]),
        base_url=str(data["base_url"]),
        client_id=str(data["client_id"]),
        obtained_at=float(data["obtained_at"]),
        verify_ssl=bool(data["verify_ssl"]),
    )
    assert restored == token
    assert restored.verify_ssl is False
    assert restored.access_token == "SENTINEL-ACCESS-TOKEN-abc123"

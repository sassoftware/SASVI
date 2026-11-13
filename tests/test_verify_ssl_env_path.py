# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SASVI_VERIFY_SSL names a CA bundle path, not only a boolean."""

from __future__ import annotations

from pathlib import Path

import certifi
import pytest

from sasvi import SVIClient
from sasvi.auth import ClientCredentialsTokenProvider, StaticTokenProvider
from sasvi.config import verify_ssl_from_env
from sasvi.errors import SVIConfigurationError

_BASE = "https://viya.example.test"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("true", True), ("1", True), (" Yes ", True), ("on", True)]
    + [("false", False), ("0", False), ("NO", False), ("off", False)],
)
def test_boolean_words_still_parse(monkeypatch, raw: str, expected: bool) -> None:
    monkeypatch.setenv("SASVI_VERIFY_SSL", raw)

    assert verify_ssl_from_env() is expected


def test_unset_returns_the_default(monkeypatch) -> None:
    monkeypatch.delenv("SASVI_VERIFY_SSL", raising=False)

    assert verify_ssl_from_env() is True
    assert verify_ssl_from_env(default=False) is False


def test_an_existing_bundle_file_is_returned_as_a_path(monkeypatch, tmp_path: Path) -> None:
    bundle = tmp_path / "ca.pem"
    bundle.write_text("placeholder")
    monkeypatch.setenv("SASVI_VERIFY_SSL", f"  {bundle}  ")

    assert verify_ssl_from_env() == str(bundle)


def test_an_existing_certificate_directory_is_returned(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SASVI_VERIFY_SSL", str(tmp_path))

    assert verify_ssl_from_env() == str(tmp_path)


def test_a_home_relative_path_is_expanded(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / "ca.pem").write_text("placeholder")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SASVI_VERIFY_SSL", "~/ca.pem")

    assert verify_ssl_from_env() == str(tmp_path / "ca.pem")


@pytest.mark.parametrize("raw", ["flase", "maybe", "", "   ", "/no/such/ca.pem"])
def test_anything_else_raises_and_never_falls_back(monkeypatch, raw: str) -> None:
    # A typo must not quietly become `true` (default store) or `false` (no checks).
    monkeypatch.setenv("SASVI_VERIFY_SSL", raw)

    with pytest.raises(SVIConfigurationError, match="must be a boolean") as excinfo:
        verify_ssl_from_env()
    assert "SASVI_VERIFY_SSL" in str(excinfo.value)
    assert "CA bundle" in str(excinfo.value)


def test_from_env_uses_the_bundle_for_the_client(monkeypatch) -> None:
    monkeypatch.setenv("SASVI_VERIFY_SSL", certifi.where())

    with SVIClient.from_env(base_url=_BASE, auth=StaticTokenProvider("t")) as client:
        assert client.runtime_config.verify_ssl == certifi.where()


def test_from_env_hands_the_bundle_to_the_env_credential_provider(monkeypatch) -> None:
    # The SAS Logon calls must trust the same CA as the API calls.
    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("SASVI_CLIENT_ID", "client-id")
    monkeypatch.setenv("SASVI_CLIENT_SECRET", "Fict1onal")
    monkeypatch.setenv("SASVI_VERIFY_SSL", certifi.where())

    with SVIClient.from_env(base_url=_BASE) as client:
        assert isinstance(client.auth, ClientCredentialsTokenProvider)
        assert client.auth.verify_ssl == certifi.where()


def test_from_env_rejects_a_missing_bundle(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SASVI_VERIFY_SSL", str(tmp_path / "missing.pem"))

    with pytest.raises(SVIConfigurationError, match="missing.pem"):
        SVIClient.from_env(base_url=_BASE, auth=StaticTokenProvider("t"))


def test_an_explicit_override_still_skips_the_variable(monkeypatch) -> None:
    monkeypatch.setenv("SASVI_VERIFY_SSL", "/no/such/ca.pem")

    with SVIClient.from_env(
        base_url=_BASE, auth=StaticTokenProvider("t"), verify_ssl=True
    ) as client:
        assert client.runtime_config.verify_ssl is True

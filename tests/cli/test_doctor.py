# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx2

from sasvi.auth import StaticTokenProvider


def test_doctor_no_env_reports_failures(cli_runner, sasvi_app):
    """With no SASVI_* env vars, the env checks must fail and later checks SKIP."""

    result = cli_runner.invoke(sasvi_app, ["doctor"])
    assert result.exit_code == 1, result.output
    assert "env-base-url" in result.output
    assert "FAIL" in result.output


def test_doctor_json_shape(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])
    assert result.exit_code == 1, result.output
    payload = json.loads(result.stdout)["data"]
    assert isinstance(payload, list)
    names = {row["name"] for row in payload}
    expected = {
        "env-base-url",
        "env-auth",
        "tls",
        "auth-acquire",
        "connection",
        "identity",
        "compat",
        "spec-manifest",
    }
    assert expected <= names


def test_doctor_spec_manifest_is_offline_and_lists_versions(cli_runner, sasvi_app):
    """The spec-manifest row must PASS with no env/network at all."""

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])
    payload = json.loads(result.stdout)["data"]
    row = next(row for row in payload if row["name"] == "spec-manifest")
    assert row["status"] == "PASS"
    # Every generated service appears with its spec version.
    for token in ("alerts v", "datahub v", "sand v", "workflows v", "generator "):
        assert token in row["detail"], row["detail"]


def test_doctor_spec_manifest_failure_is_a_row_not_a_crash(cli_runner, sasvi_app, monkeypatch):
    """A missing/broken manifest must surface as a FAIL row, never a traceback."""

    import sys

    import sasvi._generated as generated_pkg

    # Make `from sasvi._generated import _manifest` fail like a broken install.
    monkeypatch.delattr(generated_pkg, "_manifest", raising=False)
    monkeypatch.setitem(sys.modules, "sasvi._generated._manifest", None)

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])
    assert result.exit_code == 1
    payload = json.loads(result.stdout)["data"]
    row = next(row for row in payload if row["name"] == "spec-manifest")
    assert row["status"] == "FAIL"
    assert "manifest unavailable" in row["detail"]


def test_doctor_with_env_and_stubbed_client(cli_runner, sasvi_app, monkeypatch, configured_env):
    """When env + client + identity succeed, doctor exits 0."""

    from sasvi.cli import client as cli_client

    class _Response:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, Any]:
            return {"name": "test.user", "id": "test.user"}

    class _Custom:
        def get(self, _path: str) -> _Response:
            return _Response()

    from sasvi import SVIConfig

    class _Client:
        # `describe_connection` reads these two, so the stub carries real ones.
        auth = StaticTokenProvider("tk-" + "x" * 30)
        runtime_config = SimpleNamespace(base_url="https://viya.example.com", verify_ssl=True)
        custom = _Custom()
        # The TLS probe borrows the client's configuration.
        runtime_config = SVIConfig(
            base_url="https://viya.example.com",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(lambda _r: httpx2.Response(200))},
        )

        def verify_connection(self) -> None:
            return None

        def close(self) -> None:
            return None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _Client(), raising=True)
    result = cli_runner.invoke(sasvi_app, ["doctor"])
    assert result.exit_code == 0, result.output
    for token in (
        "env-base-url",
        "env-auth",
        "tls",
        "source",
        "auth-acquire",
        "connection",
        "identity",
    ):
        assert token in result.output
    assert "PASS" in result.output


def test_doctor_with_tls_failure(cli_runner, sasvi_app, cli_transport):
    def _boom(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("nope", request=request)

    cli_transport.handler = _boom

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])
    assert result.exit_code == 1, result.output
    payload = json.loads(result.stdout)["data"]
    tls_row = next(row for row in payload if row["name"] == "tls")
    assert tls_row["status"] == "FAIL"
    assert "connect error" in tls_row["detail"]


def test_whoami_uses_custom_get(cli_runner, sasvi_app, monkeypatch, configured_env):
    from sasvi.cli import client as cli_client

    captured: list[str] = []

    class _Response:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, Any]:
            return {"id": "test.user", "name": "Test User"}

    class _Custom:
        def get(self, path: str) -> _Response:
            captured.append(path)
            return _Response()

    class _Client:
        custom = _Custom()

        def close(self) -> None:
            return None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _Client(), raising=True)

    result = cli_runner.invoke(sasvi_app, ["--json", "whoami"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["id"] == "test.user"
    assert captured == ["/identities/users/@currentUser"]


def test_whoami_handles_missing_identity_endpoint(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    from sasvi.cli import client as cli_client

    class _Response:
        status_code = 404

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, Any]:
            return {}

    class _Custom:
        def get(self, _path: str) -> _Response:
            return _Response()

    class _Client:
        custom = _Custom()

        def close(self) -> None:
            return None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _Client(), raising=True)

    result = cli_runner.invoke(sasvi_app, ["whoami"])
    # The exit code follows the status, so a 404 is "not found".
    assert result.exit_code == 4, result.output
    assert "identities" in result.stderr or "identities" in result.output


def test_doctor_base_url_matches_client_normalization(monkeypatch):
    """Doctor judges SASVI_BASE_URL exactly as SVIClient does.

    A bare host is valid for the client (normalized to https://), so it must
    PASS; a URL the client refuses (embedded credentials) must FAIL without
    echoing the credentials.
    """
    from sasvi.cli.commands.doctor import CheckStatus, _check_base_url
    from sasvi.settings import resolve_settings

    def check(url: str) -> Any:
        return _check_base_url(resolve_settings(environ={"SASVI_BASE_URL": url}))

    result = check("viya.example.test")
    assert result.status is CheckStatus.PASS
    assert result.detail == "https://viya.example.test"

    assert check("https://viya.example.test/").status is CheckStatus.PASS

    refused = check("https://user:hunter2@viya.example.test")
    assert refused.status is CheckStatus.FAIL
    assert "hunter2" not in refused.detail

    assert check("ftp://viya.example.test").status is CheckStatus.FAIL


def _stub_client_answering(status: int, payload: dict[str, Any] | None = None) -> Any:
    """A client whose identity endpoint answers ``status``; everything else passes."""
    from sasvi import SVIConfig

    class _Response:
        status_code = status

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, Any]:
            return payload or {}

    class _Custom:
        def get(self, _path: str) -> _Response:
            return _Response()

    class _Client:
        auth = StaticTokenProvider("tk-" + "x" * 30)
        custom = _Custom()
        runtime_config = SVIConfig(
            base_url="https://viya.example.com",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(lambda _r: httpx2.Response(200))},
        )

        def verify_connection(self) -> None:
            return None

        def close(self) -> None:
            return None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    return _Client()


def test_doctor_reports_a_401_from_the_identity_endpoint_as_a_failure(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    """A 401 was SKIP "identity endpoint unavailable" and the doctor passed."""
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _stub_client_answering(401))

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    assert result.exit_code == 1, result.output
    row = next(row for row in json.loads(result.stdout)["data"] if row["name"] == "identity")
    assert row["status"] == "FAIL"
    assert "401" in row["detail"] and "rejected" in row["detail"]


def test_doctor_still_skips_the_identity_row_on_404(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _stub_client_answering(404))

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    assert result.exit_code == 0, result.output
    row = next(row for row in json.loads(result.stdout)["data"] if row["name"] == "identity")
    assert row["status"] == "SKIP"


def test_doctor_env_auth_does_not_count_a_cached_login_for_another_origin(
    cli_runner, sasvi_app, monkeypatch, _redirect_token_store
):
    """Env-auth said PASS "cached login" two rows above auth-acquire FAIL."""
    import time

    from sasvi.cli import token_store

    token_store.save(
        token_store.CachedToken(
            access_token="cached-" + "x" * 30,
            expires_at=time.time() + 3600,
            base_url="https://a.example.com",
            client_id="sas.cli",
            obtained_at=time.time(),
        ),
        _redirect_token_store,
    )
    monkeypatch.setenv("SASVI_BASE_URL", "https://b.example.com")

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    assert result.exit_code == 1, result.output
    row = next(row for row in json.loads(result.stdout)["data"] if row["name"] == "env-auth")
    assert row["status"] == "FAIL"
    assert "another host" in row["detail"]
    acquire = next(
        row for row in json.loads(result.stdout)["data"] if row["name"] == "auth-acquire"
    )
    assert acquire["status"] == "SKIP"

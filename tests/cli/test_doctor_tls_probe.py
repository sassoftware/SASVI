# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi doctor` probes TLS through the SDK's own client construction.

The probe called `httpx2.head(base_url, verify=...)` directly. It read
`SASVI_VERIFY_SSL` and nothing else, so a CA bundle, a proxy or any other HTTPX
argument the SDK client was built with did not apply, and the `tls` row could
fail, or pass, where the SDK did the opposite.
"""

from __future__ import annotations

import json
import ssl
from typing import Any

import httpx2
import pytest

from .conftest import CLI_TRANSPORT_TOKEN


@pytest.fixture(autouse=True)
def _no_bare_httpx(monkeypatch: pytest.MonkeyPatch) -> None:
    def _refuse(*_args: Any, **_kwargs: Any) -> httpx2.Response:
        raise AssertionError("sasvi doctor must not call httpx2.head on the bare module")

    monkeypatch.setattr(httpx2, "head", _refuse)


def _row(result: Any, name: str) -> dict[str, Any]:
    rows = json.loads(result.stdout)["data"]
    return next(row for row in rows if row["name"] == name)


def _heads(cli_transport: Any) -> list[httpx2.Request]:
    return [request for request in cli_transport.requests if request.method == "HEAD"]


def test_the_probe_uses_the_transport_the_sdk_client_was_built_with(
    cli_runner, sasvi_app, cli_transport
) -> None:
    cli_transport.route("HEAD", "/", status=200)

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    row = _row(result, "tls")
    assert row["status"] == "PASS", row
    heads = _heads(cli_transport)
    assert len(heads) == 1
    assert heads[0].url.host == "viya.example.test"
    # The probe is unauthenticated: the token never rides on it.
    assert "Authorization" not in heads[0].headers
    assert CLI_TRANSPORT_TOKEN not in result.stdout


def test_a_tls_failure_is_reported_after_one_attempt(cli_runner, sasvi_app, cli_transport) -> None:
    def _handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "HEAD":
            try:
                raise ssl.SSLCertVerificationError("self-signed certificate in certificate chain")
            except ssl.SSLError:
                raise httpx2.ConnectError("handshake failed", request=request)  # noqa: B904
        return httpx2.Response(404)

    cli_transport.handler = _handler

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    row = _row(result, "tls")
    assert row["status"] == "FAIL"
    assert "TLS" in row["detail"]
    assert len(_heads(cli_transport)) == 1


def test_a_gateway_error_is_not_retried(cli_runner, sasvi_app, cli_transport) -> None:
    cli_transport.route("HEAD", "/", status=503)

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    row = _row(result, "tls")
    assert row["status"] == "FAIL"
    assert "503" in row["detail"]
    assert len(_heads(cli_transport)) == 1


def test_the_probe_runs_without_any_auth_configured(
    cli_runner, sasvi_app, cli_transport, monkeypatch
) -> None:
    monkeypatch.delenv("SASVI_ACCESS_TOKEN")
    cli_transport.route("HEAD", "/", status=401)

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    assert _row(result, "env-auth")["status"] == "FAIL"
    row = _row(result, "tls")
    assert row["status"] == "PASS", row
    assert "401" in row["detail"]


def test_the_probe_takes_its_trust_from_the_client_config(
    cli_runner, sasvi_app, cli_transport, monkeypatch
) -> None:
    from sasvi.cli.commands import doctor as doctor_cmd

    seen: list[Any] = []
    real = doctor_cmd.CustomEndpointClient

    def _recording(*, config: Any, token_provider: Any = None) -> Any:
        seen.append((config, token_provider))
        return real(config=config, token_provider=token_provider)

    monkeypatch.setattr(doctor_cmd, "CustomEndpointClient", _recording)
    monkeypatch.setenv("SASVI_VERIFY_SSL", "false")
    monkeypatch.setenv("SASVI_TIMEOUT", "7")
    cli_transport.route("HEAD", "/", status=200)

    result = cli_runner.invoke(sasvi_app, ["--json", "doctor"])

    assert _row(result, "tls")["status"] == "PASS"
    config, token_provider = seen[0]
    assert token_provider is None
    assert config.verify_ssl is False
    assert config.timeout == 7.0
    assert config.max_retries == 0
    assert "transport" in config.sync_httpx_args

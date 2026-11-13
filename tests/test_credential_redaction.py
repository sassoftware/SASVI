# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Credentials stay out of logs, diagnostics and CLI output.

Three leaks: body logging returned malformed JSON verbatim, `sasvi auth status`
showed the first four and last two characters of a password or client secret,
and `SVIConfig` repr/to_dict printed cookies, an auth tuple, a proxy URL's
password and a token in the base URL's query string.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx2
import pytest
from typer.testing import CliRunner

from sasvi import SVIClient, SVIConfig
from sasvi._logging import render_request_body, render_response_body
from sasvi.auth import StaticTokenProvider
from sasvi.cli.app import app
from sasvi.errors import InvalidBaseURLError

CANARY = "Fict1onalSecret9"


def test_a_malformed_json_request_body_is_not_logged() -> None:
    rendered = render_request_body(
        {"content": f'{{"password": "{CANARY}"'.encode()},
        headers={"Content-Type": "application/json"},
        url="https://viya.example/x",
        service_name="custom",
        limit=1000,
    )
    assert rendered is not None
    assert CANARY not in rendered


def test_a_json_shaped_text_response_is_redacted() -> None:
    response = httpx2.Response(
        500,
        headers={"Content-Type": "text/plain"},
        content=f'error echo: {{"client_secret": "{CANARY}", "user": "u"}}'.encode(),
    )
    rendered = render_response_body(response, limit=1000)
    assert rendered is not None
    assert CANARY not in rendered
    assert '"user": "u"' in rendered


def test_body_logging_end_to_end_never_logs_the_canary(caplog: pytest.LogCaptureFixture) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            400,
            headers={"Content-Type": "application/json"},
            content=b'{"password": "' + CANARY.encode(),
        )

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example",
        max_retries=0,
        log_http=True,
        log_http_request_body=True,
        log_http_response_body=True,
        sync_httpx_args={"transport": transport},
    )
    with (
        caplog.at_level(logging.DEBUG, logger="sasvi"),
        SVIClient(config=config, auth=StaticTokenProvider("t")) as client,
    ):
        client.custom.put(
            "/x",
            content=f'{{"password": "{CANARY}"'.encode(),
            headers={"Content-Type": "application/json"},
        )
    assert CANARY not in caplog.text


def test_auth_status_never_shows_part_of_a_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / ".config"))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SASVI_BASE_URL", "https://viya.example")
    monkeypatch.setenv("SASVI_USERNAME", "analyst")
    monkeypatch.setenv("SASVI_PASSWORD", CANARY)
    monkeypatch.setenv("SASVI_CLIENT_ID", "sasvi")
    monkeypatch.setenv("SASVI_CLIENT_SECRET", "Secr3tValue1276")
    for mode in (["--json"], []):
        output = CliRunner().invoke(app, [*mode, "auth", "status"]).output
        # The old redaction showed the first four and last two characters.
        assert CANARY[:4] not in output
        assert f"…{CANARY[-2:]}" not in output
        assert "Secr" not in output
    payload = json.loads(CliRunner().invoke(app, ["--json", "auth", "status"]).stdout)
    assert json.dumps(payload).count("<set>") >= 2


def test_config_snapshot_redacts_cookies_auth_and_proxy_credentials() -> None:
    config = SVIConfig(
        base_url="https://viya.example",
        sync_httpx_args={
            "cookies": {"session": CANARY},
            "auth": ("user", CANARY),
            "proxy": f"http://user:{CANARY}@proxy.example:3128",
        },
        async_httpx_args={"proxy": httpx2.Proxy(f"http://user:{CANARY}@proxy.example:3128")},
    )
    assert CANARY not in repr(config)
    assert CANARY not in json.dumps(config.to_dict(), default=str)
    assert config.to_dict()["sync_httpx_args"]["proxy"] == "http://proxy.example:3128"


def test_config_snapshot_redacts_a_token_in_the_base_url_query() -> None:
    config = SVIConfig(base_url=f"https://viya.example/?access_token={CANARY}&tenant=a")
    snapshot = config.to_dict()
    assert CANARY not in json.dumps(snapshot)
    assert "tenant=a" in str(snapshot["base_url"])


def test_a_rejected_base_url_does_not_echo_its_credentials() -> None:
    with pytest.raises(InvalidBaseURLError) as excinfo:
        SVIConfig(base_url=f"ftp://user:{CANARY}@viya.example")
    assert CANARY not in str(excinfo.value)


def test_provider_to_dict_is_json_serializable_with_an_ssl_context() -> None:
    # C14-6: to_dict() documents a JSON-serializable snapshot.
    import json
    import ssl

    from sasvi.auth import ClientCredentialsTokenProvider

    provider = ClientCredentialsTokenProvider(
        client_id="c", client_secret="Fict1onal", verify_ssl=ssl.create_default_context()
    )
    snapshot = provider.to_dict()
    assert snapshot["verify_ssl"] == "<SSLContext>"
    assert "Fict1onal" not in json.dumps(snapshot)

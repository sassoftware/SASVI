# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``--verbose`` prints the HTTP trace it promises.

``-v`` only set ``SASVI_LOG_HTTP`` and ``SASVI_LOG_LEVEL``. Nothing in the CLI
attached a log handler, so the records went nowhere while the docs and the
CLI's own error hints sent users to ``--verbose``.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from tests.cli.conftest import CLI_TRANSPORT_TOKEN, CliTransport


def _route_refs(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-datahub/admin/lists",
        json={"count": 1, "items": [{"id": 1, "name": "colors", "label": "Colors"}]},
    )


def _verbose_handlers() -> list[logging.Handler]:
    return [
        handler
        for handler in logging.getLogger("sasvi").handlers
        if getattr(handler, "sasvi_cli_verbose", False)
    ]


def test_verbose_prints_request_lines_on_stderr_and_keeps_stdout_json(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route_refs(cli_transport)

    result = cli_runner.invoke(sasvi_app, ["--json", "--verbose", "refs", "list"])

    assert result.exit_code == 0, result.output
    assert "HTTP request GET /admin/lists service=datahub" in result.stderr
    assert "HTTP response GET /admin/lists status=200" in result.stderr
    assert json.loads(result.stdout)["data"][0]["name"] == "colors"


def test_verbose_never_prints_the_credential(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.route("GET", "/svi-datahub/ping", json={"ok": True})

    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "--verbose",
            "raw",
            "request",
            "/svi-datahub/ping",
            "--query",
            "access_token=query-secret-123",
            "--data",
            '{"password": "body-secret-456"}',
            "-X",
            "GET",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "HTTP request GET" in result.stderr
    # The request did carry all three.
    (request,) = cli_transport.requests
    assert request.headers["authorization"] == f"Bearer {CLI_TRANSPORT_TOKEN}"
    assert "query-secret-123" in str(request.url)
    for secret in (CLI_TRANSPORT_TOKEN, "Bearer", "query-secret-123", "body-secret-456"):
        assert secret not in result.stderr
    assert json.loads(result.stdout)["data"] == {"ok": True}


def test_without_verbose_nothing_is_traced(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route_refs(cli_transport)

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "list"])

    assert result.exit_code == 0, result.output
    assert result.stderr == ""
    assert _verbose_handlers() == []


def test_verbose_attaches_one_handler_however_often_it_runs(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route_refs(cli_transport)

    cli_runner.invoke(sasvi_app, ["--verbose", "--json", "refs", "list"])
    result = cli_runner.invoke(sasvi_app, ["-v", "--json", "refs", "list"])

    assert len(_verbose_handlers()) == 1
    assert result.stderr.count("HTTP request GET") == 1


def test_verbose_traces_a_failed_request(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.fail_all(400, "tenant refused")

    result = cli_runner.invoke(sasvi_app, ["--json", "-v", "refs", "list"])

    assert result.exit_code != 0
    assert "HTTP request GET" in result.stderr
    assert "status=400" in result.stderr
    # The error document is still the last line and still parses.
    assert json.loads(result.stderr.strip().splitlines()[-1])["error"]["message"]

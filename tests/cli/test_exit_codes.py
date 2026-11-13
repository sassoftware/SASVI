# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Exit codes follow the HTTP status, whatever service raised it.

``_classify`` keyed on the exception family only. A tenant 401 exited 1 with no
hint from one command and 4 from another, and a 403 or a 409 looked like any
other failure to a script.
"""

from __future__ import annotations

import json
from typing import Any

import httpx2
import pytest

from sasvi.cli.context import CLIContext, OutputMode
from sasvi.cli.errors import CLIAbort, _classify, install_error_boundary
from sasvi.errors import (
    AdminConflictError,
    AdminOperationError,
    AuthConfigurationError,
    AuthServiceUnavailableError,
    DeadlineExceededError,
    DocumentNotFoundError,
    DocumentOperationError,
    InvalidBaseURLError,
    MalformedResponseError,
    NetworkError,
    SearchOperationError,
    ServiceUnreachableError,
    SVIConfigurationError,
    SVIError,
    TLSError,
    WorkflowOperationError,
    WorkflowStateError,
)
from tests.cli.conftest import CliTransport

# One command per SDK error family, plus the two that speak raw HTTP.
_COMMANDS: dict[str, list[str]] = {
    "admin-datahub": ["entity", "list"],
    "admin-sand": ["index", "version"],
    "admin-transport": ["config", "export", "full.zip"],
    "reference-lists": ["refs", "list"],
    "document": ["doc", "get", "person", "1"],
    "alert": ["alert", "list"],
    "search": ["search", "person", "ada"],
    "workflow": ["workflow", "definitions", "list"],
    "raw": ["raw", "get", "/svi-datahub/ping"],
    "whoami": ["whoami"],
}

# 5xx is left out: the SDK retries it with backoff, which only slows the test.
_STATUSES: dict[int, int] = {400: 1, 401: 2, 403: 5, 404: 4, 409: 6, 412: 6, 422: 1}


@pytest.mark.parametrize("status", list(_STATUSES), ids=[f"http-{s}" for s in _STATUSES])
@pytest.mark.parametrize("family", list(_COMMANDS), ids=[f"family-{f}" for f in _COMMANDS])
def test_exit_code_follows_the_http_status(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, family: str, status: int
) -> None:
    cli_transport.fail_all(status, "tenant says no")

    result = cli_runner.invoke(sasvi_app, ["--json", *_COMMANDS[family]])

    expected = _STATUSES[status]
    assert cli_transport.requests, "the command never reached the tenant"
    assert result.exit_code == expected, result.output
    payload = json.loads(result.stderr)["error"]
    assert payload["exit_code"] == expected
    # `documents.get` reports a 404 as `None`, so the command names the miss
    # itself and has no status to pass on.
    assert payload["status"] == (None if (family, status) == ("document", 404) else status)
    assert payload["message"]
    if status == 401:
        assert "sasvi auth login" in payload["hint"]


def test_human_mode_shows_the_login_hint_on_401(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.fail_all(401, "token expired")

    result = cli_runner.invoke(sasvi_app, ["alert", "list"])

    assert result.exit_code == 2
    assert "sasvi auth login" in result.stderr


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (AuthConfigurationError("no credentials"), 2),
        # A SAS Logon outage is unreachable, not a bad credential; a bad
        # SASVI_* value or base URL is a usage error, not an HTTP failure.
        (AuthServiceUnavailableError("logon 503", status_code=503), 3),
        (SVIConfigurationError("SASVI_VERIFY_SSL=maybe"), 2),
        (InvalidBaseURLError("http:// needs the opt-in"), 2),
        (DocumentOperationError("nope", status_code=401), 2),
        (AdminOperationError("nope", status_code=401), 2),
        (SearchOperationError("nope", status_code=403), 5),
        (AdminOperationError("nope", status_code=404), 4),
        (DocumentNotFoundError("gone"), 4),
        (WorkflowOperationError("nope", status_code=409), 6),
        (AdminConflictError("nope", status_code=412), 6),
        (WorkflowStateError("already suspended"), 6),
        (NetworkError("connection reset"), 3),
        (ServiceUnreachableError("no route"), 3),
        (TLSError("bad certificate"), 3),
        (DeadlineExceededError("too slow"), 1),
        (MalformedResponseError("not json", status_code=200), 1),
        (AdminOperationError("nope", status_code=500), 1),
        (AdminOperationError("no status"), 1),
        (SVIError("plain"), 1),
        (CLIAbort("usage", exit_code=2), 2),
        (RuntimeError("bug"), 70),
        (ValueError("bug"), 70),
    ],
    ids=lambda value: type(value).__name__ if isinstance(value, BaseException) else f"exit-{value}",
)
def test_classification_table(exc: BaseException, expected: int) -> None:
    assert _classify(exc).exit_code == expected


def test_raw_httpx_status_error_is_classified_by_status() -> None:
    request = httpx2.Request("GET", "https://viya.example.test/x")
    exc = httpx2.HTTPStatusError(
        "boom", request=request, response=httpx2.Response(403, request=request)
    )

    classified = _classify(exc)

    assert (classified.exit_code, classified.status) == (5, 403)


def test_json_error_document_carries_status_and_exit_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ctx = CLIContext(output_mode=OutputMode.JSON)

    def _command() -> None:
        raise AdminOperationError("locked", status_code=409)

    with pytest.raises(SystemExit) as excinfo:
        install_error_boundary(_command, lambda: ctx)()

    assert excinfo.value.code == 6
    payload = json.loads(capsys.readouterr().err)["error"]
    assert payload["message"] == "locked"
    assert payload["status"] == 409
    assert payload["exit_code"] == 6
    assert payload["hint"]


def test_json_error_document_has_a_null_status_without_http(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ctx = CLIContext(output_mode=OutputMode.JSON)

    def _command() -> None:
        raise CLIAbort("bad flag", exit_code=2)

    with pytest.raises(SystemExit):
        install_error_boundary(_command, lambda: ctx)()

    assert json.loads(capsys.readouterr().err)["error"] == {
        "message": "bad flag",
        "status": None,
        "exit_code": 2,
    }


def test_a_logon_outage_keeps_its_status_and_does_not_say_log_in_again() -> None:
    """The credential was never rejected, so the hint must not send the user to rotate it."""
    found = _classify(
        AuthServiceUnavailableError("SAS Logon unavailable (HTTP 503)", status_code=503)
    )

    assert found.exit_code == 3
    assert found.status == 503
    assert found.hint is not None
    assert "sasvi auth login" not in found.hint
    assert "--verbose" not in found.hint


@pytest.mark.parametrize(
    "exc",
    [SVIConfigurationError("SASVI_TIMEOUT=abc"), InvalidBaseURLError("plaintext http")],
    ids=["config", "base-url"],
)
def test_a_configuration_error_exits_2_without_the_http_trace_hint(exc: SVIError) -> None:
    """Nothing was sent, so 'see the full HTTP trace' pointed at nothing."""
    found = _classify(exc)

    assert found.exit_code == 2
    assert found.status is None
    assert found.hint is not None
    assert "--verbose" not in found.hint
    assert "SASVI_" in found.hint


def test_a_bad_env_value_exits_2_end_to_end(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SASVI_VERIFY_SSL", "maybe")

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "list"])

    assert result.exit_code == 2, result.output
    payload = json.loads(result.stderr)["error"]
    assert payload["exit_code"] == 2
    assert "--verbose" not in payload["hint"]
    assert cli_transport.calls == []


def test_the_tls_hint_offers_a_ca_bundle_before_disabling_checks() -> None:
    """The hint sent private-CA tenants straight to SASVI_VERIFY_SSL=false."""
    hint = _classify(TLSError("bad certificate")).hint

    assert "CA bundle" in hint
    assert hint.index("CA bundle") < hint.index("SASVI_VERIFY_SSL=false")

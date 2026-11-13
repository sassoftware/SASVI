# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A failed bundle import keeps the failure's type and its uncertainty.

``import_bundle`` caught ``Exception`` and raised
``ConfigurationImportError(str(exc))``. The HTTP status, the server error code
and the details were gone, ``except NetworkError`` no longer fired, and a
timeout on the configuration POST lost ``outcome_unknown``: the one fact that
says whether resending is safe. A programming error was wrapped the same way.
"""

from __future__ import annotations

import io
import pickle
import zipfile
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.admin import ConfigurationBundle, ConfigurationImportResult
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    AdminOperationError,
    ConfigurationImportError,
    MalformedResponseError,
    NetworkError,
    ServiceUnreachableError,
)


def _alerts_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.json", "{}")
    return buffer.getvalue()


def _bundle() -> ConfigurationBundle:
    return ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=_alerts_zip())


def _client(alerts: Any) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if "svi-sand" in request.url.path:
            return httpx2.Response(200)
        if request.url.path.endswith("/svi-alert/config"):
            outcome = alerts(request)
            assert isinstance(outcome, httpx2.Response)
            return outcome
        return httpx2.Response(404, json={})

    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("t"),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


def _read_timeout(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("slow", request=request)


def _connect_error(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ConnectError("refused", request=request)


def test_a_timeout_is_still_a_network_error_and_says_the_outcome_is_unknown() -> None:
    client = _client(_read_timeout)

    with pytest.raises(NetworkError) as caught:
        client.admin.config.import_bundle(_bundle())

    error = caught.value
    assert not isinstance(error, ConfigurationImportError)
    assert error.outcome_unknown is True
    result = error.result
    assert isinstance(result, ConfigurationImportResult)
    assert result.success is False
    assert result.sand is not None and result.sand.success is True
    assert result.alerts is not None
    assert result.alerts.success is False
    assert result.alerts.pending is True
    assert "may have been applied" in (result.alerts.message or "")


def test_a_request_that_never_left_is_a_plain_failure() -> None:
    client = _client(_connect_error)

    with pytest.raises(ServiceUnreachableError) as caught:
        client.admin.config.import_bundle(_bundle())

    assert caught.value.outcome_unknown is False
    result = caught.value.result
    assert isinstance(result, ConfigurationImportResult)
    assert result.alerts is not None
    assert result.alerts.pending is False
    assert result.alerts.success is False


def test_an_unreadable_success_body_is_still_a_malformed_response_error() -> None:
    client = _client(lambda request: httpx2.Response(200, content=b"<html>not json</html>"))

    with pytest.raises(MalformedResponseError) as caught:
        client.admin.config.import_bundle(_bundle())

    result = caught.value.result
    assert isinstance(result, ConfigurationImportResult)
    assert result.sand is not None and result.sand.success is True
    assert result.alerts is not None and result.alerts.pending is True


def test_a_rejected_component_keeps_status_code_and_details() -> None:
    body = {
        "errorCode": 4711,
        "message": "bad package",
        "details": ["entry a.json is not a scenario"],
        "httpStatusCode": 400,
    }
    client = _client(lambda request: httpx2.Response(400, json=body))

    with pytest.raises(ConfigurationImportError) as caught:
        client.admin.config.import_bundle(_bundle())

    error = caught.value
    assert error.status_code == 400
    assert error.details == ("entry a.json is not a scenario",)
    assert error.outcome_unknown is False
    assert isinstance(error.__cause__, AdminOperationError)
    assert error.remediation == error.__cause__.remediation
    assert error.result.alerts.success is False
    assert error.result.alerts.pending is False
    assert error.result.alerts.status_code == 400


def test_a_rejected_component_keeps_the_server_error_code() -> None:
    client = _client(lambda request: httpx2.Response(200, json={}))
    alerts_api = cast(Any, client.api.alerts)

    def rejected(**_: Any) -> Any:
        raise AdminOperationError("bad package", status_code=409, error_code="VI-4711")

    alerts_api.create_handle_import_detailed = rejected

    with pytest.raises(ConfigurationImportError) as caught:
        client.admin.config.import_bundle(_bundle())

    assert (caught.value.status_code, caught.value.error_code) == (409, "VI-4711")


def test_a_programming_error_is_not_dressed_up_as_an_import_failure() -> None:
    client = _client(lambda request: httpx2.Response(200, json={}))
    alerts_api = cast(Any, client.api.alerts)

    def broken(**_: Any) -> Any:
        raise KeyError("oops")

    alerts_api.create_handle_import_detailed = broken

    with pytest.raises(KeyError):
        client.admin.config.import_bundle(_bundle())


def test_the_new_fields_survive_a_pickle_round_trip() -> None:
    wrapped = ConfigurationImportError("boom", status_code=503, outcome_unknown=True)
    restored = pickle.loads(pickle.dumps(wrapped))
    assert restored.outcome_unknown is True
    assert restored.status_code == 503

    network = NetworkError("slow")
    network.result = "partial"
    assert pickle.loads(pickle.dumps(network)).result == "partial"
    assert NetworkError("slow").result is None
    assert MalformedResponseError("odd").result is None

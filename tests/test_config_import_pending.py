# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A queued alerts configuration import is reported as pending, not as done.

``POST /svi-alert/config/async`` only ever answers 202, "accepted, not
completed", and its ``jobId`` and ``taskId`` query parameters are required.
``import_bundle(alerts_async=True)`` reported that 202 as ``success=True``, so a
caller moved on while the server had not applied anything yet. Without the two
ids it sent the request anyway, and ``alerts_package.import_package_job()``
without them raised a bare ``TypeError`` from the generated layer.
"""

from __future__ import annotations

import inspect
import io
import zipfile
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.admin import (
    AlertsConfigurationPackage,
    ConfigurationBundle,
    ConfigurationComponentImportResult,
    ConfigurationImportResult,
)
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError

Wire = list[tuple[str, str, dict[str, str]]]


def _alerts_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.json", "{}")
    return buffer.getvalue()


def _client(wire: Wire) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        wire.append((request.method, request.url.path, dict(request.url.params)))
        if request.url.path.endswith("/config/async"):
            return httpx2.Response(202)
        if request.url.path.endswith("/svi-alert/config"):
            return httpx2.Response(200, json={})
        if "svi-sand" in request.url.path:
            return httpx2.Response(200)
        return httpx2.Response(404, json={})

    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("t"),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


def _alerts_bundle() -> ConfigurationBundle:
    return ConfigurationBundle(alerts=AlertsConfigurationPackage(_alerts_zip()))


def test_a_queued_alerts_import_is_pending_and_not_a_success() -> None:
    wire: Wire = []
    client = _client(wire)

    result = client.admin.config.import_bundle(
        _alerts_bundle(), alerts_async=True, job_id="job-1", task_id="task-1"
    )

    assert wire == [("POST", "/svi-alert/config/async", {"jobId": "job-1", "taskId": "task-1"})]
    assert result.success is False
    assert result.pending is True
    alerts = result.alerts
    assert alerts is not None
    assert alerts.success is False
    assert alerts.pending is True
    assert (alerts.job_id, alerts.task_id, alerts.status_code) == ("job-1", "task-1", 202)
    assert "alerts=pending" in repr(result)
    assert "pending" in repr(alerts)
    summary = result.to_dict()
    assert summary["pending"] is True
    assert summary["components"] == [
        {
            "component": "alerts",
            "success": False,
            "skipped": False,
            "pending": True,
            "job_id": "job-1",
            "task_id": "task-1",
            "validated_only": False,
            "message": alerts.message,
            "status_code": 202,
        }
    ]
    assert alerts.raw_dict()["jobId"] == "job-1"


@pytest.mark.parametrize(
    "ids",
    [{}, {"job_id": "job-1"}, {"task_id": "task-1"}, {"job_id": "", "task_id": "task-1"}],
    ids=["neither", "job-only", "task-only", "empty-job"],
)
def test_alerts_async_without_both_ids_is_refused_before_any_request(ids: dict[str, str]) -> None:
    wire: Wire = []
    client = _client(wire)
    bundle = ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=_alerts_zip())

    with pytest.raises(AdminOperationError, match="job_id and task_id"):
        client.admin.config.import_bundle(bundle, alerts_async=True, **ids)

    assert wire == []


def test_a_202_on_the_synchronous_path_is_pending_too() -> None:
    # The generated parser refuses a 202 here today, so this case is driven
    # through a stand-in for the generated call.
    client = _client([])
    alerts_api = cast(Any, client.api.alerts)
    alerts_api.create_handle_import_detailed = lambda **_: SimpleNamespace(
        status_code=202, parsed=None
    )

    result = client.admin.config.import_bundle(_alerts_bundle())

    assert result.success is False
    assert result.pending is True
    assert result.alerts is not None
    assert result.alerts.job_id is None


def test_a_finished_import_is_not_pending() -> None:
    wire: Wire = []
    client = _client(wire)

    result = client.admin.config.import_bundle(_alerts_bundle())

    assert result.success is True
    assert result.pending is False


def test_a_pending_component_makes_the_whole_result_unfinished() -> None:
    result = ConfigurationImportResult((
        ConfigurationComponentImportResult(component="sand", success=True),
        ConfigurationComponentImportResult(component="alerts", success=False, pending=True),
    ))

    assert result.success is False
    assert result.pending is True
    assert repr(result) == "ConfigurationImportResult(pending; sand=ok, alerts=pending)"


def test_import_package_job_requires_both_ids() -> None:
    wire: Wire = []
    client = _client(wire)
    parameters = inspect.signature(client.admin.alerts_package.import_package_job).parameters

    for name in ("job_id", "task_id"):
        assert parameters[name].default is inspect.Parameter.empty
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY

    with pytest.raises(AdminOperationError, match="job_id and task_id"):
        client.admin.alerts_package.import_package_job(body=None, job_id="", task_id="t")
    assert wire == []

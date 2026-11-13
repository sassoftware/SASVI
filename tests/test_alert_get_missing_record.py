# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``alerts.get`` returns ``None`` when the Alerts service has no record.

The Alerts-service 404 was tolerated and only the Data Hub document decided, so
a deleted alert whose ``alerts`` document lingered came back as an ``Alert``
with no alert record: every alert property read ``None`` and the first
scenario-event read raised ``AlertNotFoundError``. The docstring promised
``None``, ``events.get`` returned ``None`` for the same state, and the svi-mcp
``svi_get_alert`` tool reported ``found: true`` for a hollow handle.

Every case drives the real client over ``httpx2.MockTransport``.
"""

from __future__ import annotations

from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from tests import shared_loop

BASE_URL = "https://viya.example.test"

_ALERT_DOC = {
    "id": "A1",
    "objectTypeName": "alerts",
    "fieldValues": {"queue_id": "q-doc", "alert_status_id": "ACTIVE", "version": 1},
}


def _handler(*, alerts_status: int, datahub_status: int) -> Any:
    def handle(request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if path == "/svi-alert/alerts/A1" and method == "GET":
            if alerts_status == 200:
                return httpx2.Response(
                    200, json={"alertId": "A1", "id": "A1", "queueId": "q-alert", "version": 1}
                )
            return httpx2.Response(alerts_status, json={"message": "Alert not found"})
        if path == "/svi-datahub/documents/alerts/A1" and method == "GET":
            if datahub_status == 200:
                return httpx2.Response(200, json=_ALERT_DOC, headers={"ETag": '"1"'})
            return httpx2.Response(datahub_status, json={"message": "Document not found"})
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})

    return handle


def _client(*, alerts_status: int, datahub_status: int) -> SVIClient:
    transport = {
        "transport": httpx2.MockTransport(
            _handler(alerts_status=alerts_status, datahub_status=datahub_status)
        )
    }
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


@pytest.mark.parametrize(
    ("alerts_status", "datahub_status"),
    [(404, 200), (200, 404), (404, 404)],
)
def test_get_returns_none_when_either_record_is_missing(
    alerts_status: int, datahub_status: int
) -> None:
    client = _client(alerts_status=alerts_status, datahub_status=datahub_status)

    assert client.alerts.get(alert_id="A1") is None
    assert shared_loop.run(client.alerts.get_async(alert_id="A1")) is None


def test_get_binds_the_alert_when_both_records_exist() -> None:
    client = _client(alerts_status=200, datahub_status=200)

    alert = client.alerts.get(alert_id="A1")
    assert alert is not None
    assert alert.queue_id == "q-alert"
    async_alert = shared_loop.run(client.alerts.get_async(alert_id="A1"))
    assert async_alert is not None
    assert async_alert.alert_raw is not None

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An alert's two views agree after ``update_fields`` and ``disposition``.

``alert.update_fields(queue_id=...)`` writes the Data Hub document and left the
``AlertRep`` read before it, so ``alert.queue_id`` (and the ``repr`` the
fetch-and-update recipe prints) still showed the old queue. The inverse
happened after ``disposition()``: the response's ``AlertRep`` replaced the
record while the document snapshot behind ``alert.fields`` stayed stale.

Every case drives the real client over ``httpx2.MockTransport``.
"""

from __future__ import annotations

from typing import Any

import httpx2

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from tests import shared_loop

BASE_URL = "https://viya.example.test"


class _Tenant:
    """An alert whose record and document move together on every write."""

    def __init__(self) -> None:
        self.queue = "q-old"
        self.status = "OPEN"
        self.alert_reads = 0

    def _doc(self) -> dict[str, Any]:
        return {
            "id": "A1",
            "objectTypeName": "alerts",
            "fieldValues": {"queue_id": self.queue, "alert_status_id": self.status, "version": 1},
        }

    def _rep(self) -> dict[str, Any]:
        return {"alertId": "A1", "id": "A1", "queueId": self.queue, "alertStatusId": self.status}

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if path == "/svi-alert/alerts/A1" and method == "GET":
            self.alert_reads += 1
            return httpx2.Response(200, json=self._rep())
        if path == "/svi-datahub/documents/alerts/A1":
            if method == "HEAD":
                return httpx2.Response(200, headers={"ETag": '"1"'})
            if method in {"PUT", "PATCH"}:
                self.queue = "q-new"
                return httpx2.Response(200, json=self._doc(), headers={"ETag": '"2"'})
            return httpx2.Response(200, json=self._doc(), headers={"ETag": '"1"'})
        if path == "/svi-datahub/admin/storedObjects":
            return httpx2.Response(
                200,
                json={
                    "name": "alerts",
                    "type": "MANAGED",
                    "fields": [{"name": "queue_id", "dataType": "STRING"}],
                },
            )
        if path == "/svi-datahub/locks/documents":
            if method == "GET":
                return httpx2.Response(200, json=False)
            return httpx2.Response(201 if method == "POST" else 204)
        if path == "/svi-alert/alerts/A1/alertDispositions":
            return httpx2.Response(
                200,
                json={
                    "items": [{"alertDispositionId": "D1", "id": "D1", "name": "Close"}],
                    "count": 1,
                },
            )
        if path.endswith("/alertDispositions/D1/request"):
            return httpx2.Response(200, json={"alertIds": ["A1"], "dispositionId": "D1"})
        if path == "/svi-alert/alertDecisions/D1" and method == "POST":
            self.status = "CLOSED"
            return httpx2.Response(
                200,
                json={"items": [{"success": True, "alertId": "A1", "alert": self._rep()}]},
            )
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})


def _client(tenant: _Tenant) -> SVIClient:
    transport = {"transport": httpx2.MockTransport(tenant)}
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def test_update_fields_reloads_the_alert_record() -> None:
    tenant = _Tenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    assert alert is not None
    assert alert.queue_id == "q-old"

    alert.update_fields(queue_id="q-new")

    assert alert.queue_id == "q-new"
    assert "queue='q-new'" in repr(alert)
    assert tenant.alert_reads == 2


def test_update_fields_async_reloads_the_alert_record() -> None:
    tenant = _Tenant()
    client = _client(tenant)

    async def scenario() -> str | None:
        alert = await client.alerts.get_async(alert_id="A1")
        assert alert is not None
        await alert.update_fields_async(queue_id="q-new")
        return alert.queue_id

    assert shared_loop.run(scenario()) == "q-new"
    assert tenant.alert_reads == 2


def test_disposition_refreshes_the_document_snapshot() -> None:
    tenant = _Tenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    assert alert is not None
    assert alert.fields["alert_status_id"] == "OPEN"

    result = alert.disposition(disposition_id="D1")

    assert result.success is True
    assert alert.alert_status_id == "CLOSED"
    assert alert.fields["alert_status_id"] == "CLOSED"


def test_disposition_async_refreshes_the_document_snapshot() -> None:
    tenant = _Tenant()
    client = _client(tenant)

    async def scenario() -> tuple[str | None, Any]:
        alert = await client.alerts.get_async(alert_id="A1")
        assert alert is not None
        await alert.disposition_async(disposition_id="D1")
        return alert.alert_status_id, alert.fields["alert_status_id"]

    assert shared_loop.run(scenario()) == ("CLOSED", "CLOSED")

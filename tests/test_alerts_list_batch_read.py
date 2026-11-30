# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``alerts.list`` reads a page's documents in one request, not one per alert.

Each test counts the requests on an ``httpx2.MockTransport`` and checks that
callers still get the same alerts, in the Alerts API's order, with the same
dropped-row warning and the same error type as the per-alert reads gave.
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import DocumentOperationError
from tests import shared_loop

BASE_URL = "https://viya.example.test"


class _Tenant:
    """A fake tenant whose alert page and Data Hub documents are set per test."""

    def __init__(
        self,
        alert_ids: list[str],
        *,
        missing: frozenset[str] = frozenset(),
        batch_status: int = 200,
        counts_missing: bool = False,
    ) -> None:
        self.alert_ids = alert_ids
        self.missing = missing
        self.batch_status = batch_status
        self.counts_missing = counts_missing
        self.requests: Counter[str] = Counter()
        self.batch_bodies: list[dict[str, Any]] = []

    @staticmethod
    def document(alert_id: str) -> dict[str, Any]:
        return {
            "id": alert_id,
            "objectTypeName": "alerts",
            "displayLabel": f"label-{alert_id}",
            "fieldValues": {"title": f"title-{alert_id}", "version": 1},
        }

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        self.requests[f"{method} {path}"] += 1
        if path == "/svi-alert/alerts" and method == "GET":
            start = int(request.url.params.get("start", "0"))
            limit = int(request.url.params.get("limit", "10"))
            page = self.alert_ids[start : start + limit]
            items = [{"alertId": alert_id, "id": alert_id, "score": 7} for alert_id in page]
            return httpx2.Response(200, json={"items": items, "start": start, "limit": limit})
        if path == "/svi-datahub/documents/alerts" and method == "POST":
            if self.batch_status != 200:
                return httpx2.Response(self.batch_status, json={"message": "rejected"})
            body = json.loads(request.content)
            self.batch_bodies.append(body)
            # The server answers in its own order; the SDK must restore the page order.
            wanted = body["documentIds"]
            found = [
                self.document(alert_id)
                for alert_id in reversed(wanted)
                if alert_id not in self.missing
            ][body["start"] :]
            count = len(wanted) if self.counts_missing else len(wanted) - len(self.missing)
            return httpx2.Response(200, json={"items": found, "count": count})
        if path.startswith("/svi-datahub/documents/alerts/") and method == "GET":
            return httpx2.Response(200, json=self.document(path.rsplit("/", 1)[-1]))
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})

    def client(self) -> SVIClient:
        transport = {"transport": httpx2.MockTransport(self.handler)}
        config = SVIConfig(
            base_url=BASE_URL,
            max_retries=0,
            retry_backoff_seconds=0.0,
            sync_httpx_args=transport,
            async_httpx_args=transport,
        )
        return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))

    def single_reads(self) -> int:
        return sum(
            count
            for key, count in self.requests.items()
            if key.startswith("GET /svi-datahub/documents/alerts/")
        )


def _list(tenant: _Tenant, *, run_async: bool, **kwargs: Any) -> list[Any]:
    client = tenant.client()
    if run_async:
        return shared_loop.run(client.alerts.list_async(**kwargs))
    return client.alerts.list(**kwargs)


def _list_all(tenant: _Tenant, *, run_async: bool, **kwargs: Any) -> list[Any]:
    client = tenant.client()
    if run_async:
        return shared_loop.run(client.alerts.list_all_async(**kwargs))
    return client.alerts.list_all(**kwargs)


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_a_page_of_100_alerts_costs_two_requests(run_async: bool) -> None:
    ids = [f"A{index:03d}" for index in range(100)]
    tenant = _Tenant(ids)

    alerts = _list(tenant, run_async=run_async, limit=100)

    assert sum(tenant.requests.values()) == 2
    assert tenant.requests["GET /svi-alert/alerts"] == 1
    assert tenant.requests["POST /svi-datahub/documents/alerts"] == 1
    assert tenant.single_reads() == 0
    assert [alert.document_id for alert in alerts] == ids
    assert tenant.batch_bodies[0]["documentIds"] == ids
    assert tenant.batch_bodies[0]["includeDisplayLabel"] is True
    assert tenant.batch_bodies[0]["depth"] == "0"
    first = alerts[0]
    assert first.raw_dict() == _Tenant.document("A000")
    assert first.alert_raw is not None and first.alert_raw.alert_id == "A000"


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_list_all_reads_documents_once_per_page(run_async: bool) -> None:
    ids = [f"A{index:03d}" for index in range(250)]
    tenant = _Tenant(ids)

    alerts = _list_all(tenant, run_async=run_async, batch_size=100)

    assert [alert.document_id for alert in alerts] == ids
    # Three alert pages (100, 100, 50) and one document read for each.
    assert tenant.requests["GET /svi-alert/alerts"] == 3
    assert tenant.requests["POST /svi-datahub/documents/alerts"] == 3
    assert tenant.single_reads() == 0


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_a_missing_document_is_dropped_and_counted_in_the_warning(
    run_async: bool, caplog: pytest.LogCaptureFixture
) -> None:
    tenant = _Tenant(["A1", "A2", "A3"], missing=frozenset({"A2"}))

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        alerts = _list(tenant, run_async=run_async, limit=10)

    assert [alert.document_id for alert in alerts] == ["A1", "A3"]
    assert "dropped 1 of 3 alert(s)" in caplog.text


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_a_repeated_alert_gets_its_own_snapshot(run_async: bool) -> None:
    tenant = _Tenant(["A1", "A1"])

    alerts = _list(tenant, run_async=run_async, limit=10)

    assert [alert.document_id for alert in alerts] == ["A1", "A1"]
    assert tenant.batch_bodies[0]["documentIds"] == ["A1"]
    assert alerts[0].raw is not alerts[1].raw


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_a_rejected_document_read_raises_a_document_error(run_async: bool) -> None:
    tenant = _Tenant(["A1", "A2"], batch_status=500)

    with pytest.raises(DocumentOperationError):
        _list(tenant, run_async=run_async, limit=10)


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_a_document_the_user_may_not_read_costs_only_its_own_alert(
    run_async: bool, caplog: pytest.LogCaptureFixture
) -> None:
    """The Data Hub may answer 200 and leave out a document the user may not read.

    Its ``count`` can still include that document. The other alerts are returned
    and the warning counts the missing one.
    """
    tenant = _Tenant(["A1", "A2", "A3"], missing=frozenset({"A2"}), counts_missing=True)

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        alerts = _list(tenant, run_async=run_async, limit=10)

    assert [alert.document_id for alert in alerts] == ["A1", "A3"]
    assert "dropped 1 of 3 alert(s)" in caplog.text


@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_a_forbidden_document_read_raises_and_is_not_an_empty_listing(run_async: bool) -> None:
    tenant = _Tenant(["A1", "A2"], batch_status=403)

    with pytest.raises(DocumentOperationError) as caught:
        _list(tenant, run_async=run_async, limit=10)

    assert caught.value.status_code == 403

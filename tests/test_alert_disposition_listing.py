# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An alert with more than one page of dispositions lists all of them.

`Alert.disposition_options`, its async twin and the listing behind
`Alert.disposition` sent `start=0&limit=10` once. An alert with more than 10
applicable dispositions got a truncated list, and `disposition()` then failed to
resolve a valid disposition whose row sat on a later page.

The tenant here serves 23 dispositions and clamps every page to 10 rows. The
tests assert the rows returned and the offsets requested.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from tests import shared_loop

MODES = ["sync", "async"]
TOTAL = 23
SERVER_PAGE = 10
_LISTING = "/svi-alert/alerts/A1/alertDispositions"


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://x.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
    )


class _Tenant:
    """One alert with ``TOTAL`` dispositions, served ``SERVER_PAGE`` rows at a time."""

    def __init__(self, total: int = TOTAL) -> None:
        self.total = total
        self.log: list[tuple[str, str]] = []
        self.starts: list[int] = []
        self.bodies: list[dict[str, Any]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        self.log.append((request.method, path))
        if request.method == "POST":
            self.bodies.append(json.loads(request.content))
            return httpx2.Response(200, json={"items": [{"success": True, "alertId": "A1"}]})
        if path.endswith("/request"):
            disposition_id = path.split("/")[-2]
            return httpx2.Response(200, json={"alertIds": ["A1"], "dispositionId": disposition_id})
        if path == _LISTING:
            start = int(request.url.params["start"])
            limit = min(int(request.url.params["limit"]), SERVER_PAGE)
            self.starts.append(start)
            items = [
                {
                    "alertDispositionId": f"D{n}",
                    "id": f"D{n}",
                    "name": f"Disposition {n}",
                    "alertDispositionResolutionCode": f"R{n}",
                }
                for n in range(start, min(start + limit, self.total))
            ]
            return httpx2.Response(200, json={"items": items, "count": self.total, "start": start})
        return httpx2.Response(
            200,
            json={"alertId": "A1", "id": "A1", "objectTypeName": "alerts", "fieldValues": {}},
        )


@pytest.mark.parametrize("mode", MODES)
def test_disposition_options_reads_every_page(mode: str) -> None:
    tenant = _Tenant()
    alert = _client(tenant).alerts.get(alert_id="A1")

    if mode == "sync":
        options = alert.disposition_options()
    else:
        options = shared_loop.run(alert.disposition_options_async())

    assert [option.id for option in options] == [f"D{n}" for n in range(TOTAL)]
    assert tenant.starts == [0, 10, 20]


@pytest.mark.parametrize("mode", MODES)
def test_disposition_resolves_a_code_from_a_later_page(mode: str) -> None:
    tenant = _Tenant()
    alert = _client(tenant).alerts.get(alert_id="A1")
    tenant.log.clear()

    if mode == "sync":
        alert.disposition(resolution_code="R17")
    else:
        shared_loop.run(alert.disposition_async(resolution_code="R17"))

    # One listing walk per call, three pages long here.
    assert tenant.log == [
        ("GET", _LISTING),
        ("GET", _LISTING),
        ("GET", _LISTING),
        ("GET", "/svi-alert/alertDispositions/D17/request"),
        ("POST", "/svi-alert/alertDecisions/D17"),
        # The document snapshot is re-read after the decision.
        ("GET", "/svi-datahub/documents/alerts/A1"),
    ]
    assert tenant.bodies[0]["alertDispositionName"] == "Disposition 17"


@pytest.mark.parametrize("mode", MODES)
def test_a_listing_that_fits_one_page_is_one_request(mode: str) -> None:
    tenant = _Tenant(total=3)
    alert = _client(tenant).alerts.get(alert_id="A1")

    if mode == "sync":
        options = alert.disposition_options()
    else:
        options = shared_loop.run(alert.disposition_options_async())

    assert len(options) == 3
    assert tenant.starts == [0]

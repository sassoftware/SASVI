# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The checkout-release handler around a productivity rating runs in a test.

``ScenarioFiredEvent.rate_productivity`` checks the parent alert out, writes the
disposition and checks the alert back in. Coverage showed the handler for "the
write failed and then the check-in failed too" had never run in any test, so
nothing proved that the caller gets the disposition error and not the cleanup
error, and the WARNING it logged did not say which alert was left checked out.

Every case drives the real client over ``httpx2.MockTransport``, through
``rate_productivity`` and through its native ``rate_productivity_async`` twin.
"""

from __future__ import annotations

import logging

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.alerts import ScenarioFiredEvent
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AlertOperationError, SVIError
from tests import shared_loop

BASE_URL = "https://viya.example.test"
_LOGGER = "sasvi.alerts._scenario_events"


class _Tenant:
    """An Alerts service whose disposition write and check-in can be made to fail."""

    def __init__(self, *, disposition_status: int, checkin_status: int) -> None:
        self.actions: list[str] = []
        self._disposition_status = disposition_status
        self._checkin_status = checkin_status

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if path == "/svi-alert/alerts/ALERT-7" and method == "GET":
            return httpx2.Response(200, json={"alertId": "ALERT-7", "id": "ALERT-7", "version": 1})
        if path == "/svi-datahub/documents/alerts/ALERT-7":
            return httpx2.Response(
                200,
                json={"id": "ALERT-7", "objectTypeName": "alerts", "fieldValues": {}},
                headers={"ETag": '"1"'},
            )
        if path == "/svi-alert/alerts/ALERT-7/scenarioFiredEvents" and method == "GET":
            return httpx2.Response(
                200,
                json={
                    "items": [{"scenarioFiredEventId": "SFE-1", "alertId": "ALERT-7"}],
                    "count": 1,
                    "start": 0,
                    "limit": 50,
                },
            )
        if path.startswith("/svi-alert/alerts/ALERT-7/alertActions/"):
            action = path.rsplit("/", 1)[1]
            self.actions.append(action)
            if action == "CHECKIN" and self._checkin_status >= 400:
                return httpx2.Response(
                    self._checkin_status, json={"message": "check-in refused by the test"}
                )
            return httpx2.Response(200, json={"alertId": "ALERT-7", "id": "ALERT-7"})
        if "ispositions" in path and method == "POST":
            self.actions.append("DISPOSITION")
            if self._disposition_status >= 400:
                return httpx2.Response(
                    self._disposition_status, json={"message": "disposition refused by the test"}
                )
            return httpx2.Response(201, json={"items": [], "count": 0})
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


def _event(client: SVIClient) -> ScenarioFiredEvent:
    alert = client.alerts.get(alert_id="ALERT-7")
    assert alert is not None
    (event,) = alert.scenario_fired_events.list()
    return event


def _rate(client: SVIClient, mode: str) -> None:
    if mode == "sync":
        _event(client).rate_productivity(resolution_code="PRODUCTIVE")
        return

    async def rate() -> None:
        alert = await client.alerts.get_async(alert_id="ALERT-7")
        assert alert is not None
        (event,) = await alert.scenario_fired_events.list_async()
        await event.rate_productivity_async(resolution_code="PRODUCTIVE")

    shared_loop.run(rate())


MODES = pytest.mark.parametrize("mode", ["sync", "async"])


def _warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if record.name == _LOGGER and record.levelno >= logging.WARNING
    ]


@MODES
def test_both_fail_and_the_caller_gets_the_disposition_error(
    caplog: pytest.LogCaptureFixture, mode: str
) -> None:
    tenant = _Tenant(disposition_status=400, checkin_status=500)
    with (
        _client(tenant) as client,
        caplog.at_level(logging.WARNING, logger=_LOGGER),
        pytest.raises(SVIError) as caught,
    ):
        _rate(client, mode)
    assert tenant.actions == ["CHECKOUT", "DISPOSITION", "CHECKIN"]
    assert "disposition refused by the test" in str(caught.value)
    assert "check-in refused" not in str(caught.value)
    (record,) = _warnings(caplog)
    message = record.getMessage()
    assert "ALERT-7" in message
    assert "may remain checked out" in message
    assert "fictional-token" not in message


@MODES
def test_the_release_succeeds_after_a_failed_disposition_and_nothing_is_logged(
    caplog: pytest.LogCaptureFixture, mode: str
) -> None:
    tenant = _Tenant(disposition_status=400, checkin_status=200)
    with (
        _client(tenant) as client,
        caplog.at_level(logging.WARNING, logger=_LOGGER),
        pytest.raises(SVIError) as caught,
    ):
        _rate(client, mode)
    assert tenant.actions == ["CHECKOUT", "DISPOSITION", "CHECKIN"]
    assert "disposition refused by the test" in str(caught.value)
    assert not _warnings(caplog)


@MODES
def test_a_failed_release_after_a_good_disposition_reaches_the_caller(
    caplog: pytest.LogCaptureFixture, mode: str
) -> None:
    """With no disposition error to protect, the cleanup error is the only signal."""
    tenant = _Tenant(disposition_status=201, checkin_status=500)
    with (
        _client(tenant) as client,
        caplog.at_level(logging.WARNING, logger=_LOGGER),
        pytest.raises(AlertOperationError, match="check-in refused"),
    ):
        _rate(client, mode)
    assert tenant.actions == ["CHECKOUT", "DISPOSITION", "CHECKIN"]

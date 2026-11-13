# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An Alerts-service 409 or 412 is a ``ConflictError``.

Every other service family mapped 409 and 412 to a ``ConflictError`` subclass;
the alert family registered none, so ``alert.perform_action`` on an alert
another user holds, and ``alert.disposition`` on a stale version, raised the
base ``AlertOperationError``. The refresh-and-retry and auto-checkout patterns
in the troubleshooting guide, written around ``except ConflictError`` and
``except AlertNotCheckedOutError``, could never fire. ``AlertCreationFailedError`` was
exported and documented for a creation that produced no handle but was never
raised either.

Every case drives the real client over ``httpx2.MockTransport``.
"""

from __future__ import annotations

from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig, errors
from sasvi.alerts import AlertsService
from sasvi.auth import StaticTokenProvider
from tests import shared_loop
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

BASE_URL = "https://viya.example.test"

_ALERT_DOC = {
    "id": "A1",
    "objectTypeName": "alerts",
    "fieldValues": {"queue_id": "q-doc", "alert_status_id": "ACTIVE", "version": 1},
}


def _handler(status: int) -> Any:
    def handle(request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if path == "/svi-alert/alerts/A1" and method == "GET":
            return httpx2.Response(200, json={"alertId": "A1", "id": "A1", "version": 1})
        if path == "/svi-datahub/documents/alerts/A1" and method == "GET":
            return httpx2.Response(200, json=_ALERT_DOC, headers={"ETag": '"1"'})
        if path.startswith("/svi-alert/alerts/A1/alertActions/"):
            return httpx2.Response(
                status, json={"message": "The alert is checked out to another user."}
            )
        if path == "/svi-alert/alerts/A1/alertDispositions":
            return httpx2.Response(
                200,
                json={
                    "items": [{"alertDispositionId": "D1", "id": "D1", "name": "Close"}],
                    "count": 1,
                },
            )
        if path.endswith("/alertDispositions/D1/request"):
            return httpx2.Response(
                200, json={"alertIds": ["A1"], "dispositionId": "D1", "version": 3}
            )
        if path == "/svi-alert/alertDecisions/D1":
            return httpx2.Response(
                status, json={"message": "The alert was modified by another user."}
            )
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})

    return handle


def _client(status: int) -> SVIClient:
    transport = {"transport": httpx2.MockTransport(_handler(status))}
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


@pytest.mark.parametrize("status", [409, 412])
def test_perform_action_conflict_is_a_typed_conflict_error(status: int) -> None:
    alert = _client(status).alerts.get(alert_id="A1")
    assert alert is not None

    with pytest.raises(errors.AlertConflictError) as caught:
        alert.perform_action(action_type="CHECKOUT")

    assert isinstance(caught.value, errors.ConflictError)
    assert isinstance(caught.value, errors.AlertOperationError)
    assert caught.value.status_code == status


@pytest.mark.parametrize("status", [409, 412])
def test_disposition_conflict_is_a_typed_conflict_error(status: int) -> None:
    alert = _client(status).alerts.get(alert_id="A1")
    assert alert is not None

    with pytest.raises(errors.ConflictError) as caught:
        alert.disposition(disposition_id="D1")

    assert isinstance(caught.value, errors.AlertConflictError)
    assert caught.value.status_code == status


@pytest.mark.parametrize("status", [409, 412])
def test_async_twins_raise_the_same_conflict_error(status: int) -> None:
    client = _client(status)

    async def scenario() -> tuple[errors.SVIError, errors.SVIError]:
        alert = await client.alerts.get_async(alert_id="A1")
        assert alert is not None
        with pytest.raises(errors.AlertConflictError) as action:
            await alert.perform_action_async(action_type="CHECKOUT")
        with pytest.raises(errors.AlertConflictError) as disposition:
            await alert.disposition_async(disposition_id="D1")
        return action.value, disposition.value

    action_error, disposition_error = shared_loop.run(scenario())
    assert isinstance(action_error, errors.ConflictError)
    assert isinstance(disposition_error, errors.ConflictError)
    assert action_error.status_code == disposition_error.status_code == status


def test_the_guides_auto_checkout_clause_catches_the_conflict() -> None:
    """The troubleshooting guide's ``except errors.AlertConflictError`` fires."""
    alert = _client(409).alerts.get(alert_id="A1")
    assert alert is not None
    recovered = False
    try:
        alert.perform_action(action_type="ASSIGNMENT")
    except errors.AlertConflictError:
        recovered = True
    assert recovered


def test_not_checked_out_is_an_alert_conflict_with_the_holder() -> None:
    exc = errors.AlertNotCheckedOutError("held", checkout_user_id="someone-else")
    assert isinstance(exc, errors.AlertConflictError)
    assert isinstance(exc, errors.ConflictError)
    assert exc.checkout_user_id == "someone-else"
    assert errors.AlertNotCheckedOutError("held").checkout_user_id is None


def test_single_created_event_raises_alert_creation_failed() -> None:
    service = AlertsService(
        alerts_api=cast(Any, FakeAlertsAPI()), datahub_api=cast(Any, FakeAlertDocumentsAPI())
    )
    with pytest.raises(errors.AlertCreationFailedError, match="produced no alerting events"):
        service._single_created_event([])
    with pytest.raises(errors.AlertCreationFailedError, match="expected exactly one"):
        service._single_created_event(cast(Any, [object(), object()]))

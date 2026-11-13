# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``Alert.perform_action`` refuses an action code the spec does not define.

The code went out unchecked, so the service's 4xx was the first validation,
and the guides named codes (``ESCALATE``) the published spec does not have.
The four published codes are ``ASSIGNMENT``, ``CHECKIN``, ``CHECKOUT`` and
``REACTIVATE``; anything else raises before a request is sent.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi.alerts import Alert, AlertsService
from sasvi.errors import AlertOperationError
from tests.test_alerts_coverage import _AsyncAlertsAPI
from tests.test_capabilities import FakeAlertDocumentsAPI


def _alert() -> tuple[_AsyncAlertsAPI, Alert]:
    api = _AsyncAlertsAPI()
    service = AlertsService(
        alerts_api=cast(Any, api), datahub_api=cast(Any, FakeAlertDocumentsAPI())
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    return api, alert


def _actions(api: _AsyncAlertsAPI) -> list[str]:
    return [n for n, _ in api.calls if n.startswith("create_perform_action")]


def test_an_unpublished_code_is_refused_before_anything_is_sent() -> None:
    api, alert = _alert()
    with pytest.raises(AlertOperationError, match="Unknown alert action 'ESCALATE'") as caught:
        alert.perform_action(action_type="ESCALATE")
    assert "ASSIGNMENT, CHECKIN, CHECKOUT, REACTIVATE" in str(caught.value)
    assert _actions(api) == []

    with pytest.raises(AlertOperationError, match="Unknown alert action 'open'"):
        asyncio.run(alert.perform_action_async(action_type="open"))
    assert _actions(api) == []


@pytest.mark.parametrize("code", ["ASSIGNMENT", "CHECKIN", "CHECKOUT", "REACTIVATE"])
def test_every_published_code_is_sent(code: str) -> None:
    api, alert = _alert()
    assert alert.perform_action(action_type=code) == {"status": "ok"}
    assert asyncio.run(alert.perform_action_async(action_type=code)) == {"status": "ok"}
    # The async fake delegates to the sync one, so it records both names.
    assert _actions(api).count("create_perform_action_async") == 1
    assert _actions(api).count("create_perform_action") == 2

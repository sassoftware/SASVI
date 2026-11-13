# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A productivity rating is not posted over another user's checkout.

``ScenarioFiredEvent.rate_productivity`` read "checked out by someone" as
"checked out to me", skipped the checkout and posted the rating; the service's
refusal reached the caller untyped and without the holder's name. The holder
is now compared with the current user and a foreign holder raises
``AlertNotCheckedOutError`` before anything is sent. Every case runs through
``rate_productivity`` and through its native ``rate_productivity_async`` twin.
"""

from __future__ import annotations

from typing import Any, cast

import pytest

from sasvi.alerts import AlertsService, ScenarioFiredEvent
from sasvi.errors import AlertNotCheckedOutError
from tests import shared_loop
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

MODES = pytest.mark.parametrize("mode", ["sync", "async"])


class _HeldAlertsAPI(FakeAlertsAPI):
    def __init__(self, holder: str | None) -> None:
        super().__init__()
        self._holder = holder

    def get_alert(self, **kwargs: Any) -> Any:
        alert = super().get_alert(**kwargs)
        if self._holder is not None:
            alert.checkout_user_id = self._holder
        return alert


def _event(api: _HeldAlertsAPI, *, current_username: str | None) -> ScenarioFiredEvent:
    service = AlertsService(
        alerts_api=cast(Any, api),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        current_username=current_username,
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    return alert.scenario_fired_events.list()[0]


def _rate(event: ScenarioFiredEvent, mode: str) -> None:
    if mode == "sync":
        event.rate_productivity(resolution_code="PRODUCTIVE")
    else:
        shared_loop.run(event.rate_productivity_async(resolution_code="PRODUCTIVE"))


def _operation(name: str, mode: str) -> str:
    # The fake's async methods record themselves and then the sync method they
    # delegate to, so each mode counts only its own spelling.
    return f"{name}_async" if mode == "async" else name


def _actions(api: FakeAlertsAPI, mode: str) -> list[str]:
    wanted = _operation("create_perform_action", mode)
    return [kwargs["action_type"] for name, kwargs in api.calls if name == wanted]


def _rating_posts(api: FakeAlertsAPI, mode: str) -> int:
    wanted = _operation("create_scenario_fired_event_dispositions", mode)
    return len([name for name, _ in api.calls if name == wanted])


@MODES
def test_a_foreign_holder_stops_the_rating_before_any_write(mode: str) -> None:
    api = _HeldAlertsAPI("someone-else")
    event = _event(api, current_username="me")

    with pytest.raises(AlertNotCheckedOutError, match="checked out to 'someone-else'") as caught:
        _rate(event, mode)

    assert caught.value.checkout_user_id == "someone-else"
    assert _actions(api, mode) == []
    assert _rating_posts(api, mode) == 0


@MODES
def test_the_callers_own_checkout_is_kept_and_not_released(mode: str) -> None:
    api = _HeldAlertsAPI("Me")
    event = _event(api, current_username="me")

    _rate(event, mode)

    assert _actions(api, mode) == []
    assert _rating_posts(api, mode) == 1


@MODES
def test_an_unheld_alert_is_checked_out_and_back_in(mode: str) -> None:
    api = _HeldAlertsAPI(None)
    event = _event(api, current_username="me")

    _rate(event, mode)

    assert _actions(api, mode) == ["CHECKOUT", "CHECKIN"]
    assert _rating_posts(api, mode) == 1


@MODES
def test_without_a_known_user_the_service_decides(mode: str) -> None:
    api = _HeldAlertsAPI("someone-else")
    event = _event(api, current_username=None)

    _rate(event, mode)

    assert _actions(api, mode) == []
    assert _rating_posts(api, mode) == 1

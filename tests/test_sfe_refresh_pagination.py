# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``ScenarioFiredEvent.refresh`` walks every page of the alert's events.

The refresh read one page of 500 extended scenario-fired events and reported
an event beyond it as missing, so on an alert with more events (or a server
that clamps the page) ``rate_productivity`` landed the rating server-side and
then raised "not found" from the refresh it ends with. ``ScenarioFiredEventsManager.get``
had already been fixed for the same shape; the refresh had not.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._generated.alerts.models.extended_scenario_fired_event_collection_rep import (
    ExtendedScenarioFiredEventCollectionRep,
)
from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from sasvi.alerts import ScenarioFiredEvent
from sasvi.documents import DocumentCollection
from sasvi.errors import AlertNotFoundError
from tests.test_alerts_coverage import _NoSfeAlertingEventAlertsAPI
from tests.test_capabilities import FakeAlertDocumentsAPI


class _PagedSfeAPI(_NoSfeAlertingEventAlertsAPI):
    """Serves the alert's events in server pages of the requested size."""

    def __init__(self, ids: list[str]) -> None:
        super().__init__()
        self._ids = ids
        self.pages: list[tuple[int, int]] = []

    def get_extended_scenario_fired_events(self, **kwargs: Any) -> Any:
        start, limit = kwargs.get("start", 0), kwargs.get("limit", 10)
        self.pages.append((start, limit))
        rows = [
            ExtendedScenarioFiredEventRep(alert_id=kwargs["alert_id"], scenario_fired_event_id=i)
            for i in self._ids[start : start + limit]
        ]
        payload = ExtendedScenarioFiredEventCollectionRep(items=rows)
        payload.additional_properties["count"] = len(self._ids)
        return payload

    async def get_extended_scenario_fired_events_async(self, **kwargs: Any) -> Any:
        return self.get_extended_scenario_fired_events(**kwargs)


_IDS = [f"sfe-{index}" for index in range(501)]


def _event(api: _PagedSfeAPI, event_id: str) -> ScenarioFiredEvent:
    return ScenarioFiredEvent(
        alerts_api=cast(Any, api),
        documents=DocumentCollection(datahub_api=cast(Any, FakeAlertDocumentsAPI())),
        alert_id="alert-1",
        alerting_event_id="event-1",
        snapshot=ExtendedScenarioFiredEventRep(scenario_fired_event_id=event_id),
    )


def test_refresh_finds_an_event_beyond_the_first_page() -> None:
    api = _PagedSfeAPI(_IDS)
    event = _event(api, "sfe-500")

    assert event.refresh().id == "sfe-500"
    assert api.pages == [(0, 500), (500, 500)]


def test_refresh_async_finds_an_event_beyond_the_first_page() -> None:
    api = _PagedSfeAPI(_IDS)
    event = _event(api, "sfe-500")

    assert asyncio.run(event.refresh_async()).id == "sfe-500"
    assert api.pages == [(0, 500), (500, 500)]


def test_refresh_reports_a_missing_event_only_after_the_whole_walk() -> None:
    api = _PagedSfeAPI(_IDS)
    with pytest.raises(AlertNotFoundError, match="sfe-missing was not found"):
        _event(api, "sfe-missing").refresh()
    assert api.pages == [(0, 500), (500, 500)]

    api = _PagedSfeAPI(_IDS)
    with pytest.raises(AlertNotFoundError, match="sfe-missing was not found"):
        asyncio.run(_event(api, "sfe-missing").refresh_async())
    assert api.pages == [(0, 500), (500, 500)]


def test_rate_productivity_returns_the_event_from_the_second_page() -> None:
    api = _PagedSfeAPI(_IDS)
    rated = _event(api, "sfe-500").rate_productivity(resolution_code="PRODUCTIVE")
    assert rated.id == "sfe-500"

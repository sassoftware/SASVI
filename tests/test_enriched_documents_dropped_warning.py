# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A contributing or replicated object the SDK cannot bind is logged.

``get_contributing_objects`` and ``get_replicated_objects`` skipped a row
without ``objectTypeName``/``id`` and a row whose Data Hub document answered
404, so an analyst got a shorter list than the service reported with nothing
in the log. Dropped alert rows are logged the same way.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, cast

import pytest

from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.alerts import ScenarioFiredEvent
from sasvi.documents import DocumentCollection
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

_LOGGER = "sasvi.alerts._scenario_events"


class _ContributorsAPI(FakeAlertsAPI):
    def get_contributing_objects(self, **kwargs: Any) -> Any:
        self.calls.append(("get_contributing_objects", kwargs))
        return type(
            "ContributingCollection",
            (),
            {
                "items": [
                    EnrichedDocument(object_type_name="Person", id="person-1"),
                    EnrichedDocument(object_type_name="Person"),
                    EnrichedDocument(object_type_name="Account", id="account-1"),
                ]
            },
        )()


def _event(*, missing: set[str]) -> ScenarioFiredEvent:
    return ScenarioFiredEvent(
        alerts_api=cast(Any, _ContributorsAPI()),
        documents=DocumentCollection(
            datahub_api=cast(Any, FakeAlertDocumentsAPI(missing_alert_ids=missing))
        ),
        alert_id="alert-1",
        snapshot=ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1"),
    )


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == _LOGGER and record.levelno >= logging.WARNING
    ]


def test_dropped_contributors_are_named_in_one_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    event = _event(missing={"account-1"})
    with caplog.at_level(logging.WARNING, logger=_LOGGER):
        bound = event.get_contributing_objects()

    assert [d.document_id for d in bound] == ["person-1"]
    (message,) = _warnings(caplog)
    assert "Dropped 2 of 3" in message
    assert "Person:?" in message
    assert "Account:account-1" in message


def test_the_async_twin_warns_the_same_way(caplog: pytest.LogCaptureFixture) -> None:
    event = _event(missing={"account-1"})
    with caplog.at_level(logging.WARNING, logger=_LOGGER):
        bound = asyncio.run(event.get_contributing_objects_async())

    assert [d.document_id for d in bound] == ["person-1"]
    (message,) = _warnings(caplog)
    assert "Dropped 2 of 3" in message


def test_nothing_is_logged_when_every_row_binds(caplog: pytest.LogCaptureFixture) -> None:
    event = ScenarioFiredEvent(
        alerts_api=cast(Any, FakeAlertsAPI()),
        documents=DocumentCollection(datahub_api=cast(Any, FakeAlertDocumentsAPI())),
        alert_id="alert-1",
        snapshot=ExtendedScenarioFiredEventRep(scenario_fired_event_id="sfe-1"),
    )
    with caplog.at_level(logging.WARNING, logger=_LOGGER):
        assert len(event.get_contributing_objects()) == 2
    assert _warnings(caplog) == []

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForExtendedScenarioFiredEventsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.scenario.fired.event.extended+json"
]

HEADERS_FOR_EXTENDED_SCENARIO_FIRED_EVENTS_ACCEPT_ITEM_VALUES: set[
    HeadersForExtendedScenarioFiredEventsAcceptItem
] = {
    "application/vnd.sas.investigation.triage.scenario.fired.event.extended+json",
}


def check_headers_for_extended_scenario_fired_events_accept_item(
    value: str,
) -> HeadersForExtendedScenarioFiredEventsAcceptItem:
    if value in HEADERS_FOR_EXTENDED_SCENARIO_FIRED_EVENTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForExtendedScenarioFiredEventsAcceptItem, unknown_enum("HeadersForExtendedScenarioFiredEventsAcceptItem", value))

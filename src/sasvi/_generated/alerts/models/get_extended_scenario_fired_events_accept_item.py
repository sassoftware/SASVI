# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetExtendedScenarioFiredEventsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.scenario.fired.event.extended+json"
]

GET_EXTENDED_SCENARIO_FIRED_EVENTS_ACCEPT_ITEM_VALUES: set[
    GetExtendedScenarioFiredEventsAcceptItem
] = {
    "application/vnd.sas.investigation.triage.scenario.fired.event.extended+json",
}


def check_get_extended_scenario_fired_events_accept_item(
    value: str,
) -> GetExtendedScenarioFiredEventsAcceptItem:
    if value in GET_EXTENDED_SCENARIO_FIRED_EVENTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetExtendedScenarioFiredEventsAcceptItem, unknown_enum("GetExtendedScenarioFiredEventsAcceptItem", value))

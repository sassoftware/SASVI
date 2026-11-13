# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetAllScenarioDispositionsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.scenario.disposition+json"
]

GET_ALL_SCENARIO_DISPOSITIONS_ACCEPT_ITEM_VALUES: set[GetAllScenarioDispositionsAcceptItem] = {
    "application/vnd.sas.investigation.triage.scenario.disposition+json",
}


def check_get_all_scenario_dispositions_accept_item(
    value: str,
) -> GetAllScenarioDispositionsAcceptItem:
    if value in GET_ALL_SCENARIO_DISPOSITIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetAllScenarioDispositionsAcceptItem, unknown_enum("GetAllScenarioDispositionsAcceptItem", value))

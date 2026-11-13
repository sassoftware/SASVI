# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForAllScenarioDispositionsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.scenario.disposition+json"
]

HEADERS_FOR_ALL_SCENARIO_DISPOSITIONS_ACCEPT_ITEM_VALUES: set[
    HeadersForAllScenarioDispositionsAcceptItem
] = {
    "application/vnd.sas.investigation.triage.scenario.disposition+json",
}


def check_headers_for_all_scenario_dispositions_accept_item(
    value: str,
) -> HeadersForAllScenarioDispositionsAcceptItem:
    if value in HEADERS_FOR_ALL_SCENARIO_DISPOSITIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForAllScenarioDispositionsAcceptItem, unknown_enum("HeadersForAllScenarioDispositionsAcceptItem", value))

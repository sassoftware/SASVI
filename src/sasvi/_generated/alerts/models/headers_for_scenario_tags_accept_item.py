# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForScenarioTagsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.scenario.tag+json"
]

HEADERS_FOR_SCENARIO_TAGS_ACCEPT_ITEM_VALUES: set[HeadersForScenarioTagsAcceptItem] = {
    "application/vnd.sas.investigation.triage.scenario.tag+json",
}


def check_headers_for_scenario_tags_accept_item(value: str) -> HeadersForScenarioTagsAcceptItem:
    if value in HEADERS_FOR_SCENARIO_TAGS_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForScenarioTagsAcceptItem, unknown_enum("HeadersForScenarioTagsAcceptItem", value))

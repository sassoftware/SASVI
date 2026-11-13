# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetScenarioTagsAcceptItem = Literal["application/vnd.sas.investigation.triage.scenario.tag+json"]

GET_SCENARIO_TAGS_ACCEPT_ITEM_VALUES: set[GetScenarioTagsAcceptItem] = {
    "application/vnd.sas.investigation.triage.scenario.tag+json",
}


def check_get_scenario_tags_accept_item(value: str) -> GetScenarioTagsAcceptItem:
    if value in GET_SCENARIO_TAGS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetScenarioTagsAcceptItem, unknown_enum("GetScenarioTagsAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateScenarioTagsAcceptItem = Literal[
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.scenario.tag+json",
]

CREATE_SCENARIO_TAGS_ACCEPT_ITEM_VALUES: set[CreateScenarioTagsAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.scenario.tag+json",
}


def check_create_scenario_tags_accept_item(value: str) -> CreateScenarioTagsAcceptItem:
    if value in CREATE_SCENARIO_TAGS_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateScenarioTagsAcceptItem, unknown_enum("CreateScenarioTagsAcceptItem", value))

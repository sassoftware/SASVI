# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetAllStrategiesAcceptItem = Literal["application/vnd.sas.investigation.triage.strategy+json"]

GET_ALL_STRATEGIES_ACCEPT_ITEM_VALUES: set[GetAllStrategiesAcceptItem] = {
    "application/vnd.sas.investigation.triage.strategy+json",
}


def check_get_all_strategies_accept_item(value: str) -> GetAllStrategiesAcceptItem:
    if value in GET_ALL_STRATEGIES_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetAllStrategiesAcceptItem, unknown_enum("GetAllStrategiesAcceptItem", value))

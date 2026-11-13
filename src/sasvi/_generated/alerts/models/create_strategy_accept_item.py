# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateStrategyAcceptItem = Literal[
    "application/vnd.sas.collection+json", "application/vnd.sas.investigation.triage.strategy+json"
]

CREATE_STRATEGY_ACCEPT_ITEM_VALUES: set[CreateStrategyAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.strategy+json",
}


def check_create_strategy_accept_item(value: str) -> CreateStrategyAcceptItem:
    if value in CREATE_STRATEGY_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateStrategyAcceptItem, unknown_enum("CreateStrategyAcceptItem", value))

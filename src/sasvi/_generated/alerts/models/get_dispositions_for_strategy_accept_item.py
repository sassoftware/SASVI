# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDispositionsForStrategyAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.alert.disposition+json"
]

GET_DISPOSITIONS_FOR_STRATEGY_ACCEPT_ITEM_VALUES: set[GetDispositionsForStrategyAcceptItem] = {
    "application/vnd.sas.investigation.triage.alert.disposition+json",
}


def check_get_dispositions_for_strategy_accept_item(
    value: str,
) -> GetDispositionsForStrategyAcceptItem:
    if value in GET_DISPOSITIONS_FOR_STRATEGY_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDispositionsForStrategyAcceptItem, unknown_enum("GetDispositionsForStrategyAcceptItem", value))

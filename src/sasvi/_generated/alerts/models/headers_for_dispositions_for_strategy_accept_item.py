# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDispositionsForStrategyAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.alert.disposition+json"
]

HEADERS_FOR_DISPOSITIONS_FOR_STRATEGY_ACCEPT_ITEM_VALUES: set[
    HeadersForDispositionsForStrategyAcceptItem
] = {
    "application/vnd.sas.investigation.triage.alert.disposition+json",
}


def check_headers_for_dispositions_for_strategy_accept_item(
    value: str,
) -> HeadersForDispositionsForStrategyAcceptItem:
    if value in HEADERS_FOR_DISPOSITIONS_FOR_STRATEGY_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDispositionsForStrategyAcceptItem, unknown_enum("HeadersForDispositionsForStrategyAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForBaseHistoryActionTypesAcceptItem = Literal["application/vnd.sas.investigate.action.type"]

HEADERS_FOR_BASE_HISTORY_ACTION_TYPES_ACCEPT_ITEM_VALUES: set[
    HeadersForBaseHistoryActionTypesAcceptItem
] = {
    "application/vnd.sas.investigate.action.type",
}


def check_headers_for_base_history_action_types_accept_item(
    value: str,
) -> HeadersForBaseHistoryActionTypesAcceptItem:
    if value in HEADERS_FOR_BASE_HISTORY_ACTION_TYPES_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForBaseHistoryActionTypesAcceptItem, unknown_enum("HeadersForBaseHistoryActionTypesAcceptItem", value))

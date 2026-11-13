# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetBaseHistoryActionTypesAcceptItem = Literal["application/vnd.sas.investigate.action.type"]

GET_BASE_HISTORY_ACTION_TYPES_ACCEPT_ITEM_VALUES: set[GetBaseHistoryActionTypesAcceptItem] = {
    "application/vnd.sas.investigate.action.type",
}


def check_get_base_history_action_types_accept_item(
    value: str,
) -> GetBaseHistoryActionTypesAcceptItem:
    if value in GET_BASE_HISTORY_ACTION_TYPES_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetBaseHistoryActionTypesAcceptItem, unknown_enum("GetBaseHistoryActionTypesAcceptItem", value))

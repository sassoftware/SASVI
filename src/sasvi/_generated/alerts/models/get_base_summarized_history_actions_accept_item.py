# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetBaseSummarizedHistoryActionsAcceptItem = Literal[
    "application/vnd.sas.investigate.action+json", "application/vnd.sas.investigate.action.summary"
]

GET_BASE_SUMMARIZED_HISTORY_ACTIONS_ACCEPT_ITEM_VALUES: set[
    GetBaseSummarizedHistoryActionsAcceptItem
] = {
    "application/vnd.sas.investigate.action+json",
    "application/vnd.sas.investigate.action.summary",
}


def check_get_base_summarized_history_actions_accept_item(
    value: str,
) -> GetBaseSummarizedHistoryActionsAcceptItem:
    if value in GET_BASE_SUMMARIZED_HISTORY_ACTIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetBaseSummarizedHistoryActionsAcceptItem, unknown_enum("GetBaseSummarizedHistoryActionsAcceptItem", value))

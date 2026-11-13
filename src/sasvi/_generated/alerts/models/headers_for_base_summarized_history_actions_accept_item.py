# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForBaseSummarizedHistoryActionsAcceptItem = Literal[
    "application/vnd.sas.investigate.action+json", "application/vnd.sas.investigate.action.summary"
]

HEADERS_FOR_BASE_SUMMARIZED_HISTORY_ACTIONS_ACCEPT_ITEM_VALUES: set[
    HeadersForBaseSummarizedHistoryActionsAcceptItem
] = {
    "application/vnd.sas.investigate.action+json",
    "application/vnd.sas.investigate.action.summary",
}


def check_headers_for_base_summarized_history_actions_accept_item(
    value: str,
) -> HeadersForBaseSummarizedHistoryActionsAcceptItem:
    if value in HEADERS_FOR_BASE_SUMMARIZED_HISTORY_ACTIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForBaseSummarizedHistoryActionsAcceptItem, unknown_enum("HeadersForBaseSummarizedHistoryActionsAcceptItem", value))

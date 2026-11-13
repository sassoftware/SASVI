# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDispositionHistoryUsersReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.user.detail.report+json"
]

GET_DISPOSITION_HISTORY_USERS_REPORT_ACCEPT_ITEM_VALUES: set[
    GetDispositionHistoryUsersReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.user.detail.report+json",
}


def check_get_disposition_history_users_report_accept_item(
    value: str,
) -> GetDispositionHistoryUsersReportAcceptItem:
    if value in GET_DISPOSITION_HISTORY_USERS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDispositionHistoryUsersReportAcceptItem, unknown_enum("GetDispositionHistoryUsersReportAcceptItem", value))

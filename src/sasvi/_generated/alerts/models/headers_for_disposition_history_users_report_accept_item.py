# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDispositionHistoryUsersReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.user.detail.report+json"
]

HEADERS_FOR_DISPOSITION_HISTORY_USERS_REPORT_ACCEPT_ITEM_VALUES: set[
    HeadersForDispositionHistoryUsersReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.user.detail.report+json",
}


def check_headers_for_disposition_history_users_report_accept_item(
    value: str,
) -> HeadersForDispositionHistoryUsersReportAcceptItem:
    if value in HEADERS_FOR_DISPOSITION_HISTORY_USERS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDispositionHistoryUsersReportAcceptItem, unknown_enum("HeadersForDispositionHistoryUsersReportAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDispositionHistorySummaryReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.report+json"
]

GET_DISPOSITION_HISTORY_SUMMARY_REPORT_ACCEPT_ITEM_VALUES: set[
    GetDispositionHistorySummaryReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.group.user.report+json",
}


def check_get_disposition_history_summary_report_accept_item(
    value: str,
) -> GetDispositionHistorySummaryReportAcceptItem:
    if value in GET_DISPOSITION_HISTORY_SUMMARY_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDispositionHistorySummaryReportAcceptItem, unknown_enum("GetDispositionHistorySummaryReportAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDispositionHistorySummaryReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.report+json"
]

HEADERS_FOR_DISPOSITION_HISTORY_SUMMARY_REPORT_ACCEPT_ITEM_VALUES: set[
    HeadersForDispositionHistorySummaryReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.group.user.report+json",
}


def check_headers_for_disposition_history_summary_report_accept_item(
    value: str,
) -> HeadersForDispositionHistorySummaryReportAcceptItem:
    if value in HEADERS_FOR_DISPOSITION_HISTORY_SUMMARY_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDispositionHistorySummaryReportAcceptItem, unknown_enum("HeadersForDispositionHistorySummaryReportAcceptItem", value))

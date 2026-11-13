# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDispositionHistoryDetailsReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.report+json"
]

HEADERS_FOR_DISPOSITION_HISTORY_DETAILS_REPORT_ACCEPT_ITEM_VALUES: set[
    HeadersForDispositionHistoryDetailsReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.group.user.report+json",
}


def check_headers_for_disposition_history_details_report_accept_item(
    value: str,
) -> HeadersForDispositionHistoryDetailsReportAcceptItem:
    if value in HEADERS_FOR_DISPOSITION_HISTORY_DETAILS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDispositionHistoryDetailsReportAcceptItem, unknown_enum("HeadersForDispositionHistoryDetailsReportAcceptItem", value))

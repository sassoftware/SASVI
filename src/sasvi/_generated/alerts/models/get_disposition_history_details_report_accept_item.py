# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDispositionHistoryDetailsReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.report+json"
]

GET_DISPOSITION_HISTORY_DETAILS_REPORT_ACCEPT_ITEM_VALUES: set[
    GetDispositionHistoryDetailsReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.group.user.report+json",
}


def check_get_disposition_history_details_report_accept_item(
    value: str,
) -> GetDispositionHistoryDetailsReportAcceptItem:
    if value in GET_DISPOSITION_HISTORY_DETAILS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDispositionHistoryDetailsReportAcceptItem, unknown_enum("GetDispositionHistoryDetailsReportAcceptItem", value))

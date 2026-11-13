# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForAssignmentSummaryReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json"
]

HEADERS_FOR_ASSIGNMENT_SUMMARY_REPORT_ACCEPT_ITEM_VALUES: set[
    HeadersForAssignmentSummaryReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json",
}


def check_headers_for_assignment_summary_report_accept_item(
    value: str,
) -> HeadersForAssignmentSummaryReportAcceptItem:
    if value in HEADERS_FOR_ASSIGNMENT_SUMMARY_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForAssignmentSummaryReportAcceptItem, unknown_enum("HeadersForAssignmentSummaryReportAcceptItem", value))

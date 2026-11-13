# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForAssignmentDetailsReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json"
]

HEADERS_FOR_ASSIGNMENT_DETAILS_REPORT_ACCEPT_ITEM_VALUES: set[
    HeadersForAssignmentDetailsReportAcceptItem
] = {
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json",
}


def check_headers_for_assignment_details_report_accept_item(
    value: str,
) -> HeadersForAssignmentDetailsReportAcceptItem:
    if value in HEADERS_FOR_ASSIGNMENT_DETAILS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForAssignmentDetailsReportAcceptItem, unknown_enum("HeadersForAssignmentDetailsReportAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetAssignmentSummaryReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json"
]

GET_ASSIGNMENT_SUMMARY_REPORT_ACCEPT_ITEM_VALUES: set[GetAssignmentSummaryReportAcceptItem] = {
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json",
}


def check_get_assignment_summary_report_accept_item(
    value: str,
) -> GetAssignmentSummaryReportAcceptItem:
    if value in GET_ASSIGNMENT_SUMMARY_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetAssignmentSummaryReportAcceptItem, unknown_enum("GetAssignmentSummaryReportAcceptItem", value))

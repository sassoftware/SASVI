# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetAssignmentDetailsReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json"
]

GET_ASSIGNMENT_DETAILS_REPORT_ACCEPT_ITEM_VALUES: set[GetAssignmentDetailsReportAcceptItem] = {
    "application/vnd.sas.investigation.triage.group.user.assignment.report+json",
}


def check_get_assignment_details_report_accept_item(
    value: str,
) -> GetAssignmentDetailsReportAcceptItem:
    if value in GET_ASSIGNMENT_DETAILS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetAssignmentDetailsReportAcceptItem, unknown_enum("GetAssignmentDetailsReportAcceptItem", value))

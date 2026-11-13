# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetAssignmentUsersReportAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.user.assignment.report+json"
]

GET_ASSIGNMENT_USERS_REPORT_ACCEPT_ITEM_VALUES: set[GetAssignmentUsersReportAcceptItem] = {
    "application/vnd.sas.investigation.triage.user.assignment.report+json",
}


def check_get_assignment_users_report_accept_item(value: str) -> GetAssignmentUsersReportAcceptItem:
    if value in GET_ASSIGNMENT_USERS_REPORT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetAssignmentUsersReportAcceptItem, unknown_enum("GetAssignmentUsersReportAcceptItem", value))

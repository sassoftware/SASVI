# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetUserAssignmentHierarchyAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.domain.tree.node+json"
]

GET_USER_ASSIGNMENT_HIERARCHY_ACCEPT_ITEM_VALUES: set[GetUserAssignmentHierarchyAcceptItem] = {
    "application/vnd.sas.investigation.triage.domain.tree.node+json",
}


def check_get_user_assignment_hierarchy_accept_item(
    value: str,
) -> GetUserAssignmentHierarchyAcceptItem:
    if value in GET_USER_ASSIGNMENT_HIERARCHY_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetUserAssignmentHierarchyAcceptItem, unknown_enum("GetUserAssignmentHierarchyAcceptItem", value))

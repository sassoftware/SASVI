# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetUserDispositionHierarchyAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.domain.tree.node+json"
]

GET_USER_DISPOSITION_HIERARCHY_ACCEPT_ITEM_VALUES: set[GetUserDispositionHierarchyAcceptItem] = {
    "application/vnd.sas.investigation.triage.domain.tree.node+json",
}


def check_get_user_disposition_hierarchy_accept_item(
    value: str,
) -> GetUserDispositionHierarchyAcceptItem:
    if value in GET_USER_DISPOSITION_HIERARCHY_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetUserDispositionHierarchyAcceptItem, unknown_enum("GetUserDispositionHierarchyAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetSummaryHierarchyAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.domain.tree.node+json"
]

GET_SUMMARY_HIERARCHY_ACCEPT_ITEM_VALUES: set[GetSummaryHierarchyAcceptItem] = {
    "application/vnd.sas.investigation.triage.domain.tree.node+json",
}


def check_get_summary_hierarchy_accept_item(value: str) -> GetSummaryHierarchyAcceptItem:
    if value in GET_SUMMARY_HIERARCHY_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetSummaryHierarchyAcceptItem, unknown_enum("GetSummaryHierarchyAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForUserDispositionHierarchyAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.domain.tree.node+json"
]

HEADERS_FOR_USER_DISPOSITION_HIERARCHY_ACCEPT_ITEM_VALUES: set[
    HeadersForUserDispositionHierarchyAcceptItem
] = {
    "application/vnd.sas.investigation.triage.domain.tree.node+json",
}


def check_headers_for_user_disposition_hierarchy_accept_item(
    value: str,
) -> HeadersForUserDispositionHierarchyAcceptItem:
    if value in HEADERS_FOR_USER_DISPOSITION_HIERARCHY_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForUserDispositionHierarchyAcceptItem, unknown_enum("HeadersForUserDispositionHierarchyAcceptItem", value))

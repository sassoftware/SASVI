# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetCollectionAcceptItem = Literal["application/vnd.sas.investigation.triage.logic.expression+json"]

GET_COLLECTION_ACCEPT_ITEM_VALUES: set[GetCollectionAcceptItem] = {
    "application/vnd.sas.investigation.triage.logic.expression+json",
}


def check_get_collection_accept_item(value: str) -> GetCollectionAcceptItem:
    if value in GET_COLLECTION_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetCollectionAcceptItem, unknown_enum("GetCollectionAcceptItem", value))

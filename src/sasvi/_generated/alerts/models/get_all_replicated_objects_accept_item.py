# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetAllReplicatedObjectsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.replicated.object+json"
]

GET_ALL_REPLICATED_OBJECTS_ACCEPT_ITEM_VALUES: set[GetAllReplicatedObjectsAcceptItem] = {
    "application/vnd.sas.investigation.triage.replicated.object+json",
}


def check_get_all_replicated_objects_accept_item(value: str) -> GetAllReplicatedObjectsAcceptItem:
    if value in GET_ALL_REPLICATED_OBJECTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetAllReplicatedObjectsAcceptItem, unknown_enum("GetAllReplicatedObjectsAcceptItem", value))

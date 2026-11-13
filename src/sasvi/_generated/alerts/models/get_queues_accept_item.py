# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetQueuesAcceptItem = Literal["application/vnd.sas.investigation.triage.queue+json"]

GET_QUEUES_ACCEPT_ITEM_VALUES: set[GetQueuesAcceptItem] = {
    "application/vnd.sas.investigation.triage.queue+json",
}


def check_get_queues_accept_item(value: str) -> GetQueuesAcceptItem:
    if value in GET_QUEUES_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetQueuesAcceptItem, unknown_enum("GetQueuesAcceptItem", value))

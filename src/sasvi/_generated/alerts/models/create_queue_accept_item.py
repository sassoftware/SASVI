# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateQueueAcceptItem = Literal[
    "application/vnd.sas.collection+json", "application/vnd.sas.investigation.triage.queue+json"
]

CREATE_QUEUE_ACCEPT_ITEM_VALUES: set[CreateQueueAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.queue+json",
}


def check_create_queue_accept_item(value: str) -> CreateQueueAcceptItem:
    if value in CREATE_QUEUE_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateQueueAcceptItem, unknown_enum("CreateQueueAcceptItem", value))

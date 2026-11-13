# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetExecutionsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.task.execution.history+json"
]

GET_EXECUTIONS_ACCEPT_ITEM_VALUES: set[GetExecutionsAcceptItem] = {
    "application/vnd.sas.investigation.triage.task.execution.history+json",
}


def check_get_executions_accept_item(value: str) -> GetExecutionsAcceptItem:
    if value in GET_EXECUTIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetExecutionsAcceptItem, unknown_enum("GetExecutionsAcceptItem", value))

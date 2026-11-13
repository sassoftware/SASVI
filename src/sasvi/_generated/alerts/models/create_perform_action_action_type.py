# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreatePerformActionActionType = Literal["ASSIGNMENT", "CHECKIN", "CHECKOUT", "REACTIVATE"]

CREATE_PERFORM_ACTION_ACTION_TYPE_VALUES: set[CreatePerformActionActionType] = {
    "ASSIGNMENT",
    "CHECKIN",
    "CHECKOUT",
    "REACTIVATE",
}


def check_create_perform_action_action_type(value: str) -> CreatePerformActionActionType:
    if value in CREATE_PERFORM_ACTION_ACTION_TYPE_VALUES:
        return value
    return cast(CreatePerformActionActionType, unknown_enum("CreatePerformActionActionType", value))

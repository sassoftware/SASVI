# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ActionRequestActionType = Literal["ASSIGNMENT", "CHECKIN", "CHECKOUT", "REACTIVATE"]

ACTION_REQUEST_ACTION_TYPE_VALUES: set[ActionRequestActionType] = {
    "ASSIGNMENT",
    "CHECKIN",
    "CHECKOUT",
    "REACTIVATE",
}


def check_action_request_action_type(value: str) -> ActionRequestActionType:
    if value in ACTION_REQUEST_ACTION_TYPE_VALUES:
        return value
    return cast(ActionRequestActionType, unknown_enum("ActionRequestActionType", value))

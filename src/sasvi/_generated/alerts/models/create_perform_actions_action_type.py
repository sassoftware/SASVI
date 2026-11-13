# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreatePerformActionsActionType = Literal["ASSIGNMENT", "CHECKIN", "CHECKOUT", "REACTIVATE"]

CREATE_PERFORM_ACTIONS_ACTION_TYPE_VALUES: set[CreatePerformActionsActionType] = {
    "ASSIGNMENT",
    "CHECKIN",
    "CHECKOUT",
    "REACTIVATE",
}


def check_create_perform_actions_action_type(value: str) -> CreatePerformActionsActionType:
    if value in CREATE_PERFORM_ACTIONS_ACTION_TYPE_VALUES:
        return value
    return cast(CreatePerformActionsActionType, unknown_enum("CreatePerformActionsActionType", value))

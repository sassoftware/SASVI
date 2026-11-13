# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VariableRepUserSelectionStrategy = Literal["GROUPS", "USERS", "USERS_AND_GROUPS"]

VARIABLE_REP_USER_SELECTION_STRATEGY_VALUES: set[VariableRepUserSelectionStrategy] = {
    "GROUPS",
    "USERS",
    "USERS_AND_GROUPS",
}


def check_variable_rep_user_selection_strategy(value: str) -> VariableRepUserSelectionStrategy:
    if value in VARIABLE_REP_USER_SELECTION_STRATEGY_VALUES:
        return value
    return cast(VariableRepUserSelectionStrategy, unknown_enum("VariableRepUserSelectionStrategy", value))

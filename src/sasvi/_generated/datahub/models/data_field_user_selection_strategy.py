# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

DataFieldUserSelectionStrategy = Literal["GROUPS", "USERS", "USERS_AND_GROUPS"]

DATA_FIELD_USER_SELECTION_STRATEGY_VALUES: set[DataFieldUserSelectionStrategy] = {
    "GROUPS",
    "USERS",
    "USERS_AND_GROUPS",
}


def check_data_field_user_selection_strategy(value: str) -> DataFieldUserSelectionStrategy:
    if value in DATA_FIELD_USER_SELECTION_STRATEGY_VALUES:
        return value
    return cast(DataFieldUserSelectionStrategy, unknown_enum("DataFieldUserSelectionStrategy", value))

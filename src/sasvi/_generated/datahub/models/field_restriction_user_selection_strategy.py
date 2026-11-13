# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FieldRestrictionUserSelectionStrategy = Literal["GROUPS", "USERS", "USERS_AND_GROUPS"]

FIELD_RESTRICTION_USER_SELECTION_STRATEGY_VALUES: set[FieldRestrictionUserSelectionStrategy] = {
    "GROUPS",
    "USERS",
    "USERS_AND_GROUPS",
}


def check_field_restriction_user_selection_strategy(
    value: str,
) -> FieldRestrictionUserSelectionStrategy:
    if value in FIELD_RESTRICTION_USER_SELECTION_STRATEGY_VALUES:
        return value
    return cast(FieldRestrictionUserSelectionStrategy, unknown_enum("FieldRestrictionUserSelectionStrategy", value))

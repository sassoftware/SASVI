# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ActionTableValueType = Literal[
    "BOOLEAN",
    "DATE",
    "DECIMAL",
    "HTML",
    "INTEGER",
    "JSON",
    "REFERENCE_DATA",
    "STRING",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
    "USER_GROUP",
]

ACTION_TABLE_VALUE_TYPE_VALUES: set[ActionTableValueType] = {
    "BOOLEAN",
    "DATE",
    "DECIMAL",
    "HTML",
    "INTEGER",
    "JSON",
    "REFERENCE_DATA",
    "STRING",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
    "USER_GROUP",
}


def check_action_table_value_type(value: str) -> ActionTableValueType:
    if value in ACTION_TABLE_VALUE_TYPE_VALUES:
        return value
    return cast(ActionTableValueType, unknown_enum("ActionTableValueType", value))

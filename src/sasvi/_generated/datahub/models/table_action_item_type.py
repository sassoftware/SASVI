# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TableActionItemType = Literal["tableItem"]

TABLE_ACTION_ITEM_TYPE_VALUES: set[TableActionItemType] = {
    "tableItem",
}


def check_table_action_item_type(value: str) -> TableActionItemType:
    if value in TABLE_ACTION_ITEM_TYPE_VALUES:
        return value
    return cast(TableActionItemType, unknown_enum("TableActionItemType", value))

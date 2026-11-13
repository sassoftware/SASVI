# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SubActionItemType = Literal["subItem"]

SUB_ACTION_ITEM_TYPE_VALUES: set[SubActionItemType] = {
    "subItem",
}


def check_sub_action_item_type(value: str) -> SubActionItemType:
    if value in SUB_ACTION_ITEM_TYPE_VALUES:
        return value
    return cast(SubActionItemType, unknown_enum("SubActionItemType", value))

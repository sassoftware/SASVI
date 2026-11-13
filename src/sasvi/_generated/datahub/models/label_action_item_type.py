# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

LabelActionItemType = Literal["labelItem"]

LABEL_ACTION_ITEM_TYPE_VALUES: set[LabelActionItemType] = {
    "labelItem",
}


def check_label_action_item_type(value: str) -> LabelActionItemType:
    if value in LABEL_ACTION_ITEM_TYPE_VALUES:
        return value
    return cast(LabelActionItemType, unknown_enum("LabelActionItemType", value))

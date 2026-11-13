# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

LabelActionItemLabelType = Literal["HTML", "STRING"]

LABEL_ACTION_ITEM_LABEL_TYPE_VALUES: set[LabelActionItemLabelType] = {
    "HTML",
    "STRING",
}


def check_label_action_item_label_type(value: str) -> LabelActionItemLabelType:
    if value in LABEL_ACTION_ITEM_LABEL_TYPE_VALUES:
        return value
    return cast(LabelActionItemLabelType, unknown_enum("LabelActionItemLabelType", value))

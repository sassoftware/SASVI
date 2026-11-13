# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SelectionType = Literal["id", "mixed", "uri"]

SELECTION_TYPE_VALUES: set[SelectionType] = {
    "id",
    "mixed",
    "uri",
}


def check_selection_type(value: str) -> SelectionType:
    if value in SELECTION_TYPE_VALUES:
        return value
    return cast(SelectionType, unknown_enum("SelectionType", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SheetType = Literal["NOTESHEET", "WORKSHEET"]

SHEET_TYPE_VALUES: set[SheetType] = {
    "NOTESHEET",
    "WORKSHEET",
}


def check_sheet_type(value: str) -> SheetType:
    if value in SHEET_TYPE_VALUES:
        return value
    return cast(SheetType, unknown_enum("SheetType", value))

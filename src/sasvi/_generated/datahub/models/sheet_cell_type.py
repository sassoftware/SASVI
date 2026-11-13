# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SheetCellType = Literal["IMAGE", "LIVE", "STATIC", "TEXT"]

SHEET_CELL_TYPE_VALUES: set[SheetCellType] = {
    "IMAGE",
    "LIVE",
    "STATIC",
    "TEXT",
}


def check_sheet_cell_type(value: str) -> SheetCellType:
    if value in SHEET_CELL_TYPE_VALUES:
        return cast(SheetCellType, value)
    normalized = value.upper()
    if normalized in SHEET_CELL_TYPE_VALUES:
        return cast(SheetCellType, normalized)
    return cast(SheetCellType, unknown_enum("SheetCellType", value))

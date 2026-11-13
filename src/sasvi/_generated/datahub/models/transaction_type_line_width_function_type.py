# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TransactionTypeLineWidthFunctionType = Literal["AVERAGE", "COUNT", "MAX", "MIN", "SUM"]

TRANSACTION_TYPE_LINE_WIDTH_FUNCTION_TYPE_VALUES: set[TransactionTypeLineWidthFunctionType] = {
    "AVERAGE",
    "COUNT",
    "MAX",
    "MIN",
    "SUM",
}


def check_transaction_type_line_width_function_type(
    value: str,
) -> TransactionTypeLineWidthFunctionType:
    if value in TRANSACTION_TYPE_LINE_WIDTH_FUNCTION_TYPE_VALUES:
        return value
    return cast(TransactionTypeLineWidthFunctionType, unknown_enum("TransactionTypeLineWidthFunctionType", value))

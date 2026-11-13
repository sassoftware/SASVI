# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

BulkOperationResultOperation = Literal["CREATE", "UPDATE"]

BULK_OPERATION_RESULT_OPERATION_VALUES: set[BulkOperationResultOperation] = {
    "CREATE",
    "UPDATE",
}


def check_bulk_operation_result_operation(value: str) -> BulkOperationResultOperation:
    if value in BULK_OPERATION_RESULT_OPERATION_VALUES:
        return value
    return cast(BulkOperationResultOperation, unknown_enum("BulkOperationResultOperation", value))

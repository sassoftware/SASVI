# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

LinkBulkOperationResultOperation = Literal["CREATE", "UPDATE"]

LINK_BULK_OPERATION_RESULT_OPERATION_VALUES: set[LinkBulkOperationResultOperation] = {
    "CREATE",
    "UPDATE",
}


def check_link_bulk_operation_result_operation(value: str) -> LinkBulkOperationResultOperation:
    if value in LINK_BULK_OPERATION_RESULT_OPERATION_VALUES:
        return value
    return cast(LinkBulkOperationResultOperation, unknown_enum("LinkBulkOperationResultOperation", value))

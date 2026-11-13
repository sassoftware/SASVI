# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EnrichedBulkOperationResultOperation = Literal["CREATE", "DELETE", "UPDATE"]

ENRICHED_BULK_OPERATION_RESULT_OPERATION_VALUES: set[EnrichedBulkOperationResultOperation] = {
    "CREATE",
    "DELETE",
    "UPDATE",
}


def check_enriched_bulk_operation_result_operation(
    value: str,
) -> EnrichedBulkOperationResultOperation:
    if value in ENRICHED_BULK_OPERATION_RESULT_OPERATION_VALUES:
        return value
    return cast(EnrichedBulkOperationResultOperation, unknown_enum("EnrichedBulkOperationResultOperation", value))

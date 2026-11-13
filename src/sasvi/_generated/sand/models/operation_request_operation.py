# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

OperationRequestOperation = Literal["makeIndexSearchable", "refreshConfiguration"]

OPERATION_REQUEST_OPERATION_VALUES: set[OperationRequestOperation] = {
    "makeIndexSearchable",
    "refreshConfiguration",
}


def check_operation_request_operation(value: str) -> OperationRequestOperation:
    if value in OPERATION_REQUEST_OPERATION_VALUES:
        return value
    return cast(OperationRequestOperation, unknown_enum("OperationRequestOperation", value))

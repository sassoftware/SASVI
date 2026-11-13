# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

DataFieldLogicalDataType = Literal["REFERENCE_DATA", "USER_GROUP"]

DATA_FIELD_LOGICAL_DATA_TYPE_VALUES: set[DataFieldLogicalDataType] = {
    "REFERENCE_DATA",
    "USER_GROUP",
}


def check_data_field_logical_data_type(value: str) -> DataFieldLogicalDataType:
    if value in DATA_FIELD_LOGICAL_DATA_TYPE_VALUES:
        return value
    return cast(DataFieldLogicalDataType, unknown_enum("DataFieldLogicalDataType", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

DataFieldDataType = Literal[
    "BOOLEAN",
    "DATE",
    "DOUBLE",
    "FLOAT",
    "INTEGER",
    "JSON",
    "LONG",
    "NUMERIC",
    "REFERENCE_DATA",
    "SMALLINT",
    "STRING",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
    "USER_GROUP"
]

DATA_FIELD_DATA_TYPE_VALUES: set[DataFieldDataType] = {
    "BOOLEAN",
    "DATE",
    "DOUBLE",
    "FLOAT",
    "INTEGER",
    "JSON",
    "LONG",
    "NUMERIC",
    "REFERENCE_DATA",
    "SMALLINT",
    "STRING",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
    "USER_GROUP"
}


def check_data_field_data_type(value: str) -> DataFieldDataType:
    if value in DATA_FIELD_DATA_TYPE_VALUES:
        return value
    return cast(DataFieldDataType, unknown_enum("DataFieldDataType", value))

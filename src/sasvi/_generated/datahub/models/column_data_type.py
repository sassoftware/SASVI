# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ColumnDataType = Literal[
    "BOOLEAN",
    "DATE",
    "DOUBLE",
    "FLOAT",
    "INTEGER",
    "JSON",
    "LONG",
    "NUMERIC",
    "OTHER",
    "SMALLINT",
    "STRING",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
]

COLUMN_DATA_TYPE_VALUES: set[ColumnDataType] = {
    "BOOLEAN",
    "DATE",
    "DOUBLE",
    "FLOAT",
    "INTEGER",
    "JSON",
    "LONG",
    "NUMERIC",
    "OTHER",
    "SMALLINT",
    "STRING",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
}


def check_column_data_type(value: str) -> ColumnDataType:
    if value in COLUMN_DATA_TYPE_VALUES:
        return value
    return cast(ColumnDataType, unknown_enum("ColumnDataType", value))

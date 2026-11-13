# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FieldRestrictionFieldDataType = Literal[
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
    "USER_GROUP",
]

FIELD_RESTRICTION_FIELD_DATA_TYPE_VALUES: set[FieldRestrictionFieldDataType] = {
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
    "USER_GROUP",
}


def check_field_restriction_field_data_type(value: str) -> FieldRestrictionFieldDataType:
    if value in FIELD_RESTRICTION_FIELD_DATA_TYPE_VALUES:
        return value
    return cast(FieldRestrictionFieldDataType, unknown_enum("FieldRestrictionFieldDataType", value))

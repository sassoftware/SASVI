# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VariableRepType = Literal[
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
    "USER_GROUP",
    "DURATION"
]

VARIABLE_REP_TYPE_VALUES: set[VariableRepType] = {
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
    "USER_GROUP",
    "DURATION"
}


def check_variable_rep_type(value: str) -> VariableRepType:
    if value in VARIABLE_REP_TYPE_VALUES:
        return value
    return cast(VariableRepType, unknown_enum("VariableRepType", value))

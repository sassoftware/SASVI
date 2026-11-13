# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeFieldType = Literal[
    "boolean",
    "date",
    "double",
    "float",
    "geoPoint",
    "geoShape",
    "integer",
    "long",
    "nested",
    "object",
    "text",
]

TYPE_FIELD_TYPE_VALUES: set[TypeFieldType] = {
    "boolean",
    "date",
    "double",
    "float",
    "geoPoint",
    "geoShape",
    "integer",
    "long",
    "nested",
    "object",
    "text",
}


def check_type_field_type(value: str) -> TypeFieldType:
    if value in TYPE_FIELD_TYPE_VALUES:
        return value
    return cast(TypeFieldType, unknown_enum("TypeFieldType", value))

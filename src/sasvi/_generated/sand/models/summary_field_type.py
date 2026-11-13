# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SummaryFieldType = Literal["boolean", "date", "double", "float", "integer", "long", "text"]

SUMMARY_FIELD_TYPE_VALUES: set[SummaryFieldType] = {
    "boolean",
    "date",
    "double",
    "float",
    "integer",
    "long",
    "text",
}


def check_summary_field_type(value: str) -> SummaryFieldType:
    if value in SUMMARY_FIELD_TYPE_VALUES:
        return value
    return cast(SummaryFieldType, unknown_enum("SummaryFieldType", value))

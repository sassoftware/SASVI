# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationResponseTypeTableColumnType = Literal[
    "boolean", "date", "double", "float", "integer", "long", "text"
]

VISUALIZATION_RESPONSE_TYPE_TABLE_COLUMN_TYPE_VALUES: set[
    VisualizationResponseTypeTableColumnType
] = {
    "boolean",
    "date",
    "double",
    "float",
    "integer",
    "long",
    "text",
}


def check_visualization_response_type_table_column_type(
    value: str,
) -> VisualizationResponseTypeTableColumnType:
    if value in VISUALIZATION_RESPONSE_TYPE_TABLE_COLUMN_TYPE_VALUES:
        return value
    return cast(VisualizationResponseTypeTableColumnType, unknown_enum("VisualizationResponseTypeTableColumnType", value))

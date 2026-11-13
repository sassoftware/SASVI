# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AssistedSearchVisualizationTypeResponseVisualizationType = Literal[
    "map", "relationship", "summary", "table"
]

ASSISTED_SEARCH_VISUALIZATION_TYPE_RESPONSE_VISUALIZATION_TYPE_VALUES: set[
    AssistedSearchVisualizationTypeResponseVisualizationType
] = {
    "map",
    "relationship",
    "summary",
    "table",
}


def check_assisted_search_visualization_type_response_visualization_type(
    value: str,
) -> AssistedSearchVisualizationTypeResponseVisualizationType:
    if value in ASSISTED_SEARCH_VISUALIZATION_TYPE_RESPONSE_VISUALIZATION_TYPE_VALUES:
        return value
    return cast(AssistedSearchVisualizationTypeResponseVisualizationType, unknown_enum("AssistedSearchVisualizationTypeResponseVisualizationType", value))

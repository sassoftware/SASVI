# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AssistedSearchResponseVisualizationType = Literal["map", "relationship", "summary", "table"]

ASSISTED_SEARCH_RESPONSE_VISUALIZATION_TYPE_VALUES: set[AssistedSearchResponseVisualizationType] = {
    "map",
    "relationship",
    "summary",
    "table",
}


def check_assisted_search_response_visualization_type(
    value: str,
) -> AssistedSearchResponseVisualizationType:
    if value in ASSISTED_SEARCH_RESPONSE_VISUALIZATION_TYPE_VALUES:
        return value
    return cast(AssistedSearchResponseVisualizationType, unknown_enum("AssistedSearchResponseVisualizationType", value))

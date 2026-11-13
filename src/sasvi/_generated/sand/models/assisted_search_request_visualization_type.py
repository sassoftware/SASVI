# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AssistedSearchRequestVisualizationType = Literal["map", "relationship", "summary", "table"]

ASSISTED_SEARCH_REQUEST_VISUALIZATION_TYPE_VALUES: set[AssistedSearchRequestVisualizationType] = {
    "map",
    "relationship",
    "summary",
    "table",
}


def check_assisted_search_request_visualization_type(
    value: str,
) -> AssistedSearchRequestVisualizationType:
    if value in ASSISTED_SEARCH_REQUEST_VISUALIZATION_TYPE_VALUES:
        return value
    return cast(AssistedSearchRequestVisualizationType, unknown_enum("AssistedSearchRequestVisualizationType", value))

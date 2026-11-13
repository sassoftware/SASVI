# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationResponseType = Literal[
    "facets", "hits", "map", "mapFeature", "summary", "table", "timebar", "timeline"
]

VISUALIZATION_RESPONSE_TYPE_VALUES: set[VisualizationResponseType] = {
    "facets",
    "hits",
    "map",
    "mapFeature",
    "summary",
    "table",
    "timebar",
    "timeline",
}


def check_visualization_response_type(value: str) -> VisualizationResponseType:
    if value in VISUALIZATION_RESPONSE_TYPE_VALUES:
        return value
    return cast(VisualizationResponseType, unknown_enum("VisualizationResponseType", value))

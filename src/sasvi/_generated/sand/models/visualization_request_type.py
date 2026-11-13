# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationRequestType = Literal[
    "facets", "hits", "map", "mapFeature", "summary", "table", "timebar", "timeline"
]

VISUALIZATION_REQUEST_TYPE_VALUES: set[VisualizationRequestType] = {
    "facets",
    "hits",
    "map",
    "mapFeature",
    "summary",
    "table",
    "timebar",
    "timeline",
}


def check_visualization_request_type(value: str) -> VisualizationRequestType:
    if value in VISUALIZATION_REQUEST_TYPE_VALUES:
        return value
    return cast(VisualizationRequestType, unknown_enum("VisualizationRequestType", value))

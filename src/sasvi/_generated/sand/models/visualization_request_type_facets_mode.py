# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationRequestTypeFacetsMode = Literal["filter", "selection"]

VISUALIZATION_REQUEST_TYPE_FACETS_MODE_VALUES: set[VisualizationRequestTypeFacetsMode] = {
    "filter",
    "selection",
}


def check_visualization_request_type_facets_mode(value: str) -> VisualizationRequestTypeFacetsMode:
    if value in VISUALIZATION_REQUEST_TYPE_FACETS_MODE_VALUES:
        return value
    return cast(VisualizationRequestTypeFacetsMode, unknown_enum("VisualizationRequestTypeFacetsMode", value))

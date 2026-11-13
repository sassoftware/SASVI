# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationRequestOrderDirection = Literal["ascending", "descending"]

VISUALIZATION_REQUEST_ORDER_DIRECTION_VALUES: set[VisualizationRequestOrderDirection] = {
    "ascending",
    "descending",
}


def check_visualization_request_order_direction(value: str) -> VisualizationRequestOrderDirection:
    if value in VISUALIZATION_REQUEST_ORDER_DIRECTION_VALUES:
        return value
    return cast(VisualizationRequestOrderDirection, unknown_enum("VisualizationRequestOrderDirection", value))

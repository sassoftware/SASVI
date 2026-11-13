# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationRequestOrderFieldDirection = Literal["ascending", "descending"]

VISUALIZATION_REQUEST_ORDER_FIELD_DIRECTION_VALUES: set[VisualizationRequestOrderFieldDirection] = {
    "ascending",
    "descending",
}


def check_visualization_request_order_field_direction(
    value: str,
) -> VisualizationRequestOrderFieldDirection:
    if value in VISUALIZATION_REQUEST_ORDER_FIELD_DIRECTION_VALUES:
        return value
    return cast(VisualizationRequestOrderFieldDirection, unknown_enum("VisualizationRequestOrderFieldDirection", value))

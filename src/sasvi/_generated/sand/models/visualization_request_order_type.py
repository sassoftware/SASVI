# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationRequestOrderType = Literal["doc", "field", "score"]

VISUALIZATION_REQUEST_ORDER_TYPE_VALUES: set[VisualizationRequestOrderType] = {
    "doc",
    "field",
    "score",
}


def check_visualization_request_order_type(value: str) -> VisualizationRequestOrderType:
    if value in VISUALIZATION_REQUEST_ORDER_TYPE_VALUES:
        return value
    return cast(VisualizationRequestOrderType, unknown_enum("VisualizationRequestOrderType", value))

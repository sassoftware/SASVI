# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationResponseTypeTimelineInterval = Literal[
    "day",
    "fiftyYear",
    "hour",
    "minute",
    "month",
    "oneHundredYear",
    "quarter",
    "second",
    "tenYear",
    "week",
    "year",
]

VISUALIZATION_RESPONSE_TYPE_TIMELINE_INTERVAL_VALUES: set[
    VisualizationResponseTypeTimelineInterval
] = {
    "day",
    "fiftyYear",
    "hour",
    "minute",
    "month",
    "oneHundredYear",
    "quarter",
    "second",
    "tenYear",
    "week",
    "year",
}


def check_visualization_response_type_timeline_interval(
    value: str,
) -> VisualizationResponseTypeTimelineInterval:
    if value in VISUALIZATION_RESPONSE_TYPE_TIMELINE_INTERVAL_VALUES:
        return value
    return cast(VisualizationResponseTypeTimelineInterval, unknown_enum("VisualizationResponseTypeTimelineInterval", value))

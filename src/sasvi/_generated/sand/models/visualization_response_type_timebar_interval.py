# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationResponseTypeTimebarInterval = Literal[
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

VISUALIZATION_RESPONSE_TYPE_TIMEBAR_INTERVAL_VALUES: set[
    VisualizationResponseTypeTimebarInterval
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


def check_visualization_response_type_timebar_interval(
    value: str,
) -> VisualizationResponseTypeTimebarInterval:
    if value in VISUALIZATION_RESPONSE_TYPE_TIMEBAR_INTERVAL_VALUES:
        return value
    return cast(VisualizationResponseTypeTimebarInterval, unknown_enum("VisualizationResponseTypeTimebarInterval", value))

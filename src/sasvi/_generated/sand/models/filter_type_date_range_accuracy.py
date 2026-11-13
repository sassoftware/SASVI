# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FilterTypeDateRangeAccuracy = Literal[
    "day", "hour", "millisecond", "minute", "month", "second", "year"
]

FILTER_TYPE_DATE_RANGE_ACCURACY_VALUES: set[FilterTypeDateRangeAccuracy] = {
    "day",
    "hour",
    "millisecond",
    "minute",
    "month",
    "second",
    "year",
}


def check_filter_type_date_range_accuracy(value: str) -> FilterTypeDateRangeAccuracy:
    if value in FILTER_TYPE_DATE_RANGE_ACCURACY_VALUES:
        return value
    return cast(FilterTypeDateRangeAccuracy, unknown_enum("FilterTypeDateRangeAccuracy", value))

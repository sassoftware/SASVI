# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SortCriteriaSortOrder = Literal["asc", "desc"]

SORT_CRITERIA_SORT_ORDER_VALUES: set[SortCriteriaSortOrder] = {
    "asc",
    "desc",
}


def check_sort_criteria_sort_order(value: str) -> SortCriteriaSortOrder:
    if value in SORT_CRITERIA_SORT_ORDER_VALUES:
        return value
    return cast(SortCriteriaSortOrder, unknown_enum("SortCriteriaSortOrder", value))

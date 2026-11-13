# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FilterTypeShapeRelation = Literal["contains", "disjoint", "intersects", "within"]

FILTER_TYPE_SHAPE_RELATION_VALUES: set[FilterTypeShapeRelation] = {
    "contains",
    "disjoint",
    "intersects",
    "within",
}


def check_filter_type_shape_relation(value: str) -> FilterTypeShapeRelation:
    if value in FILTER_TYPE_SHAPE_RELATION_VALUES:
        return value
    return cast(FilterTypeShapeRelation, unknown_enum("FilterTypeShapeRelation", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

RelationshipTypeDashType = Literal[
    "dashDot", "dashed", "dotted", "longDash", "longDashDot", "longDashDotDot", "shortDash", "solid"
]

RELATIONSHIP_TYPE_DASH_TYPE_VALUES: set[RelationshipTypeDashType] = {
    "dashDot",
    "dashed",
    "dotted",
    "longDash",
    "longDashDot",
    "longDashDotDot",
    "shortDash",
    "solid",
}


def check_relationship_type_dash_type(value: str) -> RelationshipTypeDashType:
    if value in RELATIONSHIP_TYPE_DASH_TYPE_VALUES:
        return value
    return cast(RelationshipTypeDashType, unknown_enum("RelationshipTypeDashType", value))

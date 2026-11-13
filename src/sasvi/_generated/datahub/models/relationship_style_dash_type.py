# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

RelationshipStyleDashType = Literal[
    "dashDot", "dashed", "dotted", "longDash", "longDashDot", "longDashDotDot", "shortDash", "solid"
]

RELATIONSHIP_STYLE_DASH_TYPE_VALUES: set[RelationshipStyleDashType] = {
    "dashDot",
    "dashed",
    "dotted",
    "longDash",
    "longDashDot",
    "longDashDotDot",
    "shortDash",
    "solid",
}


def check_relationship_style_dash_type(value: str) -> RelationshipStyleDashType:
    if value in RELATIONSHIP_STYLE_DASH_TYPE_VALUES:
        return value
    return cast(RelationshipStyleDashType, unknown_enum("RelationshipStyleDashType", value))

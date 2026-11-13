# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeCategory = Literal[
    "alert", "entity", "entityRelationship", "resolvedEntity", "resolvedEntityRelationship",
    "transactionRelationship"
]

TYPE_CATEGORY_VALUES: set[TypeCategory] = {
    "alert",
    "entity",
    "entityRelationship",
    "resolvedEntity",
    "resolvedEntityRelationship",
    "transactionRelationship"
}


def check_type_category(value: str) -> TypeCategory:
    if value in TYPE_CATEGORY_VALUES:
        return value
    return cast(TypeCategory, unknown_enum("TypeCategory", value))

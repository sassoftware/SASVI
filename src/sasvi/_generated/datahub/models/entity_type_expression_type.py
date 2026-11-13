# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeExpressionType = Literal[
    "ArithExpr", "BoolExpr", "Conditional", "FieldRef", "Function", "Literal", "StrExpr"
]

ENTITY_TYPE_EXPRESSION_TYPE_VALUES: set[EntityTypeExpressionType] = {
    "ArithExpr",
    "BoolExpr",
    "Conditional",
    "FieldRef",
    "Function",
    "Literal",
    "StrExpr",
}


def check_entity_type_expression_type(value: str) -> EntityTypeExpressionType:
    if value in ENTITY_TYPE_EXPRESSION_TYPE_VALUES:
        return value
    return cast(EntityTypeExpressionType, unknown_enum("EntityTypeExpressionType", value))

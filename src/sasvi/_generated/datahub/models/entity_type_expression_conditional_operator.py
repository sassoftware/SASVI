# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeExpressionConditionalOperator = Literal[
    "BETWEEN",
    "CONTAINS",
    "ENDS_WITH",
    "EQ",
    "GE",
    "GT",
    "IN",
    "IS_NOT_NULL",
    "IS_NULL",
    "LE",
    "LT",
    "NE",
    "NOT_IN",
    "STARTS_WITH",
]

ENTITY_TYPE_EXPRESSION_CONDITIONAL_OPERATOR_VALUES: set[EntityTypeExpressionConditionalOperator] = {
    "BETWEEN",
    "CONTAINS",
    "ENDS_WITH",
    "EQ",
    "GE",
    "GT",
    "IN",
    "IS_NOT_NULL",
    "IS_NULL",
    "LE",
    "LT",
    "NE",
    "NOT_IN",
    "STARTS_WITH",
}


def check_entity_type_expression_conditional_operator(
    value: str,
) -> EntityTypeExpressionConditionalOperator:
    if value in ENTITY_TYPE_EXPRESSION_CONDITIONAL_OPERATOR_VALUES:
        return value
    return cast(EntityTypeExpressionConditionalOperator, unknown_enum("EntityTypeExpressionConditionalOperator", value))

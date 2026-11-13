# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeExpressionArithmeticOperator = Literal["ADD", "DIV", "MINUS", "PROD"]

ENTITY_TYPE_EXPRESSION_ARITHMETIC_OPERATOR_VALUES: set[EntityTypeExpressionArithmeticOperator] = {
    "ADD",
    "DIV",
    "MINUS",
    "PROD",
}


def check_entity_type_expression_arithmetic_operator(
    value: str,
) -> EntityTypeExpressionArithmeticOperator:
    if value in ENTITY_TYPE_EXPRESSION_ARITHMETIC_OPERATOR_VALUES:
        return value
    return cast(EntityTypeExpressionArithmeticOperator, unknown_enum("EntityTypeExpressionArithmeticOperator", value))

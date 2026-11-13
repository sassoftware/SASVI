# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeExpressionLogicalOperator = Literal["AND", "NOT", "OR"]

ENTITY_TYPE_EXPRESSION_LOGICAL_OPERATOR_VALUES: set[EntityTypeExpressionLogicalOperator] = {
    "AND",
    "NOT",
    "OR",
}


def check_entity_type_expression_logical_operator(
    value: str,
) -> EntityTypeExpressionLogicalOperator:
    if value in ENTITY_TYPE_EXPRESSION_LOGICAL_OPERATOR_VALUES:
        return value
    return cast(EntityTypeExpressionLogicalOperator, unknown_enum("EntityTypeExpressionLogicalOperator", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeExpressionStringOperator = Literal["CONCAT"]

ENTITY_TYPE_EXPRESSION_STRING_OPERATOR_VALUES: set[EntityTypeExpressionStringOperator] = {
    "CONCAT",
}


def check_entity_type_expression_string_operator(value: str) -> EntityTypeExpressionStringOperator:
    if value in ENTITY_TYPE_EXPRESSION_STRING_OPERATOR_VALUES:
        return value
    return cast(EntityTypeExpressionStringOperator, unknown_enum("EntityTypeExpressionStringOperator", value))

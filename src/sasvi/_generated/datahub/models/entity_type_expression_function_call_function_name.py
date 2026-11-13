# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeExpressionFunctionCallFunctionName = Literal[
    "LOWERCASE", "MOD", "POW", "TO_DATE", "TO_NUMBER", "TO_STRING", "UPPERCASE"
]

ENTITY_TYPE_EXPRESSION_FUNCTION_CALL_FUNCTION_NAME_VALUES: set[
    EntityTypeExpressionFunctionCallFunctionName
] = {
    "LOWERCASE",
    "MOD",
    "POW",
    "TO_DATE",
    "TO_NUMBER",
    "TO_STRING",
    "UPPERCASE",
}


def check_entity_type_expression_function_call_function_name(
    value: str,
) -> EntityTypeExpressionFunctionCallFunctionName:
    if value in ENTITY_TYPE_EXPRESSION_FUNCTION_CALL_FUNCTION_NAME_VALUES:
        return value
    return cast(EntityTypeExpressionFunctionCallFunctionName, unknown_enum("EntityTypeExpressionFunctionCallFunctionName", value))

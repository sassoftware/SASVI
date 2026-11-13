# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateLogicExpressionAcceptItem = Literal[
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.logic.expression+json",
]

CREATE_LOGIC_EXPRESSION_ACCEPT_ITEM_VALUES: set[CreateLogicExpressionAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.logic.expression+json",
}


def check_create_logic_expression_accept_item(value: str) -> CreateLogicExpressionAcceptItem:
    if value in CREATE_LOGIC_EXPRESSION_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateLogicExpressionAcceptItem, unknown_enum("CreateLogicExpressionAcceptItem", value))

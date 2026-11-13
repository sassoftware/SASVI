# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

SolutionPublishResultItemType = Literal[
    "CONTEXT_MAPPING", "ENTITY_TYPE", "FLOW", "PAGE_TEMPLATE", "WORKFLOW_TEMPLATE"
]

SOLUTION_PUBLISH_RESULT_ITEM_TYPE_VALUES: set[SolutionPublishResultItemType] = {
    "CONTEXT_MAPPING",
    "ENTITY_TYPE",
    "FLOW",
    "PAGE_TEMPLATE",
    "WORKFLOW_TEMPLATE",
}


def check_solution_publish_result_item_type(value: str) -> SolutionPublishResultItemType:
    if value in SOLUTION_PUBLISH_RESULT_ITEM_TYPE_VALUES:
        return value
    return cast(SolutionPublishResultItemType, unknown_enum("SolutionPublishResultItemType", value))

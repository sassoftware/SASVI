# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeSummaryType = Literal["MANAGED", "SOURCE"]

ENTITY_TYPE_SUMMARY_TYPE_VALUES: set[EntityTypeSummaryType] = {
    "MANAGED",
    "SOURCE",
}


def check_entity_type_summary_type(value: str) -> EntityTypeSummaryType:
    if value in ENTITY_TYPE_SUMMARY_TYPE_VALUES:
        return value
    return cast(EntityTypeSummaryType, unknown_enum("EntityTypeSummaryType", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeType = Literal["MANAGED", "SOURCE"]

ENTITY_TYPE_TYPE_VALUES: set[EntityTypeType] = {
    "MANAGED",
    "SOURCE",
}


def check_entity_type_type(value: str) -> EntityTypeType:
    if value in ENTITY_TYPE_TYPE_VALUES:
        return value
    return cast(EntityTypeType, unknown_enum("EntityTypeType", value))

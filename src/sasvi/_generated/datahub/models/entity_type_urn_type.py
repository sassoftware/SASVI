# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeUrnType = Literal["RANDOM_DIGITS", "SEQUENTIAL", "UUID"]

ENTITY_TYPE_URN_TYPE_VALUES: set[EntityTypeUrnType] = {
    "RANDOM_DIGITS",
    "SEQUENTIAL",
    "UUID",
}


def check_entity_type_urn_type(value: str) -> EntityTypeUrnType:
    if value in ENTITY_TYPE_URN_TYPE_VALUES:
        return value
    return cast(EntityTypeUrnType, unknown_enum("EntityTypeUrnType", value))

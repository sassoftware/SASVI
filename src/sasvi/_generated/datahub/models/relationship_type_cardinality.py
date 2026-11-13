# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

RelationshipTypeCardinality = Literal["MANY_TO_MANY", "MANY_TO_ONE", "ONE_TO_MANY", "ONE_TO_ONE"]

RELATIONSHIP_TYPE_CARDINALITY_VALUES: set[RelationshipTypeCardinality] = {
    "MANY_TO_MANY",
    "MANY_TO_ONE",
    "ONE_TO_MANY",
    "ONE_TO_ONE",
}


def check_relationship_type_cardinality(value: str) -> RelationshipTypeCardinality:
    if value in RELATIONSHIP_TYPE_CARDINALITY_VALUES:
        return value
    return cast(RelationshipTypeCardinality, unknown_enum("RelationshipTypeCardinality", value))

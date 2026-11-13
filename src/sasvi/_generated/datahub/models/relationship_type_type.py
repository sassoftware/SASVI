# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

RelationshipTypeType = Literal["DIRECT_CHILD", "LINK"]

RELATIONSHIP_TYPE_TYPE_VALUES: set[RelationshipTypeType] = {
    "DIRECT_CHILD",
    "LINK",
}


def check_relationship_type_type(value: str) -> RelationshipTypeType:
    if value in RELATIONSHIP_TYPE_TYPE_VALUES:
        return value
    return cast(RelationshipTypeType, unknown_enum("RelationshipTypeType", value))

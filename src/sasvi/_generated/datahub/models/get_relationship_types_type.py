# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetRelationshipTypesType = Literal["DIRECT_CHILD", "LINK"]

GET_RELATIONSHIP_TYPES_TYPE_VALUES: set[GetRelationshipTypesType] = {
    "DIRECT_CHILD",
    "LINK",
}


def check_get_relationship_types_type(value: str) -> GetRelationshipTypesType:
    if value in GET_RELATIONSHIP_TYPES_TYPE_VALUES:
        return value
    return cast(GetRelationshipTypesType, unknown_enum("GetRelationshipTypesType", value))

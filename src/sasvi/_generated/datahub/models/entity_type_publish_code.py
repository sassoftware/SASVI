# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypePublishCode = Literal["MODIFIED", "OPEN", "PUBLISHED"]

ENTITY_TYPE_PUBLISH_CODE_VALUES: set[EntityTypePublishCode] = {
    "MODIFIED",
    "OPEN",
    "PUBLISHED",
}


def check_entity_type_publish_code(value: str) -> EntityTypePublishCode:
    if value in ENTITY_TYPE_PUBLISH_CODE_VALUES:
        return value
    return cast(EntityTypePublishCode, unknown_enum("EntityTypePublishCode", value))

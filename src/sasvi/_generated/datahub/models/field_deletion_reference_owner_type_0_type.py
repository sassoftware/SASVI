# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FieldDeletionReferenceOwnerType0Type = Literal[
    "CHILD_ENTITY", "ENTITY", "RELATIONSHIP", "TRANSACTION"
]

FIELD_DELETION_REFERENCE_OWNER_TYPE_0_TYPE_VALUES: set[FieldDeletionReferenceOwnerType0Type] = {
    "CHILD_ENTITY",
    "ENTITY",
    "RELATIONSHIP",
    "TRANSACTION",
}


def check_field_deletion_reference_owner_type_0_type(
    value: str,
) -> FieldDeletionReferenceOwnerType0Type:
    if value in FIELD_DELETION_REFERENCE_OWNER_TYPE_0_TYPE_VALUES:
        return value
    return cast(FieldDeletionReferenceOwnerType0Type, unknown_enum("FieldDeletionReferenceOwnerType0Type", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FieldDeletionReferenceOwnerType0Storage = Literal["EXTERNAL", "INTERNAL"]

FIELD_DELETION_REFERENCE_OWNER_TYPE_0_STORAGE_VALUES: set[
    FieldDeletionReferenceOwnerType0Storage
] = {
    "EXTERNAL",
    "INTERNAL",
}


def check_field_deletion_reference_owner_type_0_storage(
    value: str,
) -> FieldDeletionReferenceOwnerType0Storage:
    if value in FIELD_DELETION_REFERENCE_OWNER_TYPE_0_STORAGE_VALUES:
        return value
    return cast(FieldDeletionReferenceOwnerType0Storage, unknown_enum("FieldDeletionReferenceOwnerType0Storage", value))

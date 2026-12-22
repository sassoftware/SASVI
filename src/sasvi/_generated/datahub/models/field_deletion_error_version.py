# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

FieldDeletionErrorVersion = Literal[1]

FIELD_DELETION_ERROR_VERSION_VALUES: set[FieldDeletionErrorVersion] = {
    1,
}


def check_field_deletion_error_version(value: int) -> FieldDeletionErrorVersion:
    if value in FIELD_DELETION_ERROR_VERSION_VALUES:
        return value
    return cast(FieldDeletionErrorVersion, unknown_enum("FieldDeletionErrorVersion", value))

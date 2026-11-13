# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

MaskedFieldConfigurationType = Literal["full", "none", "partial"]

MASKED_FIELD_CONFIGURATION_TYPE_VALUES: set[MaskedFieldConfigurationType] = {
    "full",
    "none",
    "partial",
}


def check_masked_field_configuration_type(value: str) -> MaskedFieldConfigurationType:
    if value in MASKED_FIELD_CONFIGURATION_TYPE_VALUES:
        return value
    return cast(MaskedFieldConfigurationType, unknown_enum("MaskedFieldConfigurationType", value))

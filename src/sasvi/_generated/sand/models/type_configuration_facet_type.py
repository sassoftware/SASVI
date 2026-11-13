# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetType = Literal["dateRange", "range", "terms", "type"]

TYPE_CONFIGURATION_FACET_TYPE_VALUES: set[TypeConfigurationFacetType] = {
    "dateRange",
    "range",
    "terms",
    "type",
}


def check_type_configuration_facet_type(value: str) -> TypeConfigurationFacetType:
    if value in TYPE_CONFIGURATION_FACET_TYPE_VALUES:
        return value
    return cast(TypeConfigurationFacetType, unknown_enum("TypeConfigurationFacetType", value))

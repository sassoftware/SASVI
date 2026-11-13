# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetRangeFilterToType = Literal["lt", "lte"]

TYPE_CONFIGURATION_FACET_RANGE_FILTER_TO_TYPE_VALUES: set[
    TypeConfigurationFacetRangeFilterToType
] = {
    "lt",
    "lte",
}


def check_type_configuration_facet_range_filter_to_type(
    value: str,
) -> TypeConfigurationFacetRangeFilterToType:
    if value in TYPE_CONFIGURATION_FACET_RANGE_FILTER_TO_TYPE_VALUES:
        return value
    return cast(TypeConfigurationFacetRangeFilterToType, unknown_enum("TypeConfigurationFacetRangeFilterToType", value))

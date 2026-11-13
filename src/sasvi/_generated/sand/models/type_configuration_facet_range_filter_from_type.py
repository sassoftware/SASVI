# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetRangeFilterFromType = Literal["gt", "gte"]

TYPE_CONFIGURATION_FACET_RANGE_FILTER_FROM_TYPE_VALUES: set[
    TypeConfigurationFacetRangeFilterFromType
] = {
    "gt",
    "gte",
}


def check_type_configuration_facet_range_filter_from_type(
    value: str,
) -> TypeConfigurationFacetRangeFilterFromType:
    if value in TYPE_CONFIGURATION_FACET_RANGE_FILTER_FROM_TYPE_VALUES:
        return value
    return cast(TypeConfigurationFacetRangeFilterFromType, unknown_enum("TypeConfigurationFacetRangeFilterFromType", value))

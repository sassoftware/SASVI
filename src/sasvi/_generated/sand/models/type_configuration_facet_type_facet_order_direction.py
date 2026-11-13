# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetTypeFacetOrderDirection = Literal["asc", "desc"]

TYPE_CONFIGURATION_FACET_TYPE_FACET_ORDER_DIRECTION_VALUES: set[
    TypeConfigurationFacetTypeFacetOrderDirection
] = {
    "asc",
    "desc",
}


def check_type_configuration_facet_type_facet_order_direction(
    value: str,
) -> TypeConfigurationFacetTypeFacetOrderDirection:
    if value in TYPE_CONFIGURATION_FACET_TYPE_FACET_ORDER_DIRECTION_VALUES:
        return value
    return cast(TypeConfigurationFacetTypeFacetOrderDirection, unknown_enum("TypeConfigurationFacetTypeFacetOrderDirection", value))

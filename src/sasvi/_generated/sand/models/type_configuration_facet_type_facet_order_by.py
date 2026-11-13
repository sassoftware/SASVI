# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetTypeFacetOrderBy = Literal["alpha", "count"]

TYPE_CONFIGURATION_FACET_TYPE_FACET_ORDER_BY_VALUES: set[TypeConfigurationFacetTypeFacetOrderBy] = {
    "alpha",
    "count",
}


def check_type_configuration_facet_type_facet_order_by(
    value: str,
) -> TypeConfigurationFacetTypeFacetOrderBy:
    if value in TYPE_CONFIGURATION_FACET_TYPE_FACET_ORDER_BY_VALUES:
        return value
    return cast(TypeConfigurationFacetTypeFacetOrderBy, unknown_enum("TypeConfigurationFacetTypeFacetOrderBy", value))

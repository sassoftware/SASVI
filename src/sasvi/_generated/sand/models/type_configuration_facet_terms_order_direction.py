# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetTermsOrderDirection = Literal["asc", "desc"]

TYPE_CONFIGURATION_FACET_TERMS_ORDER_DIRECTION_VALUES: set[
    TypeConfigurationFacetTermsOrderDirection
] = {
    "asc",
    "desc",
}


def check_type_configuration_facet_terms_order_direction(
    value: str,
) -> TypeConfigurationFacetTermsOrderDirection:
    if value in TYPE_CONFIGURATION_FACET_TERMS_ORDER_DIRECTION_VALUES:
        return value
    return cast(TypeConfigurationFacetTermsOrderDirection, unknown_enum("TypeConfigurationFacetTermsOrderDirection", value))

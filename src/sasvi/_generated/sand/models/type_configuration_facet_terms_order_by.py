# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetTermsOrderBy = Literal["alpha", "count"]

TYPE_CONFIGURATION_FACET_TERMS_ORDER_BY_VALUES: set[TypeConfigurationFacetTermsOrderBy] = {
    "alpha",
    "count",
}


def check_type_configuration_facet_terms_order_by(value: str) -> TypeConfigurationFacetTermsOrderBy:
    if value in TYPE_CONFIGURATION_FACET_TERMS_ORDER_BY_VALUES:
        return value
    return cast(TypeConfigurationFacetTermsOrderBy, unknown_enum("TypeConfigurationFacetTermsOrderBy", value))

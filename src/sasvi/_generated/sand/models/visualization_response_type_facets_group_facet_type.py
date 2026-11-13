# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationResponseTypeFacetsGroupFacetType = Literal["dateRange", "range", "terms", "type"]

VISUALIZATION_RESPONSE_TYPE_FACETS_GROUP_FACET_TYPE_VALUES: set[
    VisualizationResponseTypeFacetsGroupFacetType
] = {
    "dateRange",
    "range",
    "terms",
    "type",
}


def check_visualization_response_type_facets_group_facet_type(
    value: str,
) -> VisualizationResponseTypeFacetsGroupFacetType:
    if value in VISUALIZATION_RESPONSE_TYPE_FACETS_GROUP_FACET_TYPE_VALUES:
        return value
    return cast(VisualizationResponseTypeFacetsGroupFacetType, unknown_enum("VisualizationResponseTypeFacetsGroupFacetType", value))

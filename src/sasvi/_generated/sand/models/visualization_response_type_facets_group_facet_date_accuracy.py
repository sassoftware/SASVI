# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

VisualizationResponseTypeFacetsGroupFacetDateAccuracy = Literal[
    "day", "hour", "millisecond", "minute", "month", "second", "year"
]

VISUALIZATION_RESPONSE_TYPE_FACETS_GROUP_FACET_DATE_ACCURACY_VALUES: set[
    VisualizationResponseTypeFacetsGroupFacetDateAccuracy
] = {
    "day",
    "hour",
    "millisecond",
    "minute",
    "month",
    "second",
    "year",
}


def check_visualization_response_type_facets_group_facet_date_accuracy(
    value: str,
) -> VisualizationResponseTypeFacetsGroupFacetDateAccuracy:
    if value in VISUALIZATION_RESPONSE_TYPE_FACETS_GROUP_FACET_DATE_ACCURACY_VALUES:
        return value
    return cast(VisualizationResponseTypeFacetsGroupFacetDateAccuracy, unknown_enum("VisualizationResponseTypeFacetsGroupFacetDateAccuracy", value))

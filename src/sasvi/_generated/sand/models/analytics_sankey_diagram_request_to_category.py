# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsSankeyDiagramRequestToCategory = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_SANKEY_DIAGRAM_REQUEST_TO_CATEGORY_VALUES: set[
    AnalyticsSankeyDiagramRequestToCategory
] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_sankey_diagram_request_to_category(
    value: str,
) -> AnalyticsSankeyDiagramRequestToCategory:
    if value in ANALYTICS_SANKEY_DIAGRAM_REQUEST_TO_CATEGORY_VALUES:
        return value
    return cast(AnalyticsSankeyDiagramRequestToCategory, unknown_enum("AnalyticsSankeyDiagramRequestToCategory", value))

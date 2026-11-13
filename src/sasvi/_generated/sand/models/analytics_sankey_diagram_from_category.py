# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsSankeyDiagramFromCategory = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_SANKEY_DIAGRAM_FROM_CATEGORY_VALUES: set[AnalyticsSankeyDiagramFromCategory] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_sankey_diagram_from_category(value: str) -> AnalyticsSankeyDiagramFromCategory:
    if value in ANALYTICS_SANKEY_DIAGRAM_FROM_CATEGORY_VALUES:
        return value
    return cast(AnalyticsSankeyDiagramFromCategory, unknown_enum("AnalyticsSankeyDiagramFromCategory", value))

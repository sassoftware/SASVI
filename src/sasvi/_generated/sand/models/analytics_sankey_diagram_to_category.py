# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsSankeyDiagramToCategory = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_SANKEY_DIAGRAM_TO_CATEGORY_VALUES: set[AnalyticsSankeyDiagramToCategory] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_sankey_diagram_to_category(value: str) -> AnalyticsSankeyDiagramToCategory:
    if value in ANALYTICS_SANKEY_DIAGRAM_TO_CATEGORY_VALUES:
        return value
    return cast(AnalyticsSankeyDiagramToCategory, unknown_enum("AnalyticsSankeyDiagramToCategory", value))

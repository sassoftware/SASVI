# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsSankeyNodeCategory = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_SANKEY_NODE_CATEGORY_VALUES: set[AnalyticsSankeyNodeCategory] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_sankey_node_category(value: str) -> AnalyticsSankeyNodeCategory:
    if value in ANALYTICS_SANKEY_NODE_CATEGORY_VALUES:
        return value
    return cast(AnalyticsSankeyNodeCategory, unknown_enum("AnalyticsSankeyNodeCategory", value))

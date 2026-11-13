# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsExplorationLevelCategory = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_EXPLORATION_LEVEL_CATEGORY_VALUES: set[AnalyticsExplorationLevelCategory] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_exploration_level_category(value: str) -> AnalyticsExplorationLevelCategory:
    if value in ANALYTICS_EXPLORATION_LEVEL_CATEGORY_VALUES:
        return value
    return cast(AnalyticsExplorationLevelCategory, unknown_enum("AnalyticsExplorationLevelCategory", value))

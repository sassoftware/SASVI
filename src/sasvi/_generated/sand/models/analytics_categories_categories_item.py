# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsCategoriesCategoriesItem = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_CATEGORIES_CATEGORIES_ITEM_VALUES: set[AnalyticsCategoriesCategoriesItem] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_categories_categories_item(value: str) -> AnalyticsCategoriesCategoriesItem:
    if value in ANALYTICS_CATEGORIES_CATEGORIES_ITEM_VALUES:
        return value
    return cast(AnalyticsCategoriesCategoriesItem, unknown_enum("AnalyticsCategoriesCategoriesItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsRequestCategoriesItem = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_REQUEST_CATEGORIES_ITEM_VALUES: set[AnalyticsRequestCategoriesItem] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_request_categories_item(value: str) -> AnalyticsRequestCategoriesItem:
    if value in ANALYTICS_REQUEST_CATEGORIES_ITEM_VALUES:
        return value
    return cast(AnalyticsRequestCategoriesItem, unknown_enum("AnalyticsRequestCategoriesItem", value))

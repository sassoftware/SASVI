# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsJobCategoriesItem = Literal[
    "bigram", "location", "organization", "person", "significantTerm", "topic", "trigram", "unigram"
]

ANALYTICS_JOB_CATEGORIES_ITEM_VALUES: set[AnalyticsJobCategoriesItem] = {
    "bigram",
    "location",
    "organization",
    "person",
    "significantTerm",
    "topic",
    "trigram",
    "unigram",
}


def check_analytics_job_categories_item(value: str) -> AnalyticsJobCategoriesItem:
    if value in ANALYTICS_JOB_CATEGORIES_ITEM_VALUES:
        return value
    return cast(AnalyticsJobCategoriesItem, unknown_enum("AnalyticsJobCategoriesItem", value))

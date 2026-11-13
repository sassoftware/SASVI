# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationFacetDateAccuracy = Literal[
    "day", "hour", "millisecond", "minute", "month", "second", "year"
]

TYPE_CONFIGURATION_FACET_DATE_ACCURACY_VALUES: set[TypeConfigurationFacetDateAccuracy] = {
    "day",
    "hour",
    "millisecond",
    "minute",
    "month",
    "second",
    "year",
}


def check_type_configuration_facet_date_accuracy(value: str) -> TypeConfigurationFacetDateAccuracy:
    if value in TYPE_CONFIGURATION_FACET_DATE_ACCURACY_VALUES:
        return value
    return cast(TypeConfigurationFacetDateAccuracy, unknown_enum("TypeConfigurationFacetDateAccuracy", value))

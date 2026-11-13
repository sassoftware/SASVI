# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TypeConfigurationSummaryHighlightingHighlighter = Literal["fvh", "plain", "unified"]

TYPE_CONFIGURATION_SUMMARY_HIGHLIGHTING_HIGHLIGHTER_VALUES: set[
    TypeConfigurationSummaryHighlightingHighlighter
] = {
    "fvh",
    "plain",
    "unified",
}


def check_type_configuration_summary_highlighting_highlighter(
    value: str,
) -> TypeConfigurationSummaryHighlightingHighlighter:
    if value in TYPE_CONFIGURATION_SUMMARY_HIGHLIGHTING_HIGHLIGHTER_VALUES:
        return value
    return cast(TypeConfigurationSummaryHighlightingHighlighter, unknown_enum("TypeConfigurationSummaryHighlightingHighlighter", value))

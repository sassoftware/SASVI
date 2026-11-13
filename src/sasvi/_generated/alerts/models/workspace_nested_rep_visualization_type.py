# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

WorkspaceNestedRepVisualizationType = Literal[
    "Map", "Network", "Summary", "Table", "TextAnalytics", "Timeline"
]

WORKSPACE_NESTED_REP_VISUALIZATION_TYPE_VALUES: set[WorkspaceNestedRepVisualizationType] = {
    "Map",
    "Network",
    "Summary",
    "Table",
    "TextAnalytics",
    "Timeline",
}


def check_workspace_nested_rep_visualization_type(
    value: str,
) -> WorkspaceNestedRepVisualizationType:
    if value in WORKSPACE_NESTED_REP_VISUALIZATION_TYPE_VALUES:
        return value
    return cast(WorkspaceNestedRepVisualizationType, unknown_enum("WorkspaceNestedRepVisualizationType", value))

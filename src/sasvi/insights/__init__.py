# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public surface for the insights feature layer.

Re-exports the insight sheet model, its typed cells (table, network, map,
timeline, summary, text, image, and visualization), and the per-cell result
payloads so callers can import them from ``sasvi.insights`` without reaching into
private submodules. Insights are read and written through a bound document's
``document.insights`` manager; there is no standalone insights service.
"""

from ..errors import InsightInputError, InsightsError
from .models import (
    FeatureCollection,
    ImageInsightCell,
    Insight,
    InsightCell,
    InsightCreate,
    InsightNetworkData,
    InsightNetworkLink,
    InsightNetworkNode,
    InsightUpdate,
    MapCell,
    MapResult,
    NetworkCell,
    NetworkLinkSpec,
    SummaryCell,
    SummaryFieldSpec,
    SummaryResult,
    TableCell,
    TableColumn,
    TableResult,
    TextAnalyticsCell,
    TextAnalyticsResult,
    TextInsightCell,
    TimelineCell,
    TimelineEventSpec,
    TimelineOrder,
    TimelineOrderField,
    TimelineResult,
    VisualizationInsightCell,
    parse_insight_cell,
)

__all__ = [
    "FeatureCollection",
    "ImageInsightCell",
    "Insight",
    "InsightCell",
    "InsightCreate",
    "InsightNetworkData",
    "InsightNetworkLink",
    "InsightNetworkNode",
    "InsightInputError",
    "InsightsError",
    "InsightUpdate",
    "MapCell",
    "MapResult",
    "NetworkCell",
    "NetworkLinkSpec",
    "parse_insight_cell",
    "SummaryCell",
    "SummaryFieldSpec",
    "SummaryResult",
    "TableCell",
    "TableColumn",
    "TableResult",
    "TextAnalyticsCell",
    "TextAnalyticsResult",
    "TextInsightCell",
    "TimelineCell",
    "TimelineEventSpec",
    "TimelineOrder",
    "TimelineOrderField",
    "TimelineResult",
    "VisualizationInsightCell",
]

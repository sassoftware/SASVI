# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public documents surface.

Re-exports the curated public handles, collections, and input types. Private
helpers in ``sasvi.documents.helpers`` and ``sasvi.documents._*`` are intentionally
not surfaced here.
"""

from ._relationships import RelationshipCreateInput, RelationshipLinkUpdate
from ._wrappers import (
    ActionItemRecord,
    ActionRecord,
    ActionSummaryRecord,
    AttachmentRecord,
    ChildVersionRecord,
    ChildVersionSummaryRecord,
    CommentCategoryRecord,
    CommentRecord,
    FieldHistoryRecord,
    HistoryInfoRecord,
    RelationshipLinkRecord,
    SheetRecord,
    VersionRecord,
    VersionSummaryRecord,
    VersionValueRecord,
)
from .children import ChildDocument, ChildDocumentCollection, ChildImageCreateInput
from .collections import Document, DocumentCollection
from .insights import (
    ImageInsightCellHandle,
    InsightCellHandle,
    InsightHandle,
    MapInsightCellHandle,
    NetworkInsightCellHandle,
    SheetHandle,
    SummaryInsightCellHandle,
    TableInsightCellHandle,
    TextAnalyticsInsightCellHandle,
    TextInsightCellHandle,
    TimelineInsightCellHandle,
)
from .workspaces import WorkspaceHandle, WorkspaceNode, WorkspaceRelationship

__all__ = [
    "ActionItemRecord",
    "ActionRecord",
    "ActionSummaryRecord",
    "AttachmentRecord",
    "ChildDocument",
    "ChildDocumentCollection",
    "ChildImageCreateInput",
    "ChildVersionRecord",
    "ChildVersionSummaryRecord",
    "CommentCategoryRecord",
    "CommentRecord",
    "Document",
    "DocumentCollection",
    "FieldHistoryRecord",
    "HistoryInfoRecord",
    "ImageInsightCellHandle",
    "InsightCellHandle",
    "InsightHandle",
    "SheetHandle",
    "MapInsightCellHandle",
    "NetworkInsightCellHandle",
    "RelationshipCreateInput",
    "RelationshipLinkRecord",
    "RelationshipLinkUpdate",
    "SheetRecord",
    "SummaryInsightCellHandle",
    "TableInsightCellHandle",
    "TextAnalyticsInsightCellHandle",
    "TextInsightCellHandle",
    "TimelineInsightCellHandle",
    "VersionRecord",
    "VersionSummaryRecord",
    "VersionValueRecord",
    "WorkspaceHandle",
    "WorkspaceNode",
    "WorkspaceRelationship",
]

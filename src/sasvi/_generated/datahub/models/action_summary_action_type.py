# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ActionSummaryActionType = Literal[
    "COMMENT_CREATE",
    "COMMENT_EDIT",
    "DOCUMENT_CREATE",
    "DOCUMENT_DELETE",
    "DOCUMENT_EDIT",
    "DOCUMENT_UNKNOWN",
    "FILE_DELETE",
    "FILE_UPLOAD",
    "OBJECT_LINK_EDIT",
    "OBJECT_LINK_UNKNOWN",
    "OBJECT_LINKED",
    "OBJECT_UNLINKED",
    "RELATIONSHIP_CREATE",
    "RELATIONSHIP_DELETE",
    "RELATIONSHIP_EDIT",
    "RELATIONSHIP_UNKNOWN",
]

ACTION_SUMMARY_ACTION_TYPE_VALUES: set[ActionSummaryActionType] = {
    "COMMENT_CREATE",
    "COMMENT_EDIT",
    "DOCUMENT_CREATE",
    "DOCUMENT_DELETE",
    "DOCUMENT_EDIT",
    "DOCUMENT_UNKNOWN",
    "FILE_DELETE",
    "FILE_UPLOAD",
    "OBJECT_LINK_EDIT",
    "OBJECT_LINK_UNKNOWN",
    "OBJECT_LINKED",
    "OBJECT_UNLINKED",
    "RELATIONSHIP_CREATE",
    "RELATIONSHIP_DELETE",
    "RELATIONSHIP_EDIT",
    "RELATIONSHIP_UNKNOWN",
}


def check_action_summary_action_type(value: str) -> ActionSummaryActionType:
    if value in ACTION_SUMMARY_ACTION_TYPE_VALUES:
        return value
    return cast(ActionSummaryActionType, unknown_enum("ActionSummaryActionType", value))

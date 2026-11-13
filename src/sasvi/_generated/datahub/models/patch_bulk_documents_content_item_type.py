# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

PatchBulkDocumentsContentItemType = Literal[
    "application/vnd.sas.investigation.data.document.bulk.operation.patch",
    "application/vnd.sas.investigation.data.document.bulk.operation.patch+json",
]

PATCH_BULK_DOCUMENTS_CONTENT_ITEM_TYPE_VALUES: set[PatchBulkDocumentsContentItemType] = {
    "application/vnd.sas.investigation.data.document.bulk.operation.patch",
    "application/vnd.sas.investigation.data.document.bulk.operation.patch+json",
}


def check_patch_bulk_documents_content_item_type(value: str) -> PatchBulkDocumentsContentItemType:
    if value in PATCH_BULK_DOCUMENTS_CONTENT_ITEM_TYPE_VALUES:
        return value
    return cast(PatchBulkDocumentsContentItemType, unknown_enum("PatchBulkDocumentsContentItemType", value))

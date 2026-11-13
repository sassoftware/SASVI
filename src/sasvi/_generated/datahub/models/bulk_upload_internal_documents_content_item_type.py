# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

BulkUploadInternalDocumentsContentItemType = Literal[
    "application/vnd.sas.investigation.data.masked.document+json"
]

BULK_UPLOAD_INTERNAL_DOCUMENTS_CONTENT_ITEM_TYPE_VALUES: set[
    BulkUploadInternalDocumentsContentItemType
] = {
    "application/vnd.sas.investigation.data.masked.document+json",
}


def check_bulk_upload_internal_documents_content_item_type(
    value: str,
) -> BulkUploadInternalDocumentsContentItemType:
    if value in BULK_UPLOAD_INTERNAL_DOCUMENTS_CONTENT_ITEM_TYPE_VALUES:
        return value
    return cast(BulkUploadInternalDocumentsContentItemType, unknown_enum("BulkUploadInternalDocumentsContentItemType", value))

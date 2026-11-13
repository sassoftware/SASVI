# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

PatchBulkDocumentsAcceptItem = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.document.bulk.operation.result",
    "application/vnd.sas.investigation.data.document.bulk.operation.result+json",
    "application/vnd.sas.investigation.data.document.enriched.bulk.operation.result",
    "application/vnd.sas.investigation.data.document.enriched.bulk.operation.result+json",
]

PATCH_BULK_DOCUMENTS_ACCEPT_ITEM_VALUES: set[PatchBulkDocumentsAcceptItem] = {
    "application/json",
    "application/vnd.sas.investigation.data.document.bulk.operation.result",
    "application/vnd.sas.investigation.data.document.bulk.operation.result+json",
    "application/vnd.sas.investigation.data.document.enriched.bulk.operation.result",
    "application/vnd.sas.investigation.data.document.enriched.bulk.operation.result+json",
}


def check_patch_bulk_documents_accept_item(value: str) -> PatchBulkDocumentsAcceptItem:
    if value in PATCH_BULK_DOCUMENTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(PatchBulkDocumentsAcceptItem, unknown_enum("PatchBulkDocumentsAcceptItem", value))

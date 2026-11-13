# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetFilteredDocumentCollectionAcceptItem = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.document",
    "application/vnd.sas.investigation.data.document+json",
    "application/vnd.sas.investigation.data.enriched.document",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.document",
    "application/vnd.sas.investigation.data.masked.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
]

GET_FILTERED_DOCUMENT_COLLECTION_ACCEPT_ITEM_VALUES: set[
    GetFilteredDocumentCollectionAcceptItem
] = {
    "application/json",
    "application/vnd.sas.investigation.data.document",
    "application/vnd.sas.investigation.data.document+json",
    "application/vnd.sas.investigation.data.enriched.document",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.document",
    "application/vnd.sas.investigation.data.masked.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
}


def check_get_filtered_document_collection_accept_item(
    value: str,
) -> GetFilteredDocumentCollectionAcceptItem:
    if value in GET_FILTERED_DOCUMENT_COLLECTION_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetFilteredDocumentCollectionAcceptItem, unknown_enum("GetFilteredDocumentCollectionAcceptItem", value))

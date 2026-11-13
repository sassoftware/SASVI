# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDocumentsAcceptItem = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.enriched.document",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document+json",
]

GET_DOCUMENTS_ACCEPT_ITEM_VALUES: set[GetDocumentsAcceptItem] = {
    "application/json",
    "application/vnd.sas.investigation.data.enriched.document",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document+json",
}


def check_get_documents_accept_item(value: str) -> GetDocumentsAcceptItem:
    if value in GET_DOCUMENTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDocumentsAcceptItem, unknown_enum("GetDocumentsAcceptItem", value))

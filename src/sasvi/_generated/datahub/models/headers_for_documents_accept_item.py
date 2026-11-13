# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDocumentsAcceptItem = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.enriched.document",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document+json",
]

HEADERS_FOR_DOCUMENTS_ACCEPT_ITEM_VALUES: set[HeadersForDocumentsAcceptItem] = {
    "application/json",
    "application/vnd.sas.investigation.data.enriched.document",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document",
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document+json",
}


def check_headers_for_documents_accept_item(value: str) -> HeadersForDocumentsAcceptItem:
    if value in HEADERS_FOR_DOCUMENTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDocumentsAcceptItem, unknown_enum("HeadersForDocumentsAcceptItem", value))

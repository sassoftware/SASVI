# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForRelatedDocumentsAcceptItem = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.document",
    "application/vnd.sas.investigation.data.document+json",
    "application/vnd.sas.investigation.data.masked.document",
    "application/vnd.sas.investigation.data.masked.document+json",
    "application/vnd.sas.investigation.data.minimally.masked.document",
    "application/vnd.sas.investigation.data.minimally.masked.document+json",
]

HEADERS_FOR_RELATED_DOCUMENTS_ACCEPT_ITEM_VALUES: set[HeadersForRelatedDocumentsAcceptItem] = {
    "application/json",
    "application/vnd.sas.investigation.data.document",
    "application/vnd.sas.investigation.data.document+json",
    "application/vnd.sas.investigation.data.masked.document",
    "application/vnd.sas.investigation.data.masked.document+json",
    "application/vnd.sas.investigation.data.minimally.masked.document",
    "application/vnd.sas.investigation.data.minimally.masked.document+json",
}


def check_headers_for_related_documents_accept_item(
    value: str,
) -> HeadersForRelatedDocumentsAcceptItem:
    if value in HEADERS_FOR_RELATED_DOCUMENTS_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForRelatedDocumentsAcceptItem, unknown_enum("HeadersForRelatedDocumentsAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

UpdateInternalDocumentAccept = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
]

UPDATE_INTERNAL_DOCUMENT_ACCEPT_VALUES: set[UpdateInternalDocumentAccept] = {
    "application/json",
    "application/vnd.sas.investigation.data.enriched.document+json",
    "application/vnd.sas.investigation.data.masked.enriched.document+json",
}


def check_update_internal_document_accept(value: str) -> UpdateInternalDocumentAccept:
    if value in UPDATE_INTERNAL_DOCUMENT_ACCEPT_VALUES:
        return value
    return cast(UpdateInternalDocumentAccept, unknown_enum("UpdateInternalDocumentAccept", value))

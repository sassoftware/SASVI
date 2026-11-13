# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateNewInternalDocumentOperation = Literal["CREATE_AND_LINK"]

CREATE_NEW_INTERNAL_DOCUMENT_OPERATION_VALUES: set[CreateNewInternalDocumentOperation] = {
    "CREATE_AND_LINK",
}


def check_create_new_internal_document_operation(value: str) -> CreateNewInternalDocumentOperation:
    if value in CREATE_NEW_INTERNAL_DOCUMENT_OPERATION_VALUES:
        return value
    return cast(CreateNewInternalDocumentOperation, unknown_enum("CreateNewInternalDocumentOperation", value))

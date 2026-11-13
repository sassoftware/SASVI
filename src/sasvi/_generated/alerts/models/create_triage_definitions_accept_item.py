# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateTriageDefinitionsAcceptItem = Literal[
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.triage.definition+json",
]

CREATE_TRIAGE_DEFINITIONS_ACCEPT_ITEM_VALUES: set[CreateTriageDefinitionsAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.triage.definition+json",
}


def check_create_triage_definitions_accept_item(value: str) -> CreateTriageDefinitionsAcceptItem:
    if value in CREATE_TRIAGE_DEFINITIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateTriageDefinitionsAcceptItem, unknown_enum("CreateTriageDefinitionsAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetTriageDefinitionsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.triage.definition+json"
]

GET_TRIAGE_DEFINITIONS_ACCEPT_ITEM_VALUES: set[GetTriageDefinitionsAcceptItem] = {
    "application/vnd.sas.investigation.triage.triage.definition+json",
}


def check_get_triage_definitions_accept_item(value: str) -> GetTriageDefinitionsAcceptItem:
    if value in GET_TRIAGE_DEFINITIONS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetTriageDefinitionsAcceptItem, unknown_enum("GetTriageDefinitionsAcceptItem", value))

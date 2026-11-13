# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDispositionsAllAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.alert.disposition+json"
]

GET_DISPOSITIONS_ALL_ACCEPT_ITEM_VALUES: set[GetDispositionsAllAcceptItem] = {
    "application/vnd.sas.investigation.triage.alert.disposition+json",
}


def check_get_dispositions_all_accept_item(value: str) -> GetDispositionsAllAcceptItem:
    if value in GET_DISPOSITIONS_ALL_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDispositionsAllAcceptItem, unknown_enum("GetDispositionsAllAcceptItem", value))

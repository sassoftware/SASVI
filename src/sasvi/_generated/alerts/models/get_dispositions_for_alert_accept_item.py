# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDispositionsForAlertAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.alert.disposition+json"
]

GET_DISPOSITIONS_FOR_ALERT_ACCEPT_ITEM_VALUES: set[GetDispositionsForAlertAcceptItem] = {
    "application/vnd.sas.investigation.triage.alert.disposition+json",
}


def check_get_dispositions_for_alert_accept_item(value: str) -> GetDispositionsForAlertAcceptItem:
    if value in GET_DISPOSITIONS_FOR_ALERT_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDispositionsForAlertAcceptItem, unknown_enum("GetDispositionsForAlertAcceptItem", value))

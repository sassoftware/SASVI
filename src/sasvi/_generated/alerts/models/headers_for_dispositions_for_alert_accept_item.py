# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDispositionsForAlertAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.alert.disposition+json"
]

HEADERS_FOR_DISPOSITIONS_FOR_ALERT_ACCEPT_ITEM_VALUES: set[
    HeadersForDispositionsForAlertAcceptItem
] = {
    "application/vnd.sas.investigation.triage.alert.disposition+json",
}


def check_headers_for_dispositions_for_alert_accept_item(
    value: str,
) -> HeadersForDispositionsForAlertAcceptItem:
    if value in HEADERS_FOR_DISPOSITIONS_FOR_ALERT_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDispositionsForAlertAcceptItem, unknown_enum("HeadersForDispositionsForAlertAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForStrategiesByDomainAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.strategy+json"
]

HEADERS_FOR_STRATEGIES_BY_DOMAIN_ACCEPT_ITEM_VALUES: set[HeadersForStrategiesByDomainAcceptItem] = {
    "application/vnd.sas.investigation.triage.strategy+json",
}


def check_headers_for_strategies_by_domain_accept_item(
    value: str,
) -> HeadersForStrategiesByDomainAcceptItem:
    if value in HEADERS_FOR_STRATEGIES_BY_DOMAIN_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForStrategiesByDomainAcceptItem, unknown_enum("HeadersForStrategiesByDomainAcceptItem", value))

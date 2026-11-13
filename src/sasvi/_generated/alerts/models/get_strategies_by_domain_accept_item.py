# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetStrategiesByDomainAcceptItem = Literal["application/vnd.sas.investigation.triage.strategy+json"]

GET_STRATEGIES_BY_DOMAIN_ACCEPT_ITEM_VALUES: set[GetStrategiesByDomainAcceptItem] = {
    "application/vnd.sas.investigation.triage.strategy+json",
}


def check_get_strategies_by_domain_accept_item(value: str) -> GetStrategiesByDomainAcceptItem:
    if value in GET_STRATEGIES_BY_DOMAIN_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetStrategiesByDomainAcceptItem, unknown_enum("GetStrategiesByDomainAcceptItem", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDomainsAcceptItem = Literal["application/vnd.sas.investigation.triage.domain+json"]

GET_DOMAINS_ACCEPT_ITEM_VALUES: set[GetDomainsAcceptItem] = {
    "application/vnd.sas.investigation.triage.domain+json",
}


def check_get_domains_accept_item(value: str) -> GetDomainsAcceptItem:
    if value in GET_DOMAINS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDomainsAcceptItem, unknown_enum("GetDomainsAcceptItem", value))

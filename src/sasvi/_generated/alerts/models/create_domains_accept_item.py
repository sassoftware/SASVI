# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateDomainsAcceptItem = Literal[
    "application/vnd.sas.collection+json", "application/vnd.sas.investigation.triage.domain+json"
]

CREATE_DOMAINS_ACCEPT_ITEM_VALUES: set[CreateDomainsAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.domain+json",
}


def check_create_domains_accept_item(value: str) -> CreateDomainsAcceptItem:
    if value in CREATE_DOMAINS_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateDomainsAcceptItem, unknown_enum("CreateDomainsAcceptItem", value))

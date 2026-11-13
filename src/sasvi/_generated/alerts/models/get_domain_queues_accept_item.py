# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetDomainQueuesAcceptItem = Literal["application/vnd.sas.investigation.triage.queue+json"]

GET_DOMAIN_QUEUES_ACCEPT_ITEM_VALUES: set[GetDomainQueuesAcceptItem] = {
    "application/vnd.sas.investigation.triage.queue+json",
}


def check_get_domain_queues_accept_item(value: str) -> GetDomainQueuesAcceptItem:
    if value in GET_DOMAIN_QUEUES_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetDomainQueuesAcceptItem, unknown_enum("GetDomainQueuesAcceptItem", value))

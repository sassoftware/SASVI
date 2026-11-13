# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

HeadersForDomainQueuesAcceptItem = Literal["application/vnd.sas.investigation.triage.queue+json"]

HEADERS_FOR_DOMAIN_QUEUES_ACCEPT_ITEM_VALUES: set[HeadersForDomainQueuesAcceptItem] = {
    "application/vnd.sas.investigation.triage.queue+json",
}


def check_headers_for_domain_queues_accept_item(value: str) -> HeadersForDomainQueuesAcceptItem:
    if value in HEADERS_FOR_DOMAIN_QUEUES_ACCEPT_ITEM_VALUES:
        return value
    return cast(HeadersForDomainQueuesAcceptItem, unknown_enum("HeadersForDomainQueuesAcceptItem", value))

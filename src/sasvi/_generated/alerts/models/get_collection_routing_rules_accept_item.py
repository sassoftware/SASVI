# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetCollectionRoutingRulesAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.routing.rule+json"
]

GET_COLLECTION_ROUTING_RULES_ACCEPT_ITEM_VALUES: set[GetCollectionRoutingRulesAcceptItem] = {
    "application/vnd.sas.investigation.triage.routing.rule+json",
}


def check_get_collection_routing_rules_accept_item(
    value: str,
) -> GetCollectionRoutingRulesAcceptItem:
    if value in GET_COLLECTION_ROUTING_RULES_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetCollectionRoutingRulesAcceptItem, unknown_enum("GetCollectionRoutingRulesAcceptItem", value))

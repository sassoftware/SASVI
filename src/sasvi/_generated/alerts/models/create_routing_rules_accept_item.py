# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateRoutingRulesAcceptItem = Literal[
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.routing.rule+json",
]

CREATE_ROUTING_RULES_ACCEPT_ITEM_VALUES: set[CreateRoutingRulesAcceptItem] = {
    "application/vnd.sas.collection+json",
    "application/vnd.sas.investigation.triage.routing.rule+json",
}


def check_create_routing_rules_accept_item(value: str) -> CreateRoutingRulesAcceptItem:
    if value in CREATE_ROUTING_RULES_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateRoutingRulesAcceptItem, unknown_enum("CreateRoutingRulesAcceptItem", value))

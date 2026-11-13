# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetRelationshipLinkOrLinksAcceptItem = Literal[
    "application/json",
    "application/vnd.sas.investigation.data.masked.relationshiplink",
    "application/vnd.sas.investigation.data.masked.relationshiplink+json",
    "application/vnd.sas.investigation.data.minimally.masked.relationshiplink",
    "application/vnd.sas.investigation.data.minimally.masked.relationshiplink+json",
]

GET_RELATIONSHIP_LINK_OR_LINKS_ACCEPT_ITEM_VALUES: set[GetRelationshipLinkOrLinksAcceptItem] = {
    "application/json",
    "application/vnd.sas.investigation.data.masked.relationshiplink",
    "application/vnd.sas.investigation.data.masked.relationshiplink+json",
    "application/vnd.sas.investigation.data.minimally.masked.relationshiplink",
    "application/vnd.sas.investigation.data.minimally.masked.relationshiplink+json",
}


def check_get_relationship_link_or_links_accept_item(
    value: str,
) -> GetRelationshipLinkOrLinksAcceptItem:
    if value in GET_RELATIONSHIP_LINK_OR_LINKS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetRelationshipLinkOrLinksAcceptItem, unknown_enum("GetRelationshipLinkOrLinksAcceptItem", value))

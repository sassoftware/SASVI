# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

UpdateRelationshipLinkByIdAccept = Literal[
    "application/json", "application/vnd.sas.investigation.data.masked.relationshiplink+json"
]

UPDATE_RELATIONSHIP_LINK_BY_ID_ACCEPT_VALUES: set[UpdateRelationshipLinkByIdAccept] = {
    "application/json",
    "application/vnd.sas.investigation.data.masked.relationshiplink+json",
}


def check_update_relationship_link_by_id_accept(value: str) -> UpdateRelationshipLinkByIdAccept:
    if value in UPDATE_RELATIONSHIP_LINK_BY_ID_ACCEPT_VALUES:
        return value
    return cast(UpdateRelationshipLinkByIdAccept, unknown_enum("UpdateRelationshipLinkByIdAccept", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetTagsAcceptItem = Literal["application/vnd.sas.investigation.triage.scenario.tag+json"]

GET_TAGS_ACCEPT_ITEM_VALUES: set[GetTagsAcceptItem] = {
    "application/vnd.sas.investigation.triage.scenario.tag+json",
}


def check_get_tags_accept_item(value: str) -> GetTagsAcceptItem:
    if value in GET_TAGS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetTagsAcceptItem, unknown_enum("GetTagsAcceptItem", value))

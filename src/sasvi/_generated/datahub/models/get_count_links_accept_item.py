# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetCountLinksAcceptItem = Literal["application/vnd.sas.investigation.link.count"]

GET_COUNT_LINKS_ACCEPT_ITEM_VALUES: set[GetCountLinksAcceptItem] = {
    "application/vnd.sas.investigation.link.count",
}


def check_get_count_links_accept_item(value: str) -> GetCountLinksAcceptItem:
    if value in GET_COUNT_LINKS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetCountLinksAcceptItem, unknown_enum("GetCountLinksAcceptItem", value))

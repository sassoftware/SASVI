# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

GetEnrichmentFieldsAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.enrichment.field+json"
]

GET_ENRICHMENT_FIELDS_ACCEPT_ITEM_VALUES: set[GetEnrichmentFieldsAcceptItem] = {
    "application/vnd.sas.investigation.triage.enrichment.field+json",
}


def check_get_enrichment_fields_accept_item(value: str) -> GetEnrichmentFieldsAcceptItem:
    if value in GET_ENRICHMENT_FIELDS_ACCEPT_ITEM_VALUES:
        return value
    return cast(GetEnrichmentFieldsAcceptItem, unknown_enum("GetEnrichmentFieldsAcceptItem", value))

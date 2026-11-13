# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateAlertingEventsFromFlatAndNestedAcceptItem = Literal[
    "application/vnd.sas.investigation.triage.alerting.data.flat+json",
    "application/vnd.sas.investigation.triage.alerting.event.nested+json",
    "application/vnd.sas.investigation.triage.alerting.id+json",
]

CREATE_ALERTING_EVENTS_FROM_FLAT_AND_NESTED_ACCEPT_ITEM_VALUES: set[
    CreateAlertingEventsFromFlatAndNestedAcceptItem
] = {
    "application/vnd.sas.investigation.triage.alerting.data.flat+json",
    "application/vnd.sas.investigation.triage.alerting.event.nested+json",
    "application/vnd.sas.investigation.triage.alerting.id+json",
}


def check_create_alerting_events_from_flat_and_nested_accept_item(
    value: str,
) -> CreateAlertingEventsFromFlatAndNestedAcceptItem:
    if value in CREATE_ALERTING_EVENTS_FROM_FLAT_AND_NESTED_ACCEPT_ITEM_VALUES:
        return value
    return cast(CreateAlertingEventsFromFlatAndNestedAcceptItem, unknown_enum("CreateAlertingEventsFromFlatAndNestedAcceptItem", value))

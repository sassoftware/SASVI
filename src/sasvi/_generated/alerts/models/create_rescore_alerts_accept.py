# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateRescoreAlertsAccept = Literal[
    "application/json",
    "application/vnd.sas.collection/json",
    "application/vnd.sas.fcs.tdc.alert.id+json",
]

CREATE_RESCORE_ALERTS_ACCEPT_VALUES: set[CreateRescoreAlertsAccept] = {
    "application/json",
    "application/vnd.sas.collection/json",
    "application/vnd.sas.fcs.tdc.alert.id+json",
}


def check_create_rescore_alerts_accept(value: str) -> CreateRescoreAlertsAccept:
    if value in CREATE_RESCORE_ALERTS_ACCEPT_VALUES:
        return value
    return cast(CreateRescoreAlertsAccept, unknown_enum("CreateRescoreAlertsAccept", value))

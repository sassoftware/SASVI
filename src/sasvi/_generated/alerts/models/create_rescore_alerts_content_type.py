# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

CreateRescoreAlertsContentType = Literal[
    "application/json", "application/vnd.sas.investigation.triage.historical.rescore.request+json"
]

CREATE_RESCORE_ALERTS_CONTENT_TYPE_VALUES: set[CreateRescoreAlertsContentType] = {
    "application/json",
    "application/vnd.sas.investigation.triage.historical.rescore.request+json",
}


def check_create_rescore_alerts_content_type(value: str) -> CreateRescoreAlertsContentType:
    if value in CREATE_RESCORE_ALERTS_CONTENT_TYPE_VALUES:
        return value
    return cast(CreateRescoreAlertsContentType, unknown_enum("CreateRescoreAlertsContentType", value))

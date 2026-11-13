# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

AnalyticsJobState = Literal[
    "cancelled", "completed", "completedWithErrors", "failed", "pending", "running"
]

ANALYTICS_JOB_STATE_VALUES: set[AnalyticsJobState] = {
    "cancelled",
    "completed",
    "completedWithErrors",
    "failed",
    "pending",
    "running",
}


def check_analytics_job_state(value: str) -> AnalyticsJobState:
    if value in ANALYTICS_JOB_STATE_VALUES:
        return value
    return cast(AnalyticsJobState, unknown_enum("AnalyticsJobState", value))

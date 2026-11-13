# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

JobStatus = Literal["cancelled", "completed", "failed", "invalid", "pending", "reverted", "running"]

JOB_STATUS_VALUES: set[JobStatus] = {
    "cancelled",
    "completed",
    "failed",
    "invalid",
    "pending",
    "reverted",
    "running",
}


def check_job_status(value: str) -> JobStatus:
    if value in JOB_STATUS_VALUES:
        return value
    return cast(JobStatus, unknown_enum("JobStatus", value))

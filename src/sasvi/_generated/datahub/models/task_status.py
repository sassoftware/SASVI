# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

TaskStatus = Literal[
    "cancelled", "completed", "failed", "invalid", "pending", "reverted", "running"
]

TASK_STATUS_VALUES: set[TaskStatus] = {
    "cancelled",
    "completed",
    "failed",
    "invalid",
    "pending",
    "reverted",
    "running",
}


def check_task_status(value: str) -> TaskStatus:
    if value in TASK_STATUS_VALUES:
        return value
    return cast(TaskStatus, unknown_enum("TaskStatus", value))

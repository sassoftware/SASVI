# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

WorkflowTaskRepBoundaryEventType = Literal["TIMER_DATE", "TIMER_DURATION"]

WORKFLOW_TASK_REP_BOUNDARY_EVENT_TYPE_VALUES: set[WorkflowTaskRepBoundaryEventType] = {
    "TIMER_DATE",
    "TIMER_DURATION",
}


def check_workflow_task_rep_boundary_event_type(value: str) -> WorkflowTaskRepBoundaryEventType:
    if value in WORKFLOW_TASK_REP_BOUNDARY_EVENT_TYPE_VALUES:
        return value
    return cast(WorkflowTaskRepBoundaryEventType, unknown_enum("WorkflowTaskRepBoundaryEventType", value))

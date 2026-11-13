# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

WorkflowProcessRepState = Literal["CANCELED", "COMPLETE", "RUNNING", "SUSPENDED", "CANCELLED"]

WORKFLOW_PROCESS_REP_STATE_VALUES: set[WorkflowProcessRepState] = {
    "CANCELED",
    "COMPLETE",
    "RUNNING",
    "SUSPENDED",
    "CANCELLED"
}


def check_workflow_process_rep_state(value: str) -> WorkflowProcessRepState:
    if value in WORKFLOW_PROCESS_REP_STATE_VALUES:
        return value
    return cast(WorkflowProcessRepState, unknown_enum("WorkflowProcessRepState", value))

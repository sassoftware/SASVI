# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ScenarioFiredEventRepReplicationPolicy = Literal["EXTERNAL", "EXTERNAL_W_TRIG_FLAG", "INTERNAL"]

SCENARIO_FIRED_EVENT_REP_REPLICATION_POLICY_VALUES: set[ScenarioFiredEventRepReplicationPolicy] = {
    "EXTERNAL",
    "EXTERNAL_W_TRIG_FLAG",
    "INTERNAL",
}


def check_scenario_fired_event_rep_replication_policy(
    value: str,
) -> ScenarioFiredEventRepReplicationPolicy:
    if value in SCENARIO_FIRED_EVENT_REP_REPLICATION_POLICY_VALUES:
        return value
    return cast(ScenarioFiredEventRepReplicationPolicy, unknown_enum("ScenarioFiredEventRepReplicationPolicy", value))

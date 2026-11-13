# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ScenarioFiredEventRepValueType = Literal["BOOLEAN", "NUMERIC", "TEXT", "TIMESTAMP"]

SCENARIO_FIRED_EVENT_REP_VALUE_TYPE_VALUES: set[ScenarioFiredEventRepValueType] = {
    "BOOLEAN",
    "NUMERIC",
    "TEXT",
    "TIMESTAMP",
}


def check_scenario_fired_event_rep_value_type(value: str) -> ScenarioFiredEventRepValueType:
    if value in SCENARIO_FIRED_EVENT_REP_VALUE_TYPE_VALUES:
        return value
    return cast(ScenarioFiredEventRepValueType, unknown_enum("ScenarioFiredEventRepValueType", value))

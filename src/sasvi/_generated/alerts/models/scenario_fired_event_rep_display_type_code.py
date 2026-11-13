# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ScenarioFiredEventRepDisplayTypeCode = Literal["TEXT", "VARIABLE"]

SCENARIO_FIRED_EVENT_REP_DISPLAY_TYPE_CODE_VALUES: set[ScenarioFiredEventRepDisplayTypeCode] = {
    "TEXT",
    "VARIABLE",
}


def check_scenario_fired_event_rep_display_type_code(
    value: str,
) -> ScenarioFiredEventRepDisplayTypeCode:
    if value in SCENARIO_FIRED_EVENT_REP_DISPLAY_TYPE_CODE_VALUES:
        return value
    return cast(ScenarioFiredEventRepDisplayTypeCode, unknown_enum("ScenarioFiredEventRepDisplayTypeCode", value))

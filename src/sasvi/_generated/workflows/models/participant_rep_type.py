# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

ParticipantRepType = Literal["GROUP", "USER"]

PARTICIPANT_REP_TYPE_VALUES: set[ParticipantRepType] = {
    "GROUP",
    "USER",
}


def check_participant_rep_type(value: str) -> ParticipantRepType:
    if value in PARTICIPANT_REP_TYPE_VALUES:
        return cast(ParticipantRepType, value)
    normalized = value.upper()
    if normalized in PARTICIPANT_REP_TYPE_VALUES:
        return cast(ParticipantRepType, normalized)
    return cast(ParticipantRepType, unknown_enum("ParticipantRepType", value))

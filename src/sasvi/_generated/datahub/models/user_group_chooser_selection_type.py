# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

UserGroupChooserSelectionType = Literal["group", "user"]

USER_GROUP_CHOOSER_SELECTION_TYPE_VALUES: set[UserGroupChooserSelectionType] = {
    "group",
    "user",
}


def check_user_group_chooser_selection_type(value: str) -> UserGroupChooserSelectionType:
    if value in USER_GROUP_CHOOSER_SELECTION_TYPE_VALUES:
        return value
    return cast(UserGroupChooserSelectionType, unknown_enum("UserGroupChooserSelectionType", value))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

IconImageType = Literal["GIF", "JPEG", "PNG", "SVG", "SVG+XML"]

ICON_IMAGE_TYPE_VALUES: set[IconImageType] = {
    "GIF",
    "JPEG",
    "PNG",
    "SVG",
    "SVG+XML",
}


def check_icon_image_type(value: str) -> IconImageType:
    if value in ICON_IMAGE_TYPE_VALUES:
        return value
    return cast(IconImageType, unknown_enum("IconImageType", value))

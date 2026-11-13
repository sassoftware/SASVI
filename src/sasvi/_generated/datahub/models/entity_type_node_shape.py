# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal, cast

from .._tolerant import unknown_enum

EntityTypeNodeShape = Literal[
    "circle", "diamond", "ellipse", "hexagon", "pentagon", "square", "triangle"
]

ENTITY_TYPE_NODE_SHAPE_VALUES: set[EntityTypeNodeShape] = {
    "circle",
    "diamond",
    "ellipse",
    "hexagon",
    "pentagon",
    "square",
    "triangle",
}


def check_entity_type_node_shape(value: str) -> EntityTypeNodeShape:
    if value in ENTITY_TYPE_NODE_SHAPE_VALUES:
        return value
    return cast(EntityTypeNodeShape, unknown_enum("EntityTypeNodeShape", value))

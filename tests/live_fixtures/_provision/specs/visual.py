# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Visual configuration for entities (and child entities) on the SVI network view.

Wire fields (all on `storedObjects`): `label`, `nodeShape`, `nodeColor`,
`markerColor`, `borderColor`, `borderWidth`, `scale`, `defaultRegularIcon`,
`nodeDecoration`.

Every field here is optional. When `EntitySpec.visual` is `None`, payload
generation falls back to the veritas defaults (square / #FFFFFF / #00517F /
#BFBFBF / 1.0 / 1.0 / no icon), which preserves byte-for-byte parity with the
veritas reference. Setting any field on `EntityVisualConfig` overrides only
that field; the rest stay on the defaults.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

NodeShape = Literal[
    "circle",
    "square",
    "diamond",
    "ellipse",
    "hexagon",
    "pentagon",
    "triangle",
]


# Defaults match the veritas-era hardcoded values (so byte parity holds).
DEFAULT_NODE_SHAPE: NodeShape = "square"
DEFAULT_NODE_COLOR = "#FFFFFF"
DEFAULT_MARKER_COLOR = "#00517F"
DEFAULT_BORDER_COLOR = "#BFBFBF"
DEFAULT_BORDER_WIDTH = 1.0
DEFAULT_SCALE = 1.0


class EntityVisualConfig(BaseModel):
    """Per-entity look on the SVI network view.

    All fields optional. Set only what you want to override; the rest use
    SVI-side defaults. `label` overrides `EntitySpec.name` as the display
    label only — the wire `name` is unaffected.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    label: str | None = None
    """Display label override (defaults to the entity name)."""

    node_shape: NodeShape | None = None
    node_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    """Fill color, hex like `#RRGGBB`."""
    marker_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    """Marker color (e.g. dot/pin tint)."""
    border_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    border_width: float | None = Field(default=None, ge=0)
    scale: float | None = Field(default=None, gt=0)
    """Relative node size multiplier (1.0 = default)."""

    icon_name: str | None = None
    """Name of an icon registered in the SVI icon library
    (referenced as the `defaultRegularIcon` on the wire)."""


__all__ = [
    "DEFAULT_BORDER_COLOR",
    "DEFAULT_BORDER_WIDTH",
    "DEFAULT_MARKER_COLOR",
    "DEFAULT_NODE_COLOR",
    "DEFAULT_NODE_SHAPE",
    "DEFAULT_SCALE",
    "EntityVisualConfig",
    "NodeShape",
]

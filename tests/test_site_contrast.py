# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Website link colors meet WCAG 1.4.3 in both themes.

The site set no primary color, so every link and task-card title used Infima's
default #3578e5: 4.23:1 on white and 3.63:1 on the dark card surface.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

_CSS = Path(__file__).resolve().parents[1] / "website" / "src" / "css" / "custom.css"

#: Surfaces a primary-colored link sits on: page, card/navbar, and the
#: active-menu hover overlay (5% black or white over the page).
_SURFACES = {
    ":root": ("#ffffff", "#f2f2f2", "#ebedf0"),
    '[data-theme="dark"]': ("#1b1b1d", "#242526", "#262628"),
}


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _primary(selector: str) -> str:
    css = _CSS.read_text(encoding="utf-8")
    block = re.search(re.escape(selector) + r"\s*\{(?P<body>[^}]*)\}", css)
    assert block, f"custom.css sets no block for {selector}"
    color = re.search(r"--ifm-color-primary:\s*(#[0-9a-fA-F]{6})", block.group("body"))
    assert color, f"{selector} sets no --ifm-color-primary"
    return color.group(1)


@pytest.mark.parametrize("selector", sorted(_SURFACES))
def test_the_primary_link_color_clears_4_5_to_1_on_every_surface(selector: str) -> None:
    primary = _primary(selector)
    ratios = {surface: _contrast(primary, surface) for surface in _SURFACES[selector]}
    assert min(ratios.values()) >= 4.5, ratios


def test_the_old_default_fails_so_the_check_has_teeth() -> None:
    assert _contrast("#3578e5", "#ffffff") < 4.5
    assert _contrast("#3578e5", "#242526") < 4.5

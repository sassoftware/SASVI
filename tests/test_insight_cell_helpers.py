# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for the insight/notesheet cell payload normalization helpers.

``normalize_insight_cell_payload`` and ``materialize_notesheet_cell_payload``
were duplicated and are now collapsed onto a single canonical implementation.
These tests pin that both names remain importable and produce identical output
across the payload shapes the helpers handle.
"""

from __future__ import annotations

from typing import Any

import pytest

from sasvi.insights.models import (
    TableCell,
    materialize_notesheet_cell_payload,
    normalize_insight_cell_payload,
)


def _representative_payloads() -> list[dict[str, Any]]:
    """Return a spread of raw cell payload shapes the helpers must handle."""
    return [
        # Plain text cell.
        {"type": "TEXT", "text": "hello"},
        # Image cell.
        {"type": "IMAGE", "url": "https://example.invalid/x.png"},
        # Static visualization cells keyed by visualization type.
        {"type": "STATIC", "visualizationType": "Table"},
        {"type": "STATIC", "visualizationType": "Summary"},
        {"type": "STATIC", "visualizationType": "Map"},
        {"type": "STATIC", "visualizationType": "Timeline"},
        {"type": "STATIC", "visualizationType": "TextAnalytics"},
        # LIVE network cell that gets rewritten to STATIC.
        {
            "type": "LIVE",
            "visualizationType": "Network",
            "networkData": {"nodes": {}},
            "zoomLevel": 1,
        },
        # Unknown / fallthrough type.
        {"type": "SOMETHING_ELSE"},
    ]


def test_both_names_are_importable() -> None:
    """Both public helper names remain importable after the collapse."""
    assert callable(normalize_insight_cell_payload)
    assert callable(materialize_notesheet_cell_payload)


@pytest.mark.parametrize("payload", _representative_payloads())
def test_helpers_produce_identical_output_for_raw_mappings(payload: dict[str, Any]) -> None:
    """The two names yield identical output for every raw mapping shape."""
    assert normalize_insight_cell_payload(payload) == materialize_notesheet_cell_payload(payload)


def test_helpers_identical_for_typed_subclass_cell() -> None:
    """The subclass fast-path in normalize matches the general path in materialize."""
    cell = TableCell()
    assert normalize_insight_cell_payload(cell) == materialize_notesheet_cell_payload(cell)


def test_output_is_vi_style_dict() -> None:
    """A representative payload normalizes to a dict payload (aliased, no None)."""
    result = normalize_insight_cell_payload({"type": "STATIC", "visualizationType": "Table"})
    assert isinstance(result, dict)
    assert None not in result.values()

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Payload normalization helpers for the document-domain feature layer.

Small pure functions that deep-copy values and coerce sheet- and insight-like
inputs (generated models, handwritten entities, or mappings) into plain,
mutable JSON payloads ready to send to the Data Hub API.
"""

from __future__ import annotations

import copy
from collections.abc import Sequence
from typing import Any, TypeVar, cast

from .._typing import JsonObject
from ..insights.models import InsightCell, normalize_insight_cell_payload

_CloneT = TypeVar("_CloneT")


def _clone_data(value: _CloneT) -> _CloneT:
    """Return a deep copy of a payload or scalar value.

    Args:
        value: Value to copy.

    Returns:
        A deep-copied clone of ``value``.
    """
    return copy.deepcopy(value)


def _sheet_payload(sheet: Any) -> JsonObject:
    """Normalize a sheet-like value into a mutable dictionary payload.

    Args:
        sheet: Generated sheet model, handwritten entity model, or mapping-like
            payload.

    Returns:
        A mutable VI-style sheet payload dictionary.
    """
    if hasattr(sheet, "to_dict"):
        return cast(dict[str, Any], sheet.to_dict())
    if hasattr(sheet, "to_vi_dict"):
        return cast(dict[str, Any], sheet.to_vi_dict())
    return cast(dict[str, Any], _clone_data(sheet))


def _unwrap_cell_input(cell: Any) -> Any:
    if isinstance(cell, Sequence) and not isinstance(cell, str | bytes | bytearray | dict):
        if len(cell) == 1:
            return _unwrap_cell_input(cell[0])
        raise TypeError(
            "Expected a single insight cell payload, got a sequence of values. "
            "Pass one cell at a time."
        )
    return cell


def _cell_payload(cell: Any) -> JsonObject:
    """Normalize a cell-like value into a mutable dictionary payload.

    Args:
        cell: Handwritten ``InsightCell`` model, generated model, or mapping.

    Returns:
        A mutable VI-style cell payload dictionary.

    Raises:
        TypeError: If ``cell`` is none of those shapes.
    """
    cell = _unwrap_cell_input(cell)
    if isinstance(cell, InsightCell):
        return normalize_insight_cell_payload(cell)
    if hasattr(cell, "to_dict"):
        return cast(dict[str, Any], cell.to_dict())
    if hasattr(cell, "to_vi_dict"):
        return cast(dict[str, Any], cell.to_vi_dict())
    if isinstance(cell, dict):
        return cast(dict[str, Any], _clone_data(cell))
    raise TypeError(
        "Expected an InsightCell or mapping payload. "
        "If you assigned the builder call with a trailing comma, remove it."
    )


def _normalize_position(value: object) -> object:
    """Normalize a tuple position into a VI ``{"x", "y"}`` mapping.

    Args:
        value: Position tuple or already-normalized payload.

    Returns:
        A normalized position payload when ``value`` is a two-item tuple,
        otherwise ``value`` unchanged.
    """
    if isinstance(value, tuple) and len(value) == 2:
        return {"x": value[0], "y": value[1]}
    return value

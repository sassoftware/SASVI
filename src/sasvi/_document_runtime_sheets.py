# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Sheet payload sanitization helpers for the document runtime.

Normalizes generated ``Sheet`` payloads and their cell values into plain,
JSON-compatible structures for document sheet reads and writes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, cast

from ._generated.datahub.models.sheet import Sheet
from ._generated.datahub.types import UNSET


def _sheet_type(sheet: Sheet) -> str | None:
    type_ = getattr(sheet, "type_", UNSET)
    if type_ is not UNSET:
        return cast(str, type_)
    extra_type = sheet.additional_properties.get("type")
    if isinstance(extra_type, str):
        return extra_type
    return None


def _json_compatible(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return _json_compatible(value.to_dict())
    if hasattr(value, "to_vi_dict"):
        return _json_compatible(value.to_vi_dict())
    if hasattr(value, "model_dump"):
        return _json_compatible(value.model_dump(by_alias=True, exclude_none=True))
    if isinstance(value, dict):
        return {key: _json_compatible(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_json_compatible(item) for item in value]
    if hasattr(value, "isoformat") and not isinstance(value, str | bytes):
        return value.isoformat()
    return value


_SHEET_SERVER_FIELDS = {"created", "createdBy", "lastModified", "lastModifiedBy"}

# Marker key set on networkData by _hydrate_workspace_graph whenever the
# SDK injected SAND-synthesized graph state. _sanitize_sheet_cell_payload strips
# the synthesized state (nodes / links / numNodes) before write-back so the
# canonical document never persists machine-generated graph data.
HYDRATED_MARKER = "__sasvi_hydrated__"
# Set next to HYDRATED_MARKER. It lists the node and link ids that came
# from SAND only, so a handle can tell "the service never stored this node"
# from "a colleague deleted this node". Never written back.
SYNTHESIZED_IDS_KEY = "__sasvi_synthesized__"
_HYDRATED_NETWORK_FIELDS = {"nodes", "links", "numNodes"}


def _sheet_cell_api_type_value(value: str) -> str:
    normalized = value.strip().upper()
    return {
        "TEXT": "Text",
        "IMAGE": "Image",
        "LIVE": "Live",
        "STATIC": "Static",
    }.get(normalized, value)


def _sanitize_sheet_cell_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    sanitized: dict[str, Any] = {}
    for key, value in payload.items():
        if key in _SHEET_SERVER_FIELDS:
            continue
        if key == "type" and isinstance(value, str):
            sanitized[key] = _sheet_cell_api_type_value(value)
            continue
        if key == "networkData" and isinstance(value, Mapping) and value.get(HYDRATED_MARKER):
            # Strip SDK-injected SAND graph state from the cell payload.
            cleaned = {
                inner_key: _json_compatible(inner_value)
                for inner_key, inner_value in value.items()
                if inner_key not in _HYDRATED_NETWORK_FIELDS
                and inner_key not in (HYDRATED_MARKER, SYNTHESIZED_IDS_KEY)
            }
            sanitized[key] = cleaned
            continue
        sanitized[key] = _json_compatible(value)
    return sanitized


def _sanitize_sheet_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    sanitized: dict[str, Any] = {}
    for key, value in payload.items():
        if key in _SHEET_SERVER_FIELDS:
            continue
        if key == "cells" and isinstance(value, Sequence) and not isinstance(value, str | bytes):
            sanitized[key] = [
                _sanitize_sheet_cell_payload(cast(Mapping[str, Any], cell))
                if isinstance(cell, Mapping)
                else _json_compatible(cell)
                for cell in value
            ]
            continue
        sanitized[key] = _json_compatible(value)
    return sanitized


__all__ = [
    "HYDRATED_MARKER",
    "SYNTHESIZED_IDS_KEY",
    "_json_compatible",
    "_sanitize_sheet_cell_payload",
    "_sanitize_sheet_payload",
    "_sheet_type",
]

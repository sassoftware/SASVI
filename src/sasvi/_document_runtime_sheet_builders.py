# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Pure builders for the sheet writes of a bound document.

Builds the payload of a new insight (``NOTESHEET``) or workspace
(``WORKSHEET``), normalizes a sheet payload and the JSON Patch that carries
it, and finds a sheet in the list the service returned. Nothing here sends a
request, so each builder can be tested on plain payloads.

The service keeps a new sheet's type only when the whole ``/sheets`` array is
replaced; an append to ``/sheets/-`` turns a ``NOTESHEET`` into a
``WORKSHEET``. A new sheet therefore carries the placeholder id ``-1`` and a
fresh ``clientId``, as the SAS Visual Investigator UI sends it, and never a
``version`` member, which makes the server answer 412.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any, cast
from uuid import uuid4

from ._document_runtime_metadata import _missing_error
from ._document_runtime_sheets import (
    _json_compatible,
    _sanitize_sheet_cell_payload,
    _sanitize_sheet_payload,
    _sheet_cell_api_type_value,
    _sheet_type,
)
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.sheet import Sheet
from ._generated.datahub.types import UNSET
from .insights.models import InsightCell, materialize_notesheet_cell_payload

# Sheet fields that a workspace copy never inherits from its source.
_WORKSPACE_COPY_EXCLUDED_FIELDS = frozenset({
    "id",
    "name",
    "type",
    "tabOrder",
    "cells",
    "version",
    "clientId",
})


def _sheet_ids(sheets: Sequence[Sheet]) -> set[int]:
    return {cast(int, sheet.id) for sheet in sheets if isinstance(getattr(sheet, "id", None), int)}


def _normalized_sheet_operations(
    operations: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Make each JSON Patch value safe to send as a sheet or an array of sheets."""
    normalized_operations: list[dict[str, Any]] = []
    for operation in operations:
        normalized_operation = dict(operation)
        if "value" in normalized_operation:
            value = normalized_operation["value"]
            if isinstance(value, Mapping):
                normalized_operation["value"] = _sanitize_sheet_payload(value)
            elif isinstance(value, Sequence) and not isinstance(value, str | bytes):
                normalized_operation["value"] = [
                    _sanitize_sheet_payload(cast(Mapping[str, Any], item))
                    if isinstance(item, Mapping)
                    else _json_compatible(item)
                    for item in value
                ]
            else:
                normalized_operation["value"] = _json_compatible(value)
        normalized_operations.append(normalized_operation)
    return normalized_operations


def _normalized_sheet_payload(
    payload: Mapping[str, Any],
    sheet_id: int,
    sheet_type: str,
    *,
    materialize_cells: bool = True,
) -> dict[str, Any]:
    normalized = _sanitize_sheet_payload(payload)
    if sheet_type == "NOTESHEET" and materialize_cells:
        raw_cells = normalized.get("cells")
        if isinstance(raw_cells, Sequence) and not isinstance(raw_cells, str | bytes):
            normalized["cells"] = [
                _sanitize_sheet_cell_payload(
                    materialize_notesheet_cell_payload(cast(Mapping[str, Any], cell))
                )
                if isinstance(cell, Mapping)
                else _json_compatible(cell)
                for cell in raw_cells
            ]
    normalized["id"] = sheet_id
    normalized["type"] = sheet_type
    return normalized


def _new_insight_payload(
    *,
    name: str,
    cells: Sequence[InsightCell | Mapping[str, Any]] | None,
    ux_state: Mapping[str, Any] | None,
    tab_order: int | None = None,
) -> dict[str, Any]:
    """Build the payload of a new insight sheet.

    Args:
        name: Insight sheet name.
        cells: Initial cells; one text cell saying when the insight was made
            when omitted.
        ux_state: Sheet layout state; the UI's default layout when omitted.
        tab_order: Tab order to request; the server assigns one when omitted.

    Returns:
        A ``NOTESHEET`` payload with placeholder id ``-1`` and a new
        ``clientId``, whose cells carry their row and size and no version.
    """
    insight_cells = list(cells or [InsightCell.text(_default_insight_contents())])
    normalized_cells: list[dict[str, Any]] = []
    for index, cell in enumerate(insight_cells):
        payload = _sanitize_sheet_cell_payload(materialize_notesheet_cell_payload(cell))
        cell_type = payload.get("type")
        if isinstance(cell_type, str):
            payload["type"] = _sheet_cell_api_type_value(cell_type)
        payload.setdefault("row", index)
        payload.setdefault("position", 0)
        payload.setdefault("height", 0)
        payload.setdefault("width", 0)
        # Never send a ``version`` member with a
        # new sheet/cell or the server 412s.
        payload.pop("version", None)
        normalized_cells.append(payload)
    # Use placeholder id=-1 and a fresh clientId UUID for the new sheet, matching
    # the SAS Visual Investigator UI. On this tenant, only the full /sheets
    # replace-array shape (see create_insight) preserves NOTESHEET on the
    # server — the /sheets/- append path silently downgrades type to
    # WORKSHEET. The server assigns the real id and version.
    sheet: dict[str, Any] = {
        "type": "NOTESHEET",
        "name": name,
        "id": -1,
        "clientId": str(uuid4()),
        "uxState": dict(ux_state or _default_insight_ux_state()),
        "cells": normalized_cells,
    }
    # InsightsManager.create accepted tab_order and dropped it here, so a new
    # insight always took the tab order the server chose.
    if tab_order is not None:
        sheet["tabOrder"] = tab_order
    return sheet


def _new_workspace_payload(
    *,
    name: str,
    cells: Sequence[Mapping[str, Any]] | None,
    extra: Mapping[str, Any] | None,
    tab_order: int | None = None,
    existing_sheets: Sequence[Sheet] | None = None,
) -> dict[str, Any]:
    """Build the payload of a new workspace sheet.

    Args:
        name: Workspace sheet name.
        cells: Initial cells; one empty live network cell when omitted.
        extra: Further raw sheet fields, laid under the ones built here.
        tab_order: Tab order; after the last of ``existing_sheets`` when
            omitted and ``extra`` sets none.
        existing_sheets: The document's sheets, for the default tab order.

    Returns:
        A ``WORKSHEET`` payload with placeholder id ``-1`` and a new
        ``clientId``, whose cells carry their row and size and no id or
        version.
    """
    base = dict(extra or {})
    workspace_cells = list(cells or [_default_workspace_cell()])
    normalized_cells: list[dict[str, Any]] = []
    for index, cell in enumerate(workspace_cells):
        payload = _sanitize_sheet_cell_payload(dict(cell))
        cell_type = payload.get("type")
        if isinstance(cell_type, str):
            payload["type"] = _sheet_cell_api_type_value(cell_type)
        payload.setdefault("row", index)
        payload.setdefault("position", 0)
        payload.setdefault("height", 0)
        payload.setdefault("width", 0)
        # Never send a ``version`` member with a
        # new sheet/cell or the server 412s.
        payload.pop("version", None)
        payload.pop("id", None)
        normalized_cells.append(payload)
    # Mirror the SAS Visual Investigator UI: placeholder id=-1 and fresh clientId.
    # The full /sheets replace-array shape (see create_workspace) is the only
    # one the server preserves type on; /sheets/- silently downgrades.
    base.update({
        "type": "WORKSHEET",
        "name": name,
        "id": -1,
        "clientId": str(uuid4()),
        "uxState": dict(base.get("uxState") or _default_workspace_ux_state()),
        "cells": normalized_cells,
    })
    if tab_order is not None:
        base["tabOrder"] = tab_order
    elif "tabOrder" not in base and existing_sheets is not None:
        base["tabOrder"] = _next_tab_order(existing_sheets)
    return base


def _default_insight_contents() -> str:
    timestamp = time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime())
    return f"<p>Insight created via API on {timestamp}.</p>"


def _default_insight_ux_state() -> dict[str, Any]:
    return {
        "cellLayout": [{"position": 0, "row": 0, "width": 960}],
        "commonToolPane": {"expanded": True, "width": 340},
        "filterPanel": {"expanded": False, "width": 200},
    }


def _default_workspace_ux_state() -> dict[str, Any]:
    return {
        "commonToolPane": {"expanded": True, "width": 340},
        "filterPanel": {"expanded": False, "width": 200},
    }


def _default_workspace_cell() -> dict[str, Any]:
    return {
        "type": "Live",
        "visualizationType": "Network",
        "resultsPerPage": 0,
        "networkData": {"links": [], "nodes": {}, "numNodes": 0},
    }


def find_created_sheet(
    *,
    result: EnrichedDocument,
    existing_ids: set[int],
    sheet_type: str,
) -> Sheet | None:
    """Find the sheet a create added, among the sheets a document carries.

    Args:
        result: The document after the create.
        existing_ids: Ids of the sheets the document had before it.
        sheet_type: VI sheet type of the created sheet.

    Returns:
        The first sheet of ``sheet_type`` whose id is new, or ``None`` when
        the document carries no sheets or none is new.
    """
    sheets = getattr(result, "sheets", UNSET)
    if sheets is UNSET:
        return None
    for sheet in cast(list[Sheet], sheets):
        sheet_id = getattr(sheet, "id", None)
        if (
            _sheet_type(sheet) == sheet_type
            and isinstance(sheet_id, int)
            and sheet_id not in existing_ids
        ):
            return sheet
    return None


def find_sheet(
    sheets: Sequence[Sheet],
    *,
    sheet_id: int,
    sheet_type: str,
    owner: str,
) -> tuple[int, Sheet]:
    """Find one sheet by id and type, with its position in the list.

    Args:
        sheets: The document's sheets, in the service's order.
        sheet_id: Sheet identifier.
        sheet_type: VI sheet type the sheet must have.
        owner: ``type/id`` of the document, for the error message.

    Returns:
        The sheet's index in ``sheets`` and the sheet.

    Raises:
        DocumentNotFoundError: If no sheet of that type has that id.
    """
    for index, sheet in enumerate(sheets):
        if _sheet_type(sheet) != sheet_type:
            continue
        if getattr(sheet, "id", UNSET) == sheet_id:
            return index, sheet
    raise _missing_error(f"Sheet {sheet_id} of type {sheet_type} was not found on {owner}")


def _next_tab_order(sheets: Sequence[Sheet]) -> int:
    known_orders = [
        cast(int, sheet.tab_order)
        for sheet in sheets
        if isinstance(getattr(sheet, "tab_order", None), int)
    ]
    return max(known_orders, default=-1) + 1

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Insight handles and typed insight-cell wrappers.

Provides the :class:`InsightHandle` facade over a document's insight sheet
along with per-visualization cell handles (text, image, visualization, table,
summary, map, timeline, network, and text-analytics) that expose their payload
as typed, mutable properties.
"""

from __future__ import annotations

import builtins
import os
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

from .._document_runtime import DocumentRuntime, DocumentRuntimeError
from .._generated.datahub.types import UNSET
from .._typing import JsonObject
from ..entities.base import BaseVIEntity
from ..handles import RawBackedHandle, raw_get, raw_int, raw_str
from ..insights.models import (
    CellDocumentRef,
    FilterModel,
    ImageInsightCell,
    InsightCell,
    InsightCreate,
    InsightNetworkData,
    InsightNetworkLink,
    InsightNetworkNode,
    InsightTypedCell,
    InsightUpdate,
    MapCell,
    MapInitialView,
    MapResult,
    MapVisualizationResult,
    NetworkCell,
    NetworkLinkSpec,
    NetworkVisualizationResult,
    SummaryCell,
    SummaryFieldSpec,
    SummaryResult,
    SummaryVisualizationResult,
    TableCell,
    TableColumn,
    TableResult,
    TableVisualizationResult,
    TextAnalyticsCell,
    TextAnalyticsResult,
    TextInsightCell,
    TimelineCell,
    TimelineEventSpec,
    TimelineOrder,
    TimelineResult,
    TimelineViewRange,
    TimelineVisualizationResult,
    VisualizationInsightCell,
    VisualizationOptions,
    normalize_insight_cell_payload,
    parse_insight_cell,
)
from ._insight_markdown import render_insight_markdown
from ._payloads import _cell_payload, _clone_data, _sheet_payload
from .helpers import (
    _autosave_disabled_message,
    _cell_allowed_update_keys,
    _copy_sheets_from,
    _copy_sheets_from_async,
    _image_name_from_contents,
    _is_document_image_location,
    _is_file_like_image_input,
    _is_local_path_string,
    _is_map_cell_payload,
    _is_url_like_image_source,
    _looks_like_local_image_path,
    _sheet_allowed_update_keys,
    _sniff_image_bytes,
    _validate_update_keys,
)

if TYPE_CHECKING:
    from .collections import Document


_SHEET_FIELD_WIRE_NAMES = {
    "tab_order": "tabOrder",
    "ux_state": "uxState",
    "json_layout": "jsonLayout",
}


class SheetHandle(RawBackedHandle):
    """Bound handle for one document sheet, the base of insight and workspace handles.

    Every edit is applied to the sheet as the service holds it when the SDK has
    the document lock, not to the copy the handle holds. ``refresh()`` reloads
    the copy. Attributes are not autosaved: use ``update(...)`` and the sheet
    helpers.

    Args:
        runtime: Document runtime that owns the sheet snapshot.
        payload: Raw sheet payload.
    """

    _sheet_type = ""
    _sheet_internal_attrs: frozenset[str] = frozenset()
    _raw_attr = "_payload"
    _runtime: DocumentRuntime
    _payload: dict[str, Any]

    def __init__(self, runtime: DocumentRuntime, payload: dict[str, Any]) -> None:
        """Bind the handle to its runtime and a copy of the sheet payload."""
        object.__setattr__(self, "_runtime", runtime)
        object.__setattr__(self, "_payload", _clone_data(payload))

    def __repr__(self) -> str:
        """Return a debug representation naming the sheet's id and name."""
        return f"{self.__class__.__name__}(id={self.id!r}, name={self.name!r})"

    def __setattr__(self, name: str, value: Any) -> None:
        """Block public attribute writes, steering callers to :meth:`update`.

        Raises:
            AttributeError: When assigning to any non-private attribute, since
                sheet edits must go through :meth:`update` or the sheet helpers.
        """
        if name.startswith("_") or name in self._sheet_internal_attrs:
            object.__setattr__(self, name, value)
            return
        raise AttributeError(
            _autosave_disabled_message(
                owner_name=self.__class__.__name__,
                field_name=name,
                explicit_hint=f"update({name}=...) or explicit sheet helpers",
            )
        )

    @property
    def id(self) -> int | None:
        """The sheet identifier, or ``None`` before the server assigned one."""
        return raw_int(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The sheet name shown on its tab, if set."""
        return raw_str(self.raw, "name")

    @property
    def title(self) -> str | None:
        """The sheet title, if the payload carries one."""
        return raw_str(self.raw, "title")

    @property
    def payload(self) -> JsonObject:
        """A mutable deep copy of the raw sheet payload this handle holds."""
        return cast(
            JsonObject,
            _clone_data(cast(JsonObject, object.__getattribute__(self, "_payload"))),
        )

    @property
    def raw_cells(self) -> tuple[JsonObject, ...]:
        """The raw cell payloads this handle holds, as copies in sheet order."""
        return tuple(cast(list[JsonObject], self._cells_payload()))

    def to_dict(self) -> JsonObject:
        """Return a normalized JSON-serializable snapshot of the sheet wrapper."""
        payload = self.payload
        return {
            "id": self.id,
            "name": self.name,
            "title": self.title,
            "type": raw_str(payload, "type"),
            "tab_order": raw_int(payload, "tabOrder", "tab_order"),
            "version": raw_int(payload, "version"),
            "cells": _clone_data(self.raw_cells),
        }

    def refresh(self) -> Self:
        """Reload the sheet from the document and return this handle.

        Raises:
            DocumentOperationError: If the handle has no id or the sheet no
                longer exists.
        """
        if self.id is None:
            raise DocumentRuntimeError(f"{self.__class__.__name__} has no id")
        refreshed = self._runtime.get_sheet(sheet_id=self.id, sheet_type=self._sheet_type)
        if refreshed is None:
            raise DocumentRuntimeError(f"{self.__class__.__name__} {self.id} was not found")
        object.__setattr__(self, "_payload", _sheet_payload(refreshed))
        return self

    def delete(self) -> None:
        """Delete this sheet from the document.

        Raises:
            DocumentOperationError: If the handle has no id or the sheet no
                longer exists.
        """
        if self.id is None:
            raise DocumentRuntimeError(f"{self.__class__.__name__} has no id")
        self._runtime.delete_sheet(sheet_id=self.id, sheet_type=self._sheet_type)

    def update(self, **changes: Any) -> Self:
        """Persist sheet-level metadata changes and return the refreshed handle.

        Only the named top-level keys are written. They are laid over the
        sheet as it is under the document lock, so cells a colleague saved
        since this handle was read are kept.

        Args:
            **changes: Top-level sheet fields to replace, such as ``name``,
                ``tab_order``, ``ux_state`` or ``theme``. Snake-case names are
                translated to their wire names.

        Returns:
            This handle, holding the sheet as written.

        Raises:
            DocumentOperationError: If a change names a field the sheet does
                not support, the handle has no id, or the sheet no longer
                exists.
        """
        _validate_update_keys(
            changes,
            allowed_keys=_sheet_allowed_update_keys(self.payload),
            context=f"{self.__class__.__name__}",
        )
        # The whitelist accepted tab_order, ux_state and json_layout and
        # the write stored them verbatim next to the untouched tabOrder,
        # uxState and jsonLayout, so the documented field never changed.
        overlay = cast(
            dict[str, Any],
            _clone_data({
                _SHEET_FIELD_WIRE_NAMES.get(key, key): value for key, value in changes.items()
            }),
        )

        def merge(fresh: dict[str, Any]) -> dict[str, Any]:
            fresh.update(overlay)
            return fresh

        self._merge_payload(merge)
        return self

    def add_cell(self, cell: InsightCell | dict[str, Any]) -> Self:
        """Append one cell below the cells the sheet holds under the lock.

        Args:
            cell: Typed ``InsightCell`` model or raw cell payload.

        Returns:
            This handle, holding the sheet as written.

        Raises:
            DocumentOperationError: If the handle has no id or the sheet no
                longer exists.
        """
        self._add_cell(cell)
        return self

    def _add_cell(
        self,
        cell: InsightCell | dict[str, Any],
        *,
        image_options: Mapping[str, Any] | None = None,
    ) -> tuple[set[int], dict[str, Any]]:
        """Append one cell and report the ids that existed under the lock.

        Args:
            cell: The cell to append.
            image_options: Upload options for an image cell (name, content type,
                category, description).

        Returns:
            The cell ids present before the append, and the cell as placed.
        """
        # The write no longer re-materializes the sheet's cells, so the
        # caller's cell is normalized here, before the lock, where it was
        # normalized as a side effect of rewriting every cell.
        # The image upload is network I/O, so it happens before the lock.
        prepared = self._materialize_image_cell_payload(
            normalize_insight_cell_payload(_cell_payload(cell)), **dict(image_options or {})
        )
        assigns_ids = getattr(self._runtime.datahub_api, "_client", None) is None
        known_ids: set[int] = set()
        placed: dict[str, Any] = {}

        def merge(fresh: dict[str, Any]) -> dict[str, Any]:
            cells = _fresh_cells(fresh)
            known_ids.clear()
            known_ids.update(cast(int, item["id"]) for item in cells if _has_int_id(item))
            new_cell = cast(dict[str, Any], _clone_data(prepared))
            if self._sheet_type == "NOTESHEET":
                # The row and position come from the cells under the
                # lock. Computed from the held cells, a new cell landed on the
                # row a colleague had just filled.
                new_cell = self._place_new_cell(new_cell, existing_cells=cells)
            if assigns_ids:
                new_cell.setdefault("id", max(known_ids, default=self.id or 0) + 1)
            placed.clear()
            placed.update(new_cell)
            cells.append(new_cell)
            return self._with_cells(fresh, cells)

        self._merge_payload(merge)
        return known_ids, placed

    def remove_cell(self, cell_id: int) -> Self:
        """Remove one cell by id.

        Args:
            cell_id: Identifier of the cell to remove.

        Returns:
            This handle, holding the sheet as written.

        Raises:
            DocumentOperationError: If the cell is not on the sheet under the
                lock, the handle has no id, or the sheet no longer exists.
        """

        def merge(fresh: dict[str, Any]) -> dict[str, Any]:
            cells = _fresh_cells(fresh)
            _fresh_cell_index(cells, cell_id)
            return self._with_cells(fresh, [cell for cell in cells if cell.get("id") != cell_id])

        self._merge_payload(merge)
        return self

    def move_cell(self, cell_id: int, position: int) -> Self:
        """Move one cell to a zero-based position in the rendered order.

        The cells keep the ``row``/``position`` slots the sheet already has
        and fill them in the new order.

        Args:
            cell_id: Identifier of the cell to move.
            position: Zero-based target position.

        Returns:
            This handle, holding the sheet as written.

        Raises:
            DocumentOperationError: If the cell is not on the sheet under the
                lock, the handle has no id, or the sheet no longer exists.
        """

        def merge(fresh: dict[str, Any]) -> dict[str, Any]:
            cells = _fresh_cells(fresh)
            # A move rewrote ``position`` as the flat list index and left
            # ``row`` alone, so the sheet, which renders by row then position,
            # showed the cells in their old order. The cells now take the
            # layout slots the sheet already has, in their new order, so the
            # grid keeps its shape and the rendered order follows the list.
            cells = _render_order(cells)
            slots = _layout_slots(cells)
            moving = cells.pop(_fresh_cell_index(cells, cell_id))
            cells.insert(position, moving)
            for cell, (row, slot_position) in zip(cells, slots, strict=True):
                cell["row"] = row
                cell["position"] = slot_position
            return self._with_cells(fresh, cells)

        self._merge_payload(merge)
        return self

    def _merge_payload(self, merge: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        """Write ``merge(sheet under the lock)`` and adopt the result.

        ``merge`` runs under the document lock and must not perform I/O.
        """
        if self.id is None:
            raise DocumentRuntimeError(f"{self.__class__.__name__} has no id")
        updated = self._runtime.update_sheet_payload(
            sheet_id=self.id,
            sheet_type=self._sheet_type,
            merge=merge,
        )
        object.__setattr__(self, "_payload", _sheet_payload(updated))

    def _cells_payload(self) -> list[dict[str, Any]]:
        cells = self.payload.get("cells", [])
        if not isinstance(cells, list):
            return []
        return [_cell_payload(cell) for cell in cells]

    def _with_cells(
        self, fresh: dict[str, Any], cells: builtins.list[dict[str, Any]]
    ) -> dict[str, Any]:
        fresh["cells"] = cells
        if self._sheet_type == "NOTESHEET":
            fresh["uxState"] = self._sync_insight_cell_layout(fresh)
        return fresh

    @staticmethod
    def _place_new_cell(
        payload: dict[str, Any],
        *,
        existing_cells: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        """Give a new notesheet cell a row and position below ``existing_cells``."""
        normalized = cast(dict[str, Any], _clone_data(payload))
        row_values = [
            cast(int, raw_payload["row"])
            for raw_payload in existing_cells
            if isinstance(raw_payload.get("row"), int)
        ]
        if "row" not in normalized:
            normalized["row"] = max(row_values, default=-1) + 1

        row_value = normalized.get("row")
        if not isinstance(row_value, int):
            row_value = max(row_values, default=-1) + 1
            normalized["row"] = row_value

        if "position" not in normalized:
            row_positions = [
                cast(int, raw_payload["position"])
                for raw_payload in existing_cells
                if raw_payload.get("row") == row_value
                and isinstance(raw_payload.get("position"), int)
            ]
            normalized["position"] = max(row_positions, default=-1) + 1

        normalized.setdefault("height", 0)
        normalized.setdefault("width", 0)
        return normalized

    def _materialize_image_cell_payload(
        self,
        payload: dict[str, Any],
        *,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        normalized = cast(dict[str, Any], _clone_data(payload))
        cell_type = normalized.get("type")
        if not isinstance(cell_type, str) or cell_type.strip().upper() != "IMAGE":
            return normalized
        original_contents = normalized.get("contents")
        materialized_contents = self._materialize_image_contents(
            original_contents,
            name=name,
            content_type=content_type,
            category=category,
            description=description,
        )
        location = self._image_location_from_contents(materialized_contents)
        if location is None:
            normalized["contents"] = materialized_contents
            return normalized

        normalized["image"] = location
        normalized.pop("contents", None)
        annotations = self._image_annotations_from_contents(materialized_contents)
        if annotations is None:
            annotations = self._default_image_annotations(
                original_contents=original_contents,
                materialized_contents=materialized_contents,
                explicit_name=name,
            )
        if annotations is not None:
            normalized["annotations"] = annotations
        return normalized

    def _materialize_image_contents(
        self,
        contents: Any,
        *,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
    ) -> Any:
        if isinstance(contents, Mapping):
            payload = dict(contents)
            source = payload.get("src", payload.get("location"))
            resolved = self._materialize_image_source(
                source,
                name=name,
                content_type=content_type,
                category=category,
                description=description,
            )
            if isinstance(resolved, str) and resolved:
                return resolved
            if isinstance(source, str) and source:
                return source
            return payload

        resolved = self._materialize_image_source(
            contents,
            name=name,
            content_type=content_type,
            category=category,
            description=description,
        )
        if resolved is not contents:
            return resolved

        if hasattr(contents, "to_dict"):
            payload = cast(dict[str, Any], contents.to_dict())
            location = payload.get("location")
            if isinstance(location, str):
                return location
        if hasattr(contents, "to_vi_dict"):
            payload = cast(dict[str, Any], contents.to_vi_dict())
            location = payload.get("location")
            if isinstance(location, str):
                return location
        return contents

    @staticmethod
    def _image_location_from_contents(contents: Any) -> str | None:
        if isinstance(contents, str) and contents.strip():
            value = contents.strip()
            if _is_document_image_location(value):
                return value
            if _is_url_like_image_source(value):
                return value
            return None
        if isinstance(contents, Mapping):
            for key in ("imageLocation", "location", "src", "url", "href", "path"):
                raw_value = contents.get(key)
                if isinstance(raw_value, str) and raw_value.strip():
                    normalized = raw_value.strip()
                    if _is_document_image_location(normalized):
                        return normalized
                    if _is_url_like_image_source(normalized):
                        return normalized
        if hasattr(contents, "to_dict"):
            return SheetHandle._image_location_from_contents(contents.to_dict())
        if hasattr(contents, "to_vi_dict"):
            return SheetHandle._image_location_from_contents(contents.to_vi_dict())
        return None

    @staticmethod
    def _image_annotations_from_contents(contents: Any) -> Any | None:
        if not isinstance(contents, Mapping):
            return None
        annotations = contents.get("annotations")
        if annotations is None:
            return None
        if isinstance(annotations, Sequence) and not isinstance(annotations, str | bytes):
            return list(annotations)
        return _clone_data(annotations)

    @staticmethod
    def _default_image_annotations(
        *,
        original_contents: Any,
        materialized_contents: Any,
        explicit_name: str | None,
    ) -> dict[str, Any] | None:
        image_name = explicit_name or _image_name_from_contents(original_contents)
        if image_name is None:
            image_name = _image_name_from_contents(materialized_contents)
        if image_name is None:
            return None
        return {
            "imageDate": int(time.time() * 1000),
            "imageName": image_name,
        }

    def _normalize_document_image_location(self, value: str) -> str | None:
        if "/documents/" in value and "/files/" in value and value.endswith("/content"):
            return value
        marker = "/files/files/"
        if marker in value and value.endswith("/content"):
            file_id = value.split(marker, 1)[1].split("/", 1)[0]
            if file_id:
                return self._runtime.document_file_location(attachment_id=file_id)
        marker = "/files/"
        if marker in value and value.endswith("/content"):
            trailing = value.split(marker, 1)[1]
            file_id = trailing.split("/", 1)[0]
            if file_id and "/" not in file_id:
                return self._runtime.document_file_location(attachment_id=file_id)
        return None

    def _materialize_image_source(
        self,
        source: Any,
        *,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
    ) -> Any:
        upload_input: Any | None = None
        resolved_name = name
        resolved_type = content_type

        if isinstance(source, str) and source.strip():
            stripped_source = source.strip()
            normalized_location = self._normalize_document_image_location(stripped_source)
            if normalized_location is not None:
                return normalized_location
            if _is_url_like_image_source(stripped_source):
                return stripped_source

        if isinstance(source, bytes | bytearray):
            upload_input = bytes(source)
            inferred_name, inferred_type = _sniff_image_bytes(upload_input)
            resolved_name = resolved_name or inferred_name
            resolved_type = resolved_type or inferred_type
        elif isinstance(source, os.PathLike):
            upload_input = source
            resolved_name = resolved_name or Path(source).name
        elif isinstance(source, str):
            if _is_local_path_string(source):
                upload_input = source
                resolved_name = resolved_name or Path(source).name
            elif _looks_like_local_image_path(source):
                raise DocumentRuntimeError(
                    f"Local image path {source!r} was not found. "
                    "Pass an existing path, bytes, or an existing uploaded image URL/path."
                )
        elif _is_file_like_image_input(source):
            upload_input = source
            inferred_name = getattr(source, "name", None)
            if isinstance(inferred_name, str) and inferred_name:
                resolved_name = resolved_name or Path(inferred_name).name

        if upload_input is None:
            return source

        if resolved_type is None and isinstance(upload_input, bytes):
            raise DocumentRuntimeError(
                "Image bytes must be a recognizable image format or provide content_type="
            )

        uploaded = self._runtime.upload_image(
            file=upload_input,
            name=resolved_name,
            content_type=resolved_type,
            category=category,
            description=description,
        )
        file_id = getattr(uploaded, "id", UNSET)
        if file_id is not UNSET:
            return self._runtime.document_file_location(attachment_id=str(file_id))
        location = getattr(uploaded, "location", UNSET)
        if isinstance(location, str) and location:
            normalized_location = self._normalize_document_image_location(location)
            if normalized_location is not None:
                return normalized_location
            return location
        raise DocumentRuntimeError("Uploaded image did not return a usable content location")

    @staticmethod
    def _sync_insight_cell_layout(payload: Mapping[str, Any]) -> dict[str, Any]:
        """Return the ``uxState`` whose ``cellLayout`` matches the payload's cells."""
        ux_state = payload.get("uxState")
        normalized_ux_state = dict(ux_state) if isinstance(ux_state, Mapping) else {}
        raw_layout = normalized_ux_state.get("cellLayout")
        existing_layout = (
            list(raw_layout)
            if isinstance(raw_layout, Sequence) and not isinstance(raw_layout, str | bytes)
            else []
        )
        layout: list[dict[str, Any]] = []
        cells = payload.get("cells", [])
        if not isinstance(cells, list):
            cells = []
        for index, cell in enumerate(cells):
            if not isinstance(cell, Mapping):
                continue
            existing_entry = (
                existing_layout[index]
                if index < len(existing_layout) and isinstance(existing_layout[index], Mapping)
                else {}
            )
            row = cell.get("row")
            if not isinstance(row, int):
                row = (
                    existing_entry.get("row")
                    if isinstance(existing_entry.get("row"), int)
                    else index
                )
            position = cell.get("position")
            if not isinstance(position, int):
                position = (
                    existing_entry.get("position")
                    if isinstance(existing_entry.get("position"), int)
                    else 0
                )
            is_map_cell = _is_map_cell_payload(cell)
            width = (
                existing_entry.get("width")
                if isinstance(existing_entry.get("width"), int | float)
                else (1050 if is_map_cell else 960)
            )
            height = (
                existing_entry.get("height")
                if isinstance(existing_entry.get("height"), int | float)
                else (650 if is_map_cell else None)
            )
            layout_entry: dict[str, Any] = {"row": row, "position": position, "width": width}
            if height is not None:
                layout_entry["height"] = height
            layout.append(layout_entry)
        normalized_ux_state["cellLayout"] = layout
        return normalized_ux_state

    def _cell_by_id(self, cell_id: int) -> dict[str, Any] | None:
        for cell in self._cells_payload():
            if cell.get("id") == cell_id:
                return cell
        return None

    def _update_cell_payload(self, *, cell_id: int, payload: dict[str, Any]) -> None:
        """Write the difference between the held cell and ``payload`` onto the fresh cell.

        Keys whose value differs from the held cell are set, keys the payload
        dropped are removed, and every other key keeps the value it has under
        the lock.
        """
        held = self._cell_by_id(cell_id)
        if held is None:
            raise DocumentRuntimeError(f"Cell {cell_id} was not found")
        changed = {
            key: value for key, value in payload.items() if key not in held or held[key] != value
        }
        dropped = [key for key in held if key not in payload]

        def merge(fresh: dict[str, Any]) -> dict[str, Any]:
            cells = _fresh_cells(fresh)
            target = cells[_fresh_cell_index(cells, cell_id)]
            for key in dropped:
                target.pop(key, None)
            target.update(cast(dict[str, Any], _clone_data(changed)))
            return self._with_cells(fresh, cells)

        self._merge_payload(merge)


# The private name, kept for callers that imported it.
_SheetHandle = SheetHandle


def _has_int_id(cell: Mapping[str, Any]) -> bool:
    return isinstance(cell.get("id"), int) and not isinstance(cell.get("id"), bool)


def _fresh_cells(fresh: Mapping[str, Any]) -> list[dict[str, Any]]:
    cells = fresh.get("cells", [])
    if not isinstance(cells, list):
        return []
    return [cell for cell in cells if isinstance(cell, dict)]


_CellT = TypeVar("_CellT", bound=Mapping[str, Any])


def _cell_slots(cells: Sequence[Mapping[str, Any]]) -> list[tuple[int, int]]:
    """The ``(row, position)`` slot of each cell, index-aligned with `cells`.

    A cell without a row gets a row of its own below the placed ones.
    """
    placed_rows = [cell["row"] for cell in cells if isinstance(cell.get("row"), int)]
    next_row = max(placed_rows, default=-1) + 1
    slots: list[tuple[int, int]] = []
    for index, cell in enumerate(cells):
        row = cell.get("row")
        if not isinstance(row, int):
            row = next_row + index
        slot_position = cell.get("position")
        if not isinstance(slot_position, int):
            slot_position = 0
        slots.append((row, slot_position))
    return slots


def _layout_slots(cells: Sequence[Mapping[str, Any]]) -> list[tuple[int, int]]:
    """The ``(row, position)`` slots the cells occupy, in the order the sheet renders them."""
    return sorted(_cell_slots(cells))


def _render_order(cells: Sequence[_CellT]) -> list[_CellT]:
    """`cells` in the order the sheet renders them: by row, then position.

    Cells on the same slot keep their sheet order. When a cell has no row the
    rendered order is unknown, and the sheet order is kept as it is.
    """
    # The server returns a sheet's cells in id order, not in the order
    # the SDK wrote them, so the array order is not the rendered order once a
    # cell has moved. Listing in array order showed a move as lost, and a
    # second move picked its target index from that order and scrambled rows.
    if not all(isinstance(cell.get("row"), int) for cell in cells):
        return list(cells)
    slots = _cell_slots(cells)
    ranked = sorted(range(len(cells)), key=lambda index: (slots[index], index))
    return [cells[index] for index in ranked]


def _fresh_cell_index(cells: Sequence[Mapping[str, Any]], cell_id: int) -> int:
    for index, cell in enumerate(cells):
        if cell.get("id") == cell_id:
            return index
    # The held payload still lists a cell a colleague has deleted.
    # Writing it back would resurrect it, so the edit fails instead.
    raise DocumentRuntimeError(
        f"Cell {cell_id} was not found on the sheet. It may have been deleted since "
        "this handle was read. Call refresh() and retry."
    )


def _insight_cell_model(payload: dict[str, Any]) -> InsightTypedCell:
    return parse_insight_cell(payload)


def _insight_cell_handle(owner: InsightHandle, payload: dict[str, Any]) -> InsightCellHandle:
    cell = _insight_cell_model(payload)
    if isinstance(cell, TextInsightCell):
        return TextInsightCellHandle(owner, payload)
    if isinstance(cell, ImageInsightCell):
        return ImageInsightCellHandle(owner, payload)
    if isinstance(cell, TableCell):
        return TableInsightCellHandle(owner, payload)
    if isinstance(cell, SummaryCell):
        return SummaryInsightCellHandle(owner, payload)
    if isinstance(cell, MapCell):
        return MapInsightCellHandle(owner, payload)
    if isinstance(cell, TimelineCell):
        return TimelineInsightCellHandle(owner, payload)
    if isinstance(cell, NetworkCell):
        return NetworkInsightCellHandle(owner, payload)
    if isinstance(cell, TextAnalyticsCell):
        return TextAnalyticsInsightCellHandle(owner, payload)
    if isinstance(cell, VisualizationInsightCell):
        return VisualizationInsightCellHandle(owner, payload)
    return InsightCellHandle(owner, payload)


class InsightCellHandle(RawBackedHandle):
    """Bound handle for one cell inside an insight sheet.

    Args:
        owner: Bound insight handle that owns the cell.
        payload: Raw cell payload for the current cell snapshot.
    """

    _raw_attr = "_payload"

    def __init__(self, owner: InsightHandle, payload: dict[str, Any]) -> None:
        """Bind the handle to its owning insight and a copy of the cell payload."""
        object.__setattr__(self, "_owner", owner)
        object.__setattr__(self, "_payload", _clone_data(payload))

    def __repr__(self) -> str:
        """Return a debug representation summarizing the cell's identity and layout."""
        details = [f"id={self.id!r}", f"type={self.type!r}"]
        visualization_type = self.visualization_type
        if visualization_type is not None:
            details.append(f"visualization_type={visualization_type!r}")
        if self.row is not None:
            details.append(f"row={self.row!r}")
        if self.position is not None:
            details.append(f"position={self.position!r}")
        return f"{self.__class__.__name__}({', '.join(details)})"

    def __setattr__(self, name: str, value: Any) -> None:
        """Block public attribute writes, steering callers to :meth:`update`.

        Raises:
            AttributeError: When assigning to any non-private attribute, since
                cell edits must go through :meth:`update` rather than autosave.
        """
        if name.startswith("_"):
            object.__setattr__(self, name, value)
            return
        raise AttributeError(
            _autosave_disabled_message(
                owner_name=self.__class__.__name__,
                field_name=name,
                explicit_hint=f"update({name}=...)",
            )
        )

    @property
    def row(self) -> int | None:
        """Zero-based grid row of the cell within the insight, if set."""
        return raw_int(self.raw, "row")

    @property
    def position(self) -> int | None:
        """Ordinal position of the cell within its row, if set."""
        return raw_int(self.raw, "position")

    @property
    def height(self) -> int | None:
        """Cell height in grid units, if set."""
        return raw_int(self.raw, "height")

    @property
    def width(self) -> int | None:
        """Cell width in grid units, if set."""
        return raw_int(self.raw, "width")

    @property
    def version(self) -> int | None:
        """Optimistic-concurrency version of the cell, if reported."""
        return raw_int(self.raw, "version")

    @property
    def last_modified(self) -> str | None:
        """ISO-8601 timestamp of the cell's last modification, if reported."""
        # May arrive as a datetime from the generated model; raw_get + cast
        # passes it through where raw_str would filter a non-str value.
        return cast(str | None, raw_get(self.raw, "lastModified", "last_modified"))

    @property
    def id(self) -> int | None:
        """Server-assigned identifier of the cell, if it has been persisted."""
        return raw_int(self.raw, "id")

    @property
    def type(self) -> str | None:
        """VI cell type discriminator (for example ``"TEXT"`` or ``"VISUALIZATION"``)."""
        return cast(str | None, getattr(self.cell, "type", None))

    @property
    def visualization_type(self) -> str | None:
        """Visualization subtype for visualization cells, if applicable."""
        return cast(str | None, getattr(self.cell, "visualization_type", None))

    @property
    def contents(self) -> object | None:
        """Free-form cell contents, whose shape depends on the cell type."""
        return cast(object | None, getattr(self.cell, "contents", raw_get(self.raw, "contents")))

    @property
    def payload(self) -> JsonObject:
        """A mutable deep copy of the raw cell payload."""
        return cast(
            JsonObject,
            _clone_data(cast(JsonObject, object.__getattribute__(self, "_payload"))),
        )

    @property
    def cell(self) -> InsightTypedCell:
        """The payload parsed into the typed insight-cell model for this cell type."""
        return _insight_cell_model(self.payload)

    def refresh(self) -> InsightCellHandle:
        """Reload this cell from the owning insight."""
        if self.id is None:
            raise DocumentRuntimeError("InsightCellHandle has no id")
        owner = cast(InsightHandle, object.__getattribute__(self, "_owner"))
        refreshed = owner._cell_by_id(self.id)
        if refreshed is None:
            raise DocumentRuntimeError(f"Cell {self.id} was not found")
        object.__setattr__(self, "_payload", refreshed)
        return _insight_cell_handle(owner, refreshed)

    def update(
        self,
        *,
        cell: Mapping[str, Any] | BaseVIEntity | None = None,
        **changes: Any,
    ) -> InsightCellHandle:
        """Persist changes to this cell and return the refreshed handle.

        Args:
            cell: Optional replacement cell payload or handwritten ``InsightCell`` model.
            **changes: Raw cell payload fields to replace.

        Returns:
            The refreshed typed cell handle.
        """
        if self.id is None:
            raise DocumentRuntimeError("InsightCellHandle has no id")
        owner = cast(InsightHandle, object.__getattribute__(self, "_owner"))
        payload = self.payload
        if cell is not None:
            replacement = normalize_insight_cell_payload(cell)
            for key in ("row", "position", "height", "width"):
                if key not in replacement and key in payload:
                    replacement[key] = payload[key]
            payload = replacement
        _validate_update_keys(
            changes,
            allowed_keys=_cell_allowed_update_keys(payload),
            context="insight cell",
        )
        payload.update(changes)
        payload["id"] = self.id
        payload = owner._materialize_image_cell_payload(payload)
        owner._update_cell_payload(cell_id=self.id, payload=payload)
        refreshed = owner._cell_by_id(self.id)
        if refreshed is not None:
            object.__setattr__(self, "_payload", refreshed)
            return _insight_cell_handle(owner, refreshed)
        return self

    def remove(self) -> None:
        """Remove this cell from the owning insight."""
        if self.id is None:
            raise DocumentRuntimeError("InsightCellHandle has no id")
        owner = cast(InsightHandle, object.__getattribute__(self, "_owner"))
        owner.remove_cell(self.id)

    def to_dict(self) -> JsonObject:
        """Return a mutable copy of the current cell payload."""
        return self.payload


class TextInsightCellHandle(InsightCellHandle):
    """Cell handle for a text (rich-text/markdown) insight cell."""

    @property
    def cell(self) -> TextInsightCell:
        """The payload parsed into the typed text-cell model."""
        return cast(TextInsightCell, super().cell)

    @property
    def contents(self) -> str | None:
        """The cell's text body, if any."""
        return self.cell.contents


class ImageInsightCellHandle(InsightCellHandle):
    """Cell handle for an image insight cell."""

    @property
    def cell(self) -> ImageInsightCell:
        """The payload parsed into the typed image-cell model."""
        return cast(ImageInsightCell, super().cell)


class VisualizationInsightCellHandle(InsightCellHandle):
    """Cell handle for a data-visualization insight cell.

    Base class for the concrete visualization handles (table, summary, map,
    timeline, network, text analytics) sharing the query/filter surface.
    """

    @property
    def cell(self) -> VisualizationInsightCell:
        """The payload parsed into the typed visualization-cell model."""
        return cast(VisualizationInsightCell, super().cell)

    @property
    def documents(self) -> list[CellDocumentRef]:
        """References to the source documents/entities the visualization queries."""
        return list(getattr(self.cell, "documents", []))

    @property
    def filter_model(self) -> FilterModel | None:
        """The filter applied to the visualization's data, if any."""
        return cast(FilterModel | None, getattr(self.cell, "filter_model", None))

    @property
    def results_per_page(self) -> int | None:
        """Page size requested for the visualization's results, if set."""
        return cast(int | None, getattr(self.cell, "results_per_page", None))

    @property
    def visualization_options(self) -> VisualizationOptions | None:
        """Rendering options controlling how the visualization is displayed."""
        return cast(VisualizationOptions | None, getattr(self.cell, "visualization_options", None))

    @property
    def result(self) -> object | None:
        """The last computed visualization result payload, if present."""
        return cast(object | None, self.cell.result)


class TableInsightCellHandle(VisualizationInsightCellHandle):
    """Visualization cell handle for a tabular insight cell."""

    @property
    def cell(self) -> TableCell:
        """The payload parsed into the typed table-cell model."""
        return cast(TableCell, super().cell)

    @property
    def result(self) -> TableVisualizationResult | None:
        """The table visualization result wrapper, if computed."""
        return cast(TableVisualizationResult | None, getattr(self.cell, "result", None))

    @property
    def table_result(self) -> TableResult | None:
        """The parsed table rows/columns result, if available."""
        cell = self.cell
        return cast(TableResult | None, getattr(cell, "table_result", None))


class SummaryInsightCellHandle(VisualizationInsightCellHandle):
    """Visualization cell handle for a summary (aggregate metrics) insight cell."""

    @property
    def cell(self) -> SummaryCell:
        """The payload parsed into the typed summary-cell model."""
        return cast(SummaryCell, super().cell)

    @property
    def result(self) -> SummaryVisualizationResult | None:
        """The summary visualization result wrapper, if computed."""
        return cast(SummaryVisualizationResult | None, getattr(self.cell, "result", None))

    @property
    def summary_result(self) -> SummaryResult | None:
        """The parsed summary aggregation result, if available."""
        cell = self.cell
        return cast(SummaryResult | None, getattr(cell, "summary_result", None))


class MapInsightCellHandle(VisualizationInsightCellHandle):
    """Visualization cell handle for a geospatial map insight cell."""

    @property
    def cell(self) -> MapCell:
        """The payload parsed into the typed map-cell model."""
        return cast(MapCell, super().cell)

    @property
    def result(self) -> MapVisualizationResult | None:
        """The map visualization result wrapper, if computed."""
        return cast(MapVisualizationResult | None, getattr(self.cell, "result", None))

    @property
    def map_result(self) -> MapResult | None:
        """The parsed map result (plotted features/points), if available."""
        cell = self.cell
        return cast(MapResult | None, getattr(cell, "map_result", None))

    @property
    def initial_view(self) -> MapInitialView | None:
        """The initial center/zoom the map opens with, if configured."""
        cell = self.cell
        return cast(MapInitialView | None, getattr(cell, "initial_view", None))

    @property
    def tile_provider(self) -> str | None:
        """Identifier of the base-map tile provider, if configured."""
        cell = self.cell
        return cast(str | None, getattr(cell, "tile_provider", None))


class TimelineInsightCellHandle(VisualizationInsightCellHandle):
    """Visualization cell handle for a timeline insight cell."""

    @property
    def cell(self) -> TimelineCell:
        """The payload parsed into the typed timeline-cell model."""
        return cast(TimelineCell, super().cell)

    @property
    def result(self) -> TimelineVisualizationResult | None:
        """The timeline visualization result wrapper, if computed."""
        return cast(TimelineVisualizationResult | None, getattr(self.cell, "result", None))

    @property
    def timeline_result(self) -> TimelineResult | None:
        """The parsed timeline events result, if available."""
        cell = self.cell
        return cast(TimelineResult | None, getattr(cell, "timeline_result", None))

    @property
    def timeline_view_range(self) -> TimelineViewRange | None:
        """The visible start/end time window of the timeline, if configured."""
        cell = self.cell
        return cast(TimelineViewRange | None, getattr(cell, "timeline_view_range", None))


class NetworkInsightCellHandle(VisualizationInsightCellHandle):
    """Visualization cell handle for a network (node-link graph) insight cell."""

    @property
    def cell(self) -> NetworkCell:
        """The payload parsed into the typed network-cell model."""
        return cast(NetworkCell, super().cell)

    @property
    def result(self) -> NetworkVisualizationResult | None:
        """The network visualization result wrapper, if computed."""
        return cast(NetworkVisualizationResult | None, getattr(self.cell, "result", None))

    @property
    def network_data(self) -> InsightNetworkData | None:
        """Raw network nodes/links payload for this cell."""
        cell = self.cell
        return cast(InsightNetworkData | None, getattr(cell, "network_data", None))

    @property
    def nodes(self) -> dict[str, InsightNetworkNode]:
        """Mapping of node id to node model, or empty when no network data exists."""
        network = self.network_data
        return network.nodes if network is not None else {}

    @property
    def links(self) -> list[InsightNetworkLink]:
        """List of link models, or empty when no network data exists."""
        network = self.network_data
        return network.links if network is not None else []

    @property
    def zoom_level(self) -> int | float | None:
        """The graph zoom level, taken from the cell or falling back to the result."""
        cell = self.cell
        zoom_level = cast(int | float | None, getattr(cell, "zoom_level", None))
        if zoom_level is not None:
            return zoom_level
        result = self.result
        if result is None:
            return None
        return result.zoom_level


class TextAnalyticsInsightCellHandle(VisualizationInsightCellHandle):
    """Visualization cell handle for a text-analytics insight cell."""

    @property
    def cell(self) -> TextAnalyticsCell:
        """The payload parsed into the typed text-analytics-cell model."""
        return cast(TextAnalyticsCell, super().cell)

    @property
    def result(self) -> TextAnalyticsResult | None:
        """The text-analytics result (extracted terms/entities), if computed."""
        return cast(TextAnalyticsResult | None, getattr(self.cell, "result", None))


class InsightCellsManager:
    """Collection helper for cells within one bound insight.

    Args:
        owner: Bound insight handle that owns the cell collection.
    """

    def __init__(self, owner: InsightHandle) -> None:
        """Bind the manager to the insight whose cells it manages."""
        self._owner = owner

    def __repr__(self) -> str:
        """Return a debug representation identifying the owning insight."""
        return f"InsightCellsManager(insight_id={self._owner.id!r})"

    def list(self) -> builtins.list[InsightCellHandle]:
        """List cells in the order the insight renders them (by row, then position)."""
        return [
            _insight_cell_handle(self._owner, payload)
            for payload in _render_order(self._owner._cells_payload())
        ]

    def get(self, *, cell_id: int) -> InsightCellHandle | None:
        """Fetch one cell handle by id.

        Args:
            cell_id: Insight cell identifier.

        Returns:
            The typed cell handle, or ``None`` when it does not exist.
        """
        payload = self._owner._cell_by_id(cell_id)
        if payload is None:
            return None
        return _insight_cell_handle(self._owner, payload)

    def _cell_layout_kwargs(
        self,
        *,
        row: int | None,
        position: int | None,
        height: int | None,
        width: int | None,
        extra: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = dict(extra or {})
        if row is not None:
            payload["row"] = row
        if position is not None:
            payload["position"] = position
        if height is not None:
            payload["height"] = height
        if width is not None:
            payload["width"] = width
        return payload

    def add_text(
        self,
        *,
        contents: str,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a text cell from plain string contents.

        Args:
            contents: Cell text contents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.text(
                contents,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_image(
        self,
        *,
        contents: Any,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create an image cell from an existing image payload or URL-like contents.

        Args:
            contents: Existing image payload, URL-like string, local image path, or image bytes.
            name: Optional uploaded-image name when ``contents`` is uploaded in the background.
            content_type: Optional uploaded-image MIME type when ``contents`` is uploaded.
            category: Optional uploaded-image category.
            description: Optional uploaded-image description.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        # Name, content_type, category and description were documented
        # and accepted but never reached the upload, so the file was stored as
        # "insight-image.png" and an ICO with content_type= was refused.
        return self._create(
            InsightCell.image(
                contents,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            ),
            image_options={
                "name": name,
                "content_type": content_type,
                "category": category,
                "description": description,
            },
        )

    def add_table(
        self,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a table cell from explicit cell parameters.

        Args:
            result: Optional explicit result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.table(
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_table_from_documents(
        self,
        *,
        documents: Sequence[Any],
        columns: Sequence[str | tuple[str, str] | TableColumn],
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a table cell from a document collection and column specs.

        Args:
            documents: Bound documents or document-like payloads.
            columns: Field names, ``(field, label)`` tuples, or ``TableColumn`` specs.
            result: Must remain ``None`` when deriving from documents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.table_from_documents(
                documents=list(documents),
                columns=list(columns),
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_summary(
        self,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a summary cell from explicit cell parameters.

        Args:
            result: Optional explicit result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.summary(
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_summary_from_documents(
        self,
        *,
        documents: Sequence[Any],
        fields: Sequence[str | tuple[str, str] | SummaryFieldSpec],
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a summary cell from documents and field specs.

        Args:
            documents: Bound documents or document-like payloads.
            fields: Field names, ``(field, label)`` tuples, or ``SummaryFieldSpec`` specs.
            result: Must remain ``None`` when deriving from documents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.summary_from_documents(
                documents=list(documents),
                fields=list(fields),
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_map(
        self,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a map cell from explicit map parameters.

        Args:
            result: Optional explicit result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.map(
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_map_from_documents(
        self,
        *,
        documents: Sequence[Any],
        latitude_field: str,
        longitude_field: str,
        label_field: str = "_label",
        tile_provider: str = "SAS Open Street Map",
        initial_view: Mapping[str, Any] | BaseVIEntity | Sequence[Sequence[float]] | None = None,
        zoom: int | float | None = None,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a map cell from document coordinates and label fields.

        Args:
            documents: Bound documents or document-like payloads.
            latitude_field: Field holding latitude values.
            longitude_field: Field holding longitude values.
            label_field: Field used for map labels.
            tile_provider: Tile provider name.
            initial_view: Optional initial-view payload.
            zoom: Optional zoom level override.
            result: Must remain ``None`` when deriving from documents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.map_from_documents(
                documents=list(documents),
                latitude_field=latitude_field,
                longitude_field=longitude_field,
                label_field=label_field,
                tile_provider=tile_provider,
                initial_view=initial_view,
                zoom=zoom,
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_timeline(
        self,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a timeline cell from explicit timeline parameters.

        Args:
            result: Optional explicit result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.timeline(
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_timeline_from_documents(
        self,
        *,
        documents: Sequence[Any],
        events: Sequence[str | tuple[str, str] | TimelineEventSpec],
        interval: str | None = None,
        interval_count: int | None = None,
        minimum_cluster_size: int | None = None,
        order: TimelineOrder | BaseVIEntity | Mapping[str, Any] | None = None,
        padding_factor: int | float | None = None,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a timeline cell from documents and event specs.

        Args:
            documents: Bound documents or document-like payloads.
            events: Event-field specs for the timeline.
            interval: Optional timeline interval bucket.
            interval_count: Optional interval bucket count.
            minimum_cluster_size: Optional minimum cluster size.
            order: Optional timeline ordering payload.
            padding_factor: Optional timeline padding factor.
            result: Must remain ``None`` when deriving from documents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.timeline_from_documents(
                documents=list(documents),
                events=list(events),
                interval=interval,
                interval_count=interval_count,
                minimum_cluster_size=minimum_cluster_size,
                order=order,
                padding_factor=padding_factor,
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_network(
        self,
        *,
        contents: Any = None,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a network cell from explicit network payload pieces.

        Args:
            contents: Optional freeform contents payload.
            result: Optional explicit result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.network(
                contents,
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_network_from_documents(
        self,
        *,
        documents: Sequence[Any],
        links: Sequence[tuple[str, str] | NetworkLinkSpec | Mapping[str, Any]] | None = None,
        zoom_level: int | float = 1,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a network cell from documents and inferred or explicit links.

        Args:
            documents: Bound documents or document-like payloads.
            links: Optional network-link specs.
            zoom_level: Initial zoom level.
            result: Must remain ``None`` when deriving from documents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.network_from_documents(
                documents=list(documents),
                links=list(links) if links is not None else None,
                zoom_level=zoom_level,
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def add_text_analytics(
        self,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> InsightCellHandle:
        """Create a text-analytics cell from explicit parameters.

        Args:
            result: Optional explicit result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell payload properties.

        Returns:
            The created typed cell handle.
        """
        return self._create(
            InsightCell.text_analytics(
                result=result,
                **self._cell_layout_kwargs(
                    row=row,
                    position=position,
                    height=height,
                    width=width,
                    extra=extra,
                ),
            )
        )

    def update(
        self,
        *,
        cell_id: int,
        cell: Mapping[str, Any] | BaseVIEntity | None = None,
        **changes: Any,
    ) -> InsightCellHandle:
        """Update one existing cell by id.

        Args:
            cell_id: Insight cell identifier.
            cell: Optional replacement cell payload or handwritten ``InsightCell`` model.
            **changes: Raw cell payload fields to replace.

        Returns:
            The updated typed cell handle.
        """
        handle = self.get(cell_id=cell_id)
        if handle is None:
            raise DocumentRuntimeError(f"Cell {cell_id} was not found")
        return handle.update(cell=cell, **changes)

    def remove(self, *, cell_id: int) -> None:
        """Remove one cell by id.

        Removing a cell detaches a sub-element from its insight sheet; use
        :meth:`InsightsManager.delete` to destroy the whole insight.

        Args:
            cell_id: Insight cell identifier.

        Raises:
            DocumentRuntimeError: If the cell is no longer on the sheet.
        """
        self._owner.remove_cell(cell_id)

    def move(self, *, cell_id: int, position: int) -> InsightCellHandle:
        """Move one cell to a zero-based position and return the moved handle.

        The cells keep the ``row``/``position`` slots the sheet already has and
        fill them in the new order, so the rendered order follows the move and
        the grid keeps its shape.

        Args:
            cell_id: Insight cell identifier.
            position: Zero-based target position in the rendered order.

        Returns:
            The moved typed cell handle.
        """
        self._owner.move_cell(cell_id, position)
        moved = self.get(cell_id=cell_id)
        if moved is None:
            raise DocumentRuntimeError(f"Cell {cell_id} was not found")
        return moved

    def _create(
        self, cell: InsightCell, *, image_options: Mapping[str, Any] | None = None
    ) -> InsightCellHandle:
        existing_ids, placed = self._owner._add_cell(
            normalize_insight_cell_payload(cell), image_options=image_options
        )
        # "new" means absent under the lock. Compared with the held
        # cells, a cell a colleague had just added was returned as the created one.
        candidates = [
            item for item in self._owner._cells_payload() if item.get("id") not in existing_ids
        ]
        for raw_payload in candidates:
            if all(raw_payload.get(key) == value for key, value in placed.items()):
                return _insight_cell_handle(self._owner, raw_payload)
        if candidates:
            return _insight_cell_handle(self._owner, candidates[-1])
        raise DocumentRuntimeError("Insight cell was not created")


class InsightHandle(SheetHandle):
    """Bound handle for one insight sheet.

    Args:
        runtime: Document runtime that owns the sheet snapshot.
        payload: Raw insight sheet payload.
    """

    _sheet_type = "NOTESHEET"
    _sheet_internal_attrs = frozenset({"cells"})
    cells: InsightCellsManager

    def __init__(self, runtime: DocumentRuntime, payload: dict[str, Any]) -> None:
        """Bind the insight to its runtime and attach the cell collection manager."""
        super().__init__(runtime, payload)
        object.__setattr__(self, "cells", InsightCellsManager(self))

    def to_text(self) -> str:
        """Render the text-like contents of all cells as a plain-text string.

        Symmetric with :meth:`to_markdown` and :meth:`to_dict`; the name makes
        clear that the value is returned (use ``print(insight.to_text())`` to
        emit it).
        """
        contents = []
        for cell in self.cells.list():
            value = cell.payload.get("contents")
            if value is not None:
                contents.append(str(value))
        return "\n\n".join(contents)

    def to_markdown(self, *, include_cell_headings: bool = False) -> str:
        """Render the insight as clean, structured markdown.

        Args:
            include_cell_headings: Whether to add explicit cell boundary headings.

        Returns:
            Markdown representation of the current insight.
        """
        base_url = None
        if getattr(self._runtime.datahub_api, "_client", None) is not None:
            client = self._runtime.datahub_api._client.get_httpx_client()
            base_url = str(getattr(client, "base_url", "")) or None
        return render_insight_markdown(
            insight_name=self.name,
            cells=self.cells.list(),
            base_url=base_url,
            include_cell_headings=include_cell_headings,
        )


class InsightsManager:
    """Bound helper for insight sheets attached to one document."""

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the manager to the document runtime whose insights it manages."""
        self._runtime = runtime

    def list(self) -> builtins.list[InsightHandle]:
        """List insight sheets attached to the document."""
        return [
            InsightHandle(self._runtime, sheet.to_dict())
            for sheet in self._runtime.list_sheets(sheet_type="NOTESHEET")
        ]

    async def list_async(self) -> builtins.list[InsightHandle]:
        """Asynchronously list insight sheets attached to the document."""
        return [
            InsightHandle(self._runtime, sheet.to_dict())
            for sheet in await self._runtime.list_sheets_async(sheet_type="NOTESHEET")
        ]

    def get(self, *, insight_id: int) -> InsightHandle | None:
        """Fetch one insight sheet by id.

        Args:
            insight_id: Insight sheet identifier.

        Returns:
            The bound insight handle, or ``None`` when no sheet has that id or
            the sheet with that id is not an insight (``NOTESHEET``).

        Raises:
            DocumentOperationError: When Data Hub rejects the read.
        """
        sheet = self._runtime.get_sheet(sheet_id=insight_id, sheet_type="NOTESHEET")
        if sheet is None:
            return None
        return InsightHandle(self._runtime, sheet.to_dict())

    async def get_async(self, *, insight_id: int) -> InsightHandle | None:
        """Asynchronously fetch one insight sheet by id.

        Args:
            insight_id: Insight sheet identifier.

        Returns:
            The bound insight handle, or ``None`` when no sheet has that id or
            the sheet with that id is not an insight (``NOTESHEET``).

        Raises:
            DocumentOperationError: When Data Hub rejects the read.
        """
        sheet = await self._runtime.get_sheet_async(sheet_id=insight_id, sheet_type="NOTESHEET")
        if sheet is None:
            return None
        return InsightHandle(self._runtime, sheet.to_dict())

    def create(
        self,
        *,
        name: str,
        cells: Sequence[InsightCell | Mapping[str, Any]] | None = None,
        ux_state: dict[str, Any] | None = None,
        tab_order: int | None = None,
    ) -> InsightHandle:
        """Create a new insight sheet for the document.

        Args:
            name: Insight sheet title.
            cells: Initial cells, as :class:`InsightCell` values or raw
                mappings. When omitted, the sheet starts with one text cell
                saying when it was created.
            ux_state: UI layout state for the sheet. When omitted, the layout
                the VI UI uses for a new insight.
            tab_order: Position of the new sheet among the document's tabs.
                When omitted, the server assigns one.

        Returns:
            The created insight handle.

        Raises:
            DocumentOperationError: When Data Hub rejects the write, or accepts
                it but the new sheet cannot be found afterwards.
        """
        created = self._runtime.create_insight(
            insight=InsightCreate(
                name=name,
                cells=cast(list[InsightTypedCell], list(cells or [])),
                uxState=ux_state,
                tabOrder=tab_order,
            )
        )
        return InsightHandle(self._runtime, created.model_dump(by_alias=True, exclude_none=True))

    async def create_async(
        self,
        *,
        name: str,
        cells: Sequence[InsightCell | Mapping[str, Any]] | None = None,
        ux_state: dict[str, Any] | None = None,
        tab_order: int | None = None,
    ) -> InsightHandle:
        """Asynchronously create a new insight sheet for the document.

        Args:
            name: Insight sheet title.
            cells: Initial cells, as :class:`InsightCell` values or raw
                mappings. When omitted, the sheet starts with one text cell
                saying when it was created.
            ux_state: UI layout state for the sheet. When omitted, the layout
                the VI UI uses for a new insight.
            tab_order: Position of the new sheet among the document's tabs.
                When omitted, the server assigns one.

        Returns:
            The created insight handle.

        Raises:
            DocumentOperationError: When Data Hub rejects the write, or accepts
                it but the new sheet cannot be found afterwards.
        """
        created = await self._runtime.create_insight_async(
            insight=InsightCreate(
                name=name,
                cells=cast(list[InsightTypedCell], list(cells or [])),
                uxState=ux_state,
                tabOrder=tab_order,
            )
        )
        return InsightHandle(self._runtime, created.model_dump(by_alias=True, exclude_none=True))

    def update(self, *, insight_id: int, insight: InsightUpdate) -> InsightHandle:
        """Update an existing insight sheet.

        The top-level fields set on ``insight`` (``name``, ``ux_state``,
        ``tab_order``) are merged onto the sheet as it is under the document
        lock. ``cells``, when given, replaces the whole cell list; the cells
        the sheet held are gone. To change single cells, use the handle's
        ``cells`` manager.

        Args:
            insight_id: Insight sheet identifier.
            insight: The fields to change.

        Returns:
            The updated insight handle.

        Raises:
            DocumentOperationError: If the sheet does not exist or Data Hub
                rejects the write.
        """
        updated = self._runtime.update_insight(insight_id=insight_id, insight=insight)
        return InsightHandle(self._runtime, updated.model_dump(by_alias=True, exclude_none=True))

    async def update_async(self, *, insight_id: int, insight: InsightUpdate) -> InsightHandle:
        """Asynchronously update an existing insight sheet.

        Top-level fields are merged onto the sheet under the lock; ``cells``,
        when given, replaces the whole cell list. See :meth:`update`.

        Args:
            insight_id: Insight sheet identifier.
            insight: The fields to change.

        Returns:
            The updated insight handle.

        Raises:
            DocumentOperationError: If the sheet does not exist or Data Hub
                rejects the write.
        """
        updated = await self._runtime.update_insight_async(insight_id=insight_id, insight=insight)
        return InsightHandle(self._runtime, updated.model_dump(by_alias=True, exclude_none=True))

    def delete(self, *, insight_id: int) -> None:
        """Delete an insight sheet by id.

        Args:
            insight_id: Insight sheet identifier.
        """
        self._runtime.delete_sheet(sheet_id=insight_id, sheet_type="NOTESHEET")

    async def delete_async(self, *, insight_id: int) -> None:
        """Asynchronously delete an insight sheet by id.

        Args:
            insight_id: Insight sheet identifier.
        """
        await self._runtime.delete_sheet_async(sheet_id=insight_id, sheet_type="NOTESHEET")

    def copy_from(
        self,
        source: Document | tuple[str, str],
        *,
        insight_ids: Sequence[int],
    ) -> builtins.list[InsightHandle]:
        """Copy insight sheets from another document onto this document.

        Each id is verified to be an insight (``NOTESHEET``) of the source
        before anything is sent; copying a document onto itself is refused.

        Args:
            source: The document that owns the insights: a bound ``Document``,
                a ``(type, id)`` tuple, or any object exposing document-like
                identifier attributes.
            insight_ids: Identifiers of the source insights to copy.

        Returns:
            The newly created insight handles on this document, in tab order.

        Raises:
            DocumentOperationError: If ``insight_ids`` is empty, an id is not
                an insight of the source, the source is this document, or the
                document type is read-only.
        """
        sheets = _copy_sheets_from(
            self._runtime,
            source,
            sheet_ids=insight_ids,
            sheet_type="NOTESHEET",
            noun="insight",
        )
        return [InsightHandle(self._runtime, sheet.to_dict()) for sheet in sheets]

    async def copy_from_async(
        self,
        source: Document | tuple[str, str],
        *,
        insight_ids: Sequence[int],
    ) -> builtins.list[InsightHandle]:
        """Asynchronously copy insight sheets from another document onto this one.

        Args:
            source: The document that owns the insights: a bound ``Document``,
                a ``(type, id)`` tuple, or any object exposing document-like
                identifier attributes.
            insight_ids: Identifiers of the source insights to copy.

        Returns:
            The newly created insight handles on this document, in tab order.

        Raises:
            DocumentOperationError: If ``insight_ids`` is empty, an id is not
                an insight of the source, the source is this document, or the
                document type is read-only.
        """
        sheets = await _copy_sheets_from_async(
            self._runtime,
            source,
            sheet_ids=insight_ids,
            sheet_type="NOTESHEET",
            noun="insight",
        )
        return [InsightHandle(self._runtime, sheet.to_dict()) for sheet in sheets]

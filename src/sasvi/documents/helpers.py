# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for the documents feature layer.

Small utilities for payload normalization and filesystem/URL handling used by
the document, child-document, and insight implementations.
"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, cast
from urllib.parse import urlsplit

from .._document_runtime import DocumentRuntime, DocumentRuntimeError
from .._filters import filter_eq
from .._generated.datahub.models.sheet import Sheet
from .._typing import JsonObject
from ..handles import raw_get, raw_int
from ._payloads import _clone_data, _normalize_position
from ._relationships import _normalize_document_ref, _NormalizedDocumentRef


def _document_repr_fields(document: Any) -> str:
    fields = document.fields
    label = fields.get("display_label") or fields.get("title") or fields.get("name")
    preview_fields: list[str] = []
    # The preview printed first_name, last_name and name, so a traceback
    # or a log line that reprs a person document carried personal data the
    # caller never asked to print. Only operational fields are previewed.
    for key in ("title", "status", "queue_id", "alert_id"):
        value = fields.get(key)
        if value is None or value == label:
            continue
        preview_fields.append(f"{key}={value!r}")
        if len(preview_fields) == 3:
            break
    parts = [f"type={document.document_type!r}", f"id={document.document_id!r}"]
    if label:
        parts.append(f"label={label!r}")
    if preview_fields:
        parts.append(f"fields={{ {', '.join(preview_fields)} }}")
    return ", ".join(parts)


def _workflow_filter_eq(field_name: str, value: str) -> str:
    return filter_eq(field_name, value)


def _is_file_like_image_input(value: Any) -> bool:
    return hasattr(value, "read") and callable(value.read)


def _is_local_path_string(value: str) -> bool:
    try:
        return Path(value).expanduser().exists()
    except OSError:
        return False


def _is_url_like_image_source(value: str) -> bool:
    parsed = urlsplit(value)
    return parsed.scheme in {"http", "https", "data"}


def _is_document_image_location(value: str) -> bool:
    return "/documents/" in value and "/files/" in value and value.endswith("/content")


def _looks_like_local_image_path(value: str) -> bool:
    parsed = urlsplit(value)
    if parsed.scheme:
        return False
    if value.startswith("/documents/") or "/documents/" in value:
        return False
    suffix = Path(value).suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".tif", ".webp", ".svg"}:
        return True
    return "/" in value or "\\" in value or value.startswith(".")


def _sniff_image_bytes(value: bytes) -> tuple[str | None, str | None]:
    if value.startswith(b"\x89PNG\r\n\x1a\n"):
        return "insight-image.png", "image/png"
    if value.startswith(b"\xff\xd8\xff"):
        return "insight-image.jpg", "image/jpeg"
    if value.startswith((b"GIF87a", b"GIF89a")):
        return "insight-image.gif", "image/gif"
    if value.startswith(b"BM"):
        return "insight-image.bmp", "image/bmp"
    if value.startswith((b"II*\x00", b"MM\x00*")):
        return "insight-image.tiff", "image/tiff"
    if len(value) >= 12 and value[:4] == b"RIFF" and value[8:12] == b"WEBP":
        return "insight-image.webp", "image/webp"
    stripped = value.lstrip()
    if stripped.startswith(b"<svg") or (
        stripped.startswith(b"<?xml") and b"<svg" in stripped[:512]
    ):
        return "insight-image.svg", "image/svg+xml"
    return None, None


def _image_name_from_contents(contents: Any) -> str | None:
    if isinstance(contents, bytes | bytearray):
        inferred_name, _inferred_type = _sniff_image_bytes(bytes(contents))
        return inferred_name
    if isinstance(contents, os.PathLike):
        return Path(contents).name
    if isinstance(contents, str) and _is_local_path_string(contents):
        return Path(contents).name
    if isinstance(contents, Mapping):
        for key in ("imageName", "name", "title", "label", "alt"):
            value = contents.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        annotations = contents.get("annotations")
        if isinstance(annotations, Mapping):
            image_name = annotations.get("imageName")
            if isinstance(image_name, str) and image_name.strip():
                return image_name.strip()
    inferred_name = getattr(contents, "name", None)
    if isinstance(inferred_name, str) and inferred_name:
        return Path(inferred_name).name
    return None


def _is_map_cell_payload(cell: Mapping[str, Any]) -> bool:
    visualization_type = cell.get("visualizationType")
    return isinstance(visualization_type, str) and visualization_type == "Map"


def _autosave_disabled_message(*, owner_name: str, field_name: str, explicit_hint: str) -> str:
    return f"{field_name} is not autosavable on {owner_name}; use {explicit_hint}"


def _unknown_attribute_error(handle: object, name: str) -> AttributeError:
    """Build the ``AttributeError`` for an attribute a document handle does not have.

    Field values are not attributes, so the message points to ``fields`` and
    ``get_field()``, and says so outright when ``name`` is a field.
    """
    owner = type(handle).__name__
    message = f"{owner!r} object has no attribute {name!r}"
    if name.startswith("_"):
        return AttributeError(message, name=name, obj=handle)
    try:
        fields = cast("Mapping[str, object]", object.__getattribute__(handle, "fields"))
    except AttributeError:
        # A handle copied or unpickled before ``__init__`` ran has no runtime yet.
        fields = {}
    if name in fields:
        hint = f"; {name!r} is a field, read it with .fields[{name!r}] or .get_field({name!r})"
    else:
        hint = "; read document fields with .fields[...] or .get_field(...)"
    return AttributeError(message + hint, name=name, obj=handle)


@dataclass(frozen=True, slots=True)
class ChildImageCreateInput:
    """Input model for creating child images during child creation."""

    file: bytes | bytearray | str | os.PathLike[str] | BinaryIO
    name: str | None = None
    content_type: str | None = None
    category: str | None = None
    description: str | None = None
    display_order: int | None = None

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the input helper."""
        if isinstance(self.file, bytes | bytearray):
            file_value: Any = {"kind": "bytes", "size": len(self.file)}
        elif isinstance(self.file, os.PathLike):
            file_value = os.fspath(self.file)
        elif isinstance(self.file, str):
            file_value = self.file
        else:
            inferred_name = getattr(self.file, "name", None)
            file_value = {
                "kind": "file_like",
                "name": inferred_name if isinstance(inferred_name, str) else None,
            }
        return {
            "file": file_value,
            "name": self.name,
            "content_type": self.content_type,
            "category": self.category,
            "description": self.description,
            "display_order": self.display_order,
        }

    def raw_dict(self) -> JsonObject:
        """Return the UI-style file-operation body template before upload enrichment."""
        payload: dict[str, Any] = {}
        if self.content_type is not None:
            payload["type"] = self.content_type
        if self.name is not None:
            payload["name"] = self.name
        if self.category is not None:
            payload["category"] = self.category
        if self.description is not None:
            payload["description"] = self.description
        if self.display_order is not None:
            payload["displayOrder"] = self.display_order
        return cast(JsonObject, _clone_data(payload))


def _validate_update_keys(
    changes: Mapping[str, Any],
    *,
    allowed_keys: frozenset[str] | set[str],
    context: str,
) -> None:
    unsupported = sorted(key for key in changes if key not in allowed_keys)
    if unsupported:
        names = ", ".join(repr(name) for name in unsupported)
        raise DocumentRuntimeError(f"Unsupported {context} fields: {names}")


def _sheet_allowed_update_keys(payload: Mapping[str, Any]) -> set[str]:
    return set(payload) | {
        "id",
        "name",
        "title",
        "type",
        "tabOrder",
        "tab_order",
        "uxState",
        "ux_state",
        "theme",
        "layout",
        "jsonLayout",
        "json_layout",
        "cells",
        "version",
    }


def _cell_allowed_update_keys(payload: Mapping[str, Any]) -> set[str]:
    return set(payload) | {
        "id",
        "type",
        "contents",
        "image",
        "annotations",
        "row",
        "position",
        "height",
        "width",
        "version",
        "lastModified",
        "last_modified",
        "documents",
        "filterModel",
        "filter_model",
        "resultsPerPage",
        "results_per_page",
        "visualizationType",
        "visualization_type",
        "visualizationOptions",
        "visualization_options",
        "result",
        "networkData",
        "network_data",
        "zoomLevel",
        "zoom_level",
        "timelineViewRange",
        "timeline_view_range",
        "tileProvider",
        "tile_provider",
    }


_WORKSPACE_NODE_ALLOWED_UPDATE_KEYS = frozenset({
    "id",
    "entityTypeName",
    "type",
    "documentId",
    "userDefinedLabel",
    "x",
    "y",
    "position",
    "userXY",
    "nodeShape",
    "borderColor",
    "borderWidth",
    "color",
    "scale",
    "icon",
    "image",
    "size",
    "selected",
    "new",
    "userAdded",
})


def _normalize_workspace_node_changes(changes: Mapping[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for name, value in changes.items():
        if name == "position":
            position = _normalize_position(value)
            if isinstance(position, dict):
                x = position.get("x")
                y = position.get("y")
                if x is not None:
                    normalized["x"] = x
                if y is not None:
                    normalized["y"] = y
                normalized["userXY"] = True
                continue
            normalized[name] = position
            continue
        if name == "label":
            normalized["userDefinedLabel"] = value
            continue
        if name in {"node_shape", "shape"}:
            normalized["nodeShape"] = value
            continue
        if name == "border_color":
            normalized["borderColor"] = value
            continue
        if name == "border_width":
            normalized["borderWidth"] = value
            continue
        normalized[name] = value
    _validate_update_keys(
        normalized,
        allowed_keys=_WORKSPACE_NODE_ALLOWED_UPDATE_KEYS,
        context="workspace node",
    )
    return normalized


_WORKSPACE_RELATIONSHIP_ALLOWED_UPDATE_KEYS = frozenset({
    "id",
    "label",
    "sourceId",
    "targetId",
    "color",
    "dashType",
    "width",
    "defaultArrowType",
    "visible",
    "isCustom",
    "userAdded",
    "new",
})


def _normalize_workspace_relationship_changes(changes: Mapping[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for name, value in changes.items():
        if name == "source":
            normalized["sourceId"] = value
            continue
        if name == "target":
            normalized["targetId"] = value
            continue
        if name == "dash_type":
            normalized["dashType"] = value
            continue
        if name == "default_arrow_type":
            normalized["defaultArrowType"] = value
            continue
        if name == "is_custom":
            normalized["isCustom"] = value
            continue
        normalized[name] = value
    _validate_update_keys(
        normalized,
        allowed_keys=_WORKSPACE_RELATIONSHIP_ALLOWED_UPDATE_KEYS,
        context="workspace relationship",
    )
    return normalized


def _sheet_copy_plan(
    runtime: DocumentRuntime,
    source: object,
    *,
    sheet_ids: Sequence[int],
    noun: str,
) -> tuple[_NormalizedDocumentRef, list[int]]:
    ids: list[int] = []
    for index, sheet_id in enumerate(sheet_ids):
        if isinstance(sheet_id, bool) or not isinstance(sheet_id, int):
            raise DocumentRuntimeError(
                f"{noun}_ids[{index}] must be an integer sheet id, got {sheet_id!r}"
            )
        if sheet_id not in ids:
            ids.append(sheet_id)
    if not ids:
        raise DocumentRuntimeError(f"Pass at least one {noun} id to copy")
    ref = _normalize_document_ref(source)
    if (ref.document_type, ref.document_id) == (runtime.document_type, runtime.document_id):
        raise DocumentRuntimeError(
            f"Cannot copy {noun}s from {ref.document_type}/{ref.document_id} onto itself"
        )
    return ref, ids


def _require_source_sheets(
    available: Sequence[Sheet],
    ids: Sequence[int],
    *,
    ref: _NormalizedDocumentRef,
    noun: str,
) -> None:
    present = {raw_int(sheet, "id") for sheet in available}
    missing = [sheet_id for sheet_id in ids if sheet_id not in present]
    if missing:
        raise DocumentRuntimeError(
            f"{noun} ids {missing} are not {noun}s of {ref.document_type}/{ref.document_id}",
            remediation=f"List the source document's {noun}s and pass ids from that list.",
        )


def _new_sheets(
    before: set[int | None],
    after: Sequence[Sheet],
    *,
    sources: Sequence[Sheet],
    noun: str,
) -> list[Sheet]:
    created = [sheet for sheet in after if raw_int(sheet, "id") not in before]
    # Every sheet that appeared between the two reads was returned, so a
    # sheet a colleague added in the same window came back as one of the copies.
    # The copy endpoint returns the whole document, not the new ids, so when the
    # count is off the copies are told apart by the source sheets' names.
    if len(created) != len(sources):
        names = {raw_get(sheet, "name") for sheet in sources}
        matching = [sheet for sheet in created if raw_get(sheet, "name") in names]
        if len(matching) != len(sources):
            raise DocumentRuntimeError(
                f"The {noun}s were copied, but {len(created)} new {noun}s appeared for "
                f"{len(sources)} copied (another writer added one), so the SDK cannot tell "
                "which are the copies. Do not copy them again; list the sheets instead."
            )
        created = matching
    return sorted(created, key=lambda sheet: raw_int(sheet, "tab_order", default=0))


def _source_sheets(available: Sequence[Sheet], ids: Sequence[int]) -> list[Sheet]:
    wanted = set(ids)
    return [sheet for sheet in available if raw_int(sheet, "id") in wanted]


def _copy_sheets_from(
    runtime: DocumentRuntime,
    source: object,
    *,
    sheet_ids: Sequence[int],
    sheet_type: str,
    noun: str,
) -> list[Sheet]:
    """Copy sheets of one type from ``source`` onto the runtime's document.

    Returns the sheets that did not exist before the copy, ordered by tab.
    """
    ref, ids = _sheet_copy_plan(runtime, source, sheet_ids=sheet_ids, noun=noun)
    available = runtime.list_sheets_for(
        document_type=ref.document_type, document_id=ref.document_id, sheet_type=sheet_type
    )
    _require_source_sheets(available, ids, ref=ref, noun=noun)
    before = {raw_int(sheet, "id") for sheet in runtime.list_sheets(sheet_type=sheet_type)}
    runtime.copy_sheets(source_type=ref.document_type, source_id=ref.document_id, sheet_ids=ids)
    return _new_sheets(
        before,
        runtime.list_sheets(sheet_type=sheet_type),
        sources=_source_sheets(available, ids),
        noun=noun,
    )


async def _copy_sheets_from_async(
    runtime: DocumentRuntime,
    source: object,
    *,
    sheet_ids: Sequence[int],
    sheet_type: str,
    noun: str,
) -> list[Sheet]:
    """Async twin of :func:`_copy_sheets_from`."""
    ref, ids = _sheet_copy_plan(runtime, source, sheet_ids=sheet_ids, noun=noun)
    available = await runtime.list_sheets_for_async(
        document_type=ref.document_type, document_id=ref.document_id, sheet_type=sheet_type
    )
    _require_source_sheets(available, ids, ref=ref, noun=noun)
    before = {
        raw_int(sheet, "id") for sheet in await runtime.list_sheets_async(sheet_type=sheet_type)
    }
    await runtime.copy_sheets_async(
        source_type=ref.document_type, source_id=ref.document_id, sheet_ids=ids
    )
    return _new_sheets(
        before,
        await runtime.list_sheets_async(sheet_type=sheet_type),
        sources=_source_sheets(available, ids),
        noun=noun,
    )


__all__ = [
    "_copy_sheets_from",
    "_copy_sheets_from_async",
    "_document_repr_fields",
    "_image_name_from_contents",
    "_is_document_image_location",
    "_is_file_like_image_input",
    "_is_local_path_string",
    "_is_url_like_image_source",
    "_looks_like_local_image_path",
    "_sniff_image_bytes",
    "_workflow_filter_eq",
]

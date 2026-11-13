# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Typed models for insight sheets and their cells.

Pydantic models mirroring the Visual Investigator insight (notesheet) payloads:
the sheet itself, its typed cells (text, image, and the static visualization
cells for table, summary, map, timeline, network, and text-analytics), and the
per-cell result payloads returned when a live visualization is rendered.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Literal, TypeAlias, cast

from pydantic import Field, field_validator
from pydantic import ValidationError as PydanticValidationError

from .._entity_metadata import EntityFieldInfo, entity_type_fields
from .._typing import JsonObject
from ..entities.base import BaseVIEntity
from ..errors import InsightInputError


def _normalize_cell_type(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().upper()
    return {
        "TEXT": "TEXT",
        "IMAGE": "IMAGE",
        "STATIC": "STATIC",
        "LIVE": "LIVE",
    }.get(normalized, value)


def _normalize_visualization_type(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().upper()
    return {
        "TABLE": "Table",
        "SUMMARY": "Summary",
        "MAP": "Map",
        "TIMELINE": "Timeline",
        "NETWORK": "Network",
        "TEXTANALYTICS": "TextAnalytics",
        "TEXT_ANALYTICS": "TextAnalytics",
    }.get(normalized, value)


class CellDocumentRef(BaseVIEntity):
    """Reference to a document backing an insight cell's visualization query."""

    type: str
    id: str
    unique_id: str | None = Field(default=None, alias="uniqueId")


class FilterModel(BaseVIEntity):
    """Facet filter applied to a visualization cell's document query."""

    all_facets: list[Any] = Field(default_factory=list, alias="allFacets")
    object_types: dict[str, Any] = Field(default_factory=dict, alias="objectTypes")


class VisualizationOptions(BaseVIEntity):
    """Free-form rendering options for a visualization cell (schema varies by type)."""

    pass


class TableHitType(BaseVIEntity):
    """Per-object-type hit tally within a table cell's hit summary."""

    hit_count: int | None = Field(default=None, alias="hitCount")
    selected: bool | None = None
    type: str | None = None
    type_label: str | None = Field(default=None, alias="typeLabel")


class TableHits(BaseVIEntity):
    """Aggregate hit counts for a table cell, broken down per object type."""

    hit_count: int | None = Field(default=None, alias="hitCount")
    hits_per_type: list[TableHitType] = Field(default_factory=list, alias="hitsPerType")
    type: str | None = None


class TableColumnHeading(BaseVIEntity):
    """Column heading in a rendered insight table grid."""

    field: str | None = None
    label: str | None = None
    type: str | None = None


# A classmethod named ``field`` used to be monkeypatched over the data
# field ``field`` of TableColumn and SummaryFieldSpec behind ``not
# TYPE_CHECKING``, so it worked at runtime, failed type checking and was never
# documented. ``field_spec``, ``text`` and ``integer`` are the constructors.
class TableColumn(BaseVIEntity):
    """Column specification for insight table cells."""

    field: str
    label: str | None = None
    type: str | None = None

    @classmethod
    def field_spec(
        cls,
        field: str,
        *,
        label: str | None = None,
        type: str | None = None,
    ) -> TableColumn:
        """Build a column spec from an explicit field/label/type triple.

        Args:
            field: VI field name displayed by the column.
            label: Optional display label override.
            type: Optional visualization-specific column type.

        Returns:
            A table-column specification.
        """
        return cls(field=field, label=label, type=type)

    @classmethod
    def text(cls, field: str, *, label: str | None = None) -> TableColumn:
        """Build a text column spec for one field.

        Args:
            field: VI field name displayed by the column.
            label: Optional display label override.

        Returns:
            A text table-column specification.
        """
        return cls(field=field, label=label, type="text")

    @classmethod
    def integer(cls, field: str, *, label: str | None = None) -> TableColumn:
        """Build an integer column spec for one field.

        Args:
            field: VI field name displayed by the column.
            label: Optional display label override.

        Returns:
            An integer table-column specification.
        """
        return cls(field=field, label=label, type="integer")


class SummaryFieldSpec(BaseVIEntity):
    """Field specification for insight summary cells."""

    field_name: str
    label: str | None = None
    type: str | None = None

    @classmethod
    def field_spec(
        cls,
        field_name: str,
        *,
        label: str | None = None,
        type: str | None = None,
    ) -> SummaryFieldSpec:
        """Build a summary field spec from an explicit field/label/type triple.

        Args:
            field_name: VI field name summarized by the cell.
            label: Optional display label override.
            type: Optional visualization-specific field type.

        Returns:
            A summary-field specification.
        """
        return cls(field_name=field_name, label=label, type=type)

    @classmethod
    def text(cls, field_name: str, *, label: str | None = None) -> SummaryFieldSpec:
        """Build a text summary-field spec.

        Args:
            field_name: VI field name summarized by the cell.
            label: Optional display label override.

        Returns:
            A text summary-field specification.
        """
        return cls(field_name=field_name, label=label, type="text")

    @classmethod
    def integer(cls, field_name: str, *, label: str | None = None) -> SummaryFieldSpec:
        """Build an integer summary-field spec.

        Args:
            field_name: VI field name summarized by the cell.
            label: Optional display label override.

        Returns:
            An integer summary-field specification.
        """
        return cls(field_name=field_name, label=label, type="integer")


class TimelineEventSpec(BaseVIEntity):
    """Event specification for insight timeline cells."""

    timestamp_field: str
    label: str | None = None
    event_label: str | None = Field(default=None, alias="eventLabel")
    description_field: str | None = None
    type: str | None = None

    @classmethod
    def field(
        cls,
        timestamp_field: str,
        *,
        label: str | None = None,
        event_label: str | None = None,
        description_field: str | None = None,
        type: str | None = None,
    ) -> TimelineEventSpec:
        """Build one timeline event spec from timestamp and optional description fields.

        Args:
            timestamp_field: VI timestamp field used for the event.
            label: Optional display label override.
            event_label: Optional rendered event label.
            description_field: Optional VI field used as the event description.
            type: Optional visualization-specific event type.

        Returns:
            A timeline-event specification.
        """
        return cls(
            timestamp_field=timestamp_field,
            label=label,
            eventLabel=event_label,
            description_field=description_field,
            type=type,
        )


class NetworkLinkSpec(BaseVIEntity):
    """Relationship/link specification for insight network cells."""

    source: str
    target: str
    id: str | None = None
    label: str | None = None
    subtype: str | None = None
    type: str | None = None
    width: int | float | None = None
    style: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def between(
        cls,
        source: str,
        target: str,
        *,
        id: str | None = None,
        label: str | None = None,
        subtype: str | None = None,
        type: str | None = None,
        width: int | float | None = None,
        style: Mapping[str, Any] | None = None,
    ) -> NetworkLinkSpec:
        """Build one network-link specification between two node ids.

        Args:
            source: Source node identifier.
            target: Target node identifier.
            id: Optional explicit relationship identifier.
            label: Optional display label.
            subtype: Optional relationship subtype.
            type: Optional relationship type.
            width: Optional rendered line width.
            style: Optional raw style payload.

        Returns:
            A network-link specification.
        """
        return cls(
            source=source,
            target=target,
            id=id,
            label=label,
            subtype=subtype,
            type=type,
            width=width,
            style=dict(style or {}),
        )


class TableRow(BaseVIEntity):
    """One row of a rendered insight table grid."""

    id: str | None = None
    selected: bool | None = None
    summary_type: str | None = Field(default=None, alias="summaryType")
    type_label: str | None = Field(default=None, alias="typeLabel")


class TableGrid(BaseVIEntity):
    """Rendered table grid -- column headings plus row data -- for a table cell."""

    column_headings: list[TableColumnHeading] = Field(default_factory=list, alias="columnHeadings")
    data: list[TableRow] = Field(default_factory=list)
    hit_count: int | None = Field(default=None, alias="hitCount")
    limit: int | None = None
    start: int | None = None
    type: str | None = None


class TableResult(BaseVIEntity):
    """Result payload for a table cell: hit summary plus the rendered grid."""

    hits: TableHits | None = None
    table: TableGrid | None = None


class TableVisualizationResult(BaseVIEntity):
    """Wrapper holding a table cell's rendered table results."""

    table_results: TableResult | None = Field(default=None, alias="tableResults")


_INSIGHT_BUILTIN_LABELS = {
    "type": "Type",
    "label": "Label",
    "id": "ID",
    "_type": "Object Type",
    "_label": "Label",
    "_attachments_count": "Number of Attachments",
}

_INSIGHT_BUILTIN_TYPES = {
    "type": "text",
    "label": "text",
    "id": "text",
    "_type": "text",
    "_label": "text",
    "_attachments_count": "integer",
}

_TABLE_MIXED_TYPE_COLUMNS = (
    TableColumn(field="type", label="Type", type="text"),
    TableColumn(field="label", label="Label", type="text"),
    TableColumn(field="id", label="ID", type="text"),
)


@dataclass(slots=True)
class _NormalizedInsightDocument:
    document_type: str | None
    document_id: str | None
    label: str | None
    fields: dict[str, Any]
    attachments_count: int | None
    type_label: str | None
    field_infos: dict[str, EntityFieldInfo]


def _titleize_identifier(value: str) -> str:
    return value.replace(".", " ").replace("_", " ").strip().title()


def _table_heading_type_from_data_type(data_type: str | None) -> str | None:
    if data_type is None:
        return None
    normalized = data_type.upper()
    if normalized in {"STRING", "JSON", "REFERENCE_DATA"}:
        return "text"
    if normalized in {"INTEGER", "LONG", "SMALLINT"}:
        return "integer"
    if normalized in {"FLOAT", "DOUBLE", "NUMERIC"}:
        return "numeric"
    if normalized == "BOOLEAN":
        return "boolean"
    if normalized in {"DATE", "TIMESTAMP", "TIMESTAMP_WITH_TIME_ZONE"}:
        return "datetime"
    return None


def _table_column_input(
    value: str | tuple[str, str] | TableColumn,
) -> TableColumn:
    if isinstance(value, TableColumn):
        return value
    if isinstance(value, tuple):
        # A 3-tuple failed with "too many values to unpack".
        if len(value) != 2:
            raise InsightInputError(
                f"A column tuple is (field, label); got a tuple of {len(value)}"
            )
        field_name, label = value
        return TableColumn(field=field_name, label=label)
    return TableColumn(field=value)


def _mapping_document_fields(payload: Mapping[str, Any]) -> dict[str, Any]:
    for key in ("fields", "fieldValues", "field_values"):
        value = payload.get(key)
        if isinstance(value, Mapping):
            return dict(value)
        additional_properties = getattr(value, "additional_properties", None)
        if isinstance(additional_properties, Mapping):
            return dict(additional_properties)
    return {}


def _mapping_document_type(payload: Mapping[str, Any]) -> str | None:
    for key in ("document_type", "type", "objectTypeName", "object_type_name"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _mapping_document_id(payload: Mapping[str, Any]) -> str | None:
    for key in ("document_id", "id"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _mapping_document_label(payload: Mapping[str, Any], *, fields: Mapping[str, Any]) -> str | None:
    for key in ("display_label", "displayLabel", "title", "label", "name"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    for key in ("title", "label", "name", "displayLabel", "actionable_entity_nm", "entity_nm"):
        value = fields.get(key)
        if isinstance(value, str) and value:
            return value
    return None


@dataclass(slots=True)
class _HandleTypeMetadata:
    """What one entity-type read contributes to every document of that type."""

    type_label: str | None
    field_infos: dict[str, EntityFieldInfo]


# Entity-type metadata read while one builder call runs, keyed by document type.
_HandleTypeMetadataCache: TypeAlias = dict[str, _HandleTypeMetadata]


def _handle_type_metadata(
    document: Any,
    *,
    document_type: str | None,
    cache: _HandleTypeMetadataCache,
) -> _HandleTypeMetadata | None:
    runtime = getattr(document, "_runtime", None)
    if runtime is None or not hasattr(runtime, "entity_type"):
        return None
    # Every bound document cost two entity-type reads, so a table of N
    # documents of one type sent 2N synchronous GETs while the guide said the
    # builders do no I/O. The type is read once per builder call and document
    # type; the runtime itself caches nothing but the MANAGED/SOURCE mode.
    key = document_type if isinstance(document_type, str) else f"<runtime {id(runtime)}>"
    cached = cache.get(key)
    if cached is not None:
        return cached
    entity_type = runtime.entity_type()
    label = getattr(entity_type, "label", None) if entity_type is not None else None
    metadata = _HandleTypeMetadata(
        type_label=label if isinstance(label, str) and label else None,
        field_infos=(
            entity_type_fields(entity_type, writable_only=False) if entity_type is not None else {}
        ),
    )
    cache[key] = metadata
    return metadata


def _normalize_insight_documents(documents: Iterable[Any]) -> list[_NormalizedInsightDocument]:
    cache: _HandleTypeMetadataCache = {}
    return [_normalize_insight_document(document, cache=cache) for document in documents]


def _normalize_insight_document(
    document: Any, *, cache: _HandleTypeMetadataCache | None = None
) -> _NormalizedInsightDocument:
    if (
        hasattr(document, "document_type")
        and hasattr(document, "document_id")
        and hasattr(document, "fields")
    ):
        document_type = cast(str | None, getattr(document, "document_type", None))
        fields = dict(cast(Mapping[str, Any], getattr(document, "fields", {})))
        label = None
        for key in ("label", "display_label", "title", "name"):
            value = getattr(document, key, None)
            if isinstance(value, str) and value.strip():
                label = value.strip()
                break
        if label is None:
            label = _mapping_document_label({}, fields=fields)
        attachments_count = None
        raw_snapshot = getattr(document, "raw", None)
        if raw_snapshot is not None:
            raw_attachments_count = getattr(raw_snapshot, "attachments_count", None)
            if isinstance(raw_attachments_count, int):
                attachments_count = raw_attachments_count
        metadata = _handle_type_metadata(
            document, document_type=document_type, cache={} if cache is None else cache
        )
        type_label = metadata.type_label if metadata is not None else None
        if type_label is None and document_type is not None:
            type_label = _titleize_identifier(document_type)
        return _NormalizedInsightDocument(
            document_type=document_type,
            document_id=cast(str | None, getattr(document, "document_id", None)),
            label=label,
            fields=fields,
            attachments_count=attachments_count,
            type_label=type_label,
            field_infos=dict(metadata.field_infos) if metadata is not None else {},
        )

    if isinstance(document, Mapping):
        fields = _mapping_document_fields(document)
        document_type = _mapping_document_type(document)
        return _NormalizedInsightDocument(
            document_type=document_type,
            document_id=_mapping_document_id(document),
            label=_mapping_document_label(document, fields=fields),
            fields=fields,
            attachments_count=cast(int | None, document.get("attachmentsCount")),
            type_label=_titleize_identifier(document_type) if document_type else None,
            field_infos={},
        )

    # Builder input errors were bare ValueError/TypeError, so neither
    # ``except SVIError`` nor ``except ValidationError`` caught them.
    raise InsightInputError(
        "documents must contain handwritten Document handles or mapping payloads"
    )


def _insight_field_info(
    field_name: str,
    *,
    field_infos: Mapping[str, EntityFieldInfo],
) -> EntityFieldInfo | None:
    info = field_infos.get(field_name)
    if info is not None:
        return info
    if "." in field_name:
        return field_infos.get(field_name.split(".", 1)[0])
    return None


def _insight_field_label(
    field_name: str,
    *,
    explicit_label: str | None,
    field_infos: Mapping[str, EntityFieldInfo],
) -> str:
    if explicit_label:
        return explicit_label
    builtin_label = _INSIGHT_BUILTIN_LABELS.get(field_name)
    if builtin_label is not None:
        return builtin_label
    field_info = _insight_field_info(field_name, field_infos=field_infos)
    if field_info is not None and field_info.label:
        return field_info.label
    return _titleize_identifier(field_name)


def _insight_field_type(
    field_name: str,
    *,
    explicit_type: str | None,
    field_infos: Mapping[str, EntityFieldInfo],
) -> str | None:
    if explicit_type is not None:
        return explicit_type
    builtin_type = _INSIGHT_BUILTIN_TYPES.get(field_name)
    if builtin_type is not None:
        return builtin_type
    field_info = _insight_field_info(field_name, field_infos=field_infos)
    if field_info is None:
        return None
    return _table_heading_type_from_data_type(field_info.data_type)


def _insight_field_datahub_type(
    field_name: str,
    *,
    field_infos: Mapping[str, EntityFieldInfo],
) -> str | None:
    builtin_type = _INSIGHT_BUILTIN_TYPES.get(field_name)
    if builtin_type is not None:
        return {
            "text": "STRING",
            "integer": "INTEGER",
            "numeric": "DOUBLE",
            "boolean": "BOOLEAN",
            "datetime": "TIMESTAMP",
        }.get(builtin_type)
    field_info = _insight_field_info(field_name, field_infos=field_infos)
    if field_info is None:
        return None
    return field_info.data_type


def _insight_field_value(fields: Mapping[str, Any], field_name: str) -> Any:
    if field_name in fields:
        return fields[field_name]
    if "." not in field_name:
        return None
    current: Any = fields
    for part in field_name.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _insight_row_value(document: _NormalizedInsightDocument, field_name: str) -> Any:
    if field_name in {"type", "_type"}:
        return document.document_type
    if field_name in {"label", "_label"}:
        return document.label
    if field_name == "id":
        return document.document_id
    if field_name == "_attachments_count":
        return document.attachments_count
    return _insight_field_value(document.fields, field_name)


def _insight_hits(documents: list[_NormalizedInsightDocument]) -> TableHits:
    counts: dict[str, tuple[int, str | None]] = {}
    for document in documents:
        if not isinstance(document.document_type, str):
            continue
        count, type_label = counts.get(document.document_type, (0, document.type_label))
        counts[document.document_type] = (count + 1, type_label or document.type_label)
    return TableHits(
        hitCount=len(documents),
        hitsPerType=[
            TableHitType(hitCount=count, selected=False, type=type_name, typeLabel=type_label)
            for type_name, (count, type_label) in counts.items()
        ],
        type="hits",
    )


def _table_result_from_documents(
    *,
    documents: list[_NormalizedInsightDocument],
    columns: list[TableColumn],
) -> TableVisualizationResult:
    rows: list[TableRow] = []
    for document in documents:
        row_payload: dict[str, Any] = {
            "id": document.document_id,
            "selected": False,
            "summaryType": "object",
            "typeLabel": document.type_label,
        }
        for column in columns:
            row_payload[column.field] = _insight_row_value(document, column.field)
        rows.append(TableRow.model_validate(row_payload))
    return TableVisualizationResult(
        tableResults=TableResult(
            hits=_insight_hits(documents),
            table=TableGrid(
                columnHeadings=[
                    TableColumnHeading(field=column.field, label=column.label, type=column.type)
                    for column in columns
                ],
                data=rows,
                hitCount=len(rows),
                limit=len(rows),
                start=1,
                type="table",
            ),
        )
    )


def _summary_field_input(
    value: str | tuple[str, str] | SummaryFieldSpec,
) -> SummaryFieldSpec:
    if isinstance(value, SummaryFieldSpec):
        return value
    if isinstance(value, tuple):
        if len(value) != 2:
            raise InsightInputError(
                f"A summary field tuple is (field_name, label); got a tuple of {len(value)}"
            )
        field_name, label = value
        return SummaryFieldSpec(field_name=field_name, label=label)
    return SummaryFieldSpec(field_name=value)


def _timeline_event_input(
    value: str | tuple[str, str] | TimelineEventSpec,
) -> TimelineEventSpec:
    if isinstance(value, TimelineEventSpec):
        return value
    if isinstance(value, tuple):
        if len(value) != 2:
            raise InsightInputError(
                f"A timeline event tuple is (timestamp_field, label); got a tuple of {len(value)}"
            )
        timestamp_field, label = value
        return TimelineEventSpec(timestamp_field=timestamp_field, label=label)
    return TimelineEventSpec(timestamp_field=value)


def _network_link_input(
    value: tuple[str, str] | NetworkLinkSpec | Mapping[str, Any],
) -> NetworkLinkSpec:
    if isinstance(value, NetworkLinkSpec):
        return value
    if isinstance(value, tuple):
        if len(value) != 2:
            raise InsightInputError(
                f"A network link tuple is (source, target); got a tuple of {len(value)}"
            )
        source, target = value
        return NetworkLinkSpec(source=source, target=target)
    return NetworkLinkSpec.model_validate(value)


def _summary_result_from_documents(
    *,
    documents: list[_NormalizedInsightDocument],
    fields: list[SummaryFieldSpec],
) -> SummaryVisualizationResult:
    entries: list[SummaryEntry] = []
    for document in documents:
        entry_fields = [
            SummaryField(
                fieldName=field.field_name,
                formattedValue=_insight_row_value(document, field.field_name),
                name=field.label,
                type=field.type,
                value=_insight_row_value(document, field.field_name),
                datahubType=_insight_field_datahub_type(
                    field.field_name,
                    field_infos=document.field_infos,
                ),
            )
            for field in fields
        ]
        entries.append(
            SummaryEntry(
                attachmentsCount=document.attachments_count,
                fields=entry_fields,
                highlighting={},
                id=document.document_id,
                label=document.label,
                selected=False,
                summaryType="object",
                type=document.document_type,
                typeLabel=document.type_label,
            )
        )

    return SummaryVisualizationResult(
        summary=SummaryResult(
            hitCount=len(entries),
            limit=len(entries),
            results=entries,
            start=1,
            type="summary",
        )
    )


def _coerce_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    number: float | None = None
    if isinstance(value, int | float):
        number = float(value)
    elif isinstance(value, str) and value.strip():
        try:
            number = float(value.strip())
        except ValueError:
            return None
    # "NaN", "Infinity" and "1e999" parsed as coordinates, and the map
    # payload then failed JSON encoding with a raw ValueError before sending.
    # A non-finite value is skipped like any other unreadable one.
    if number is None or not math.isfinite(number):
        return None
    return number


def _coerce_timestamp_string(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        # A numeric timestamp was skipped, and the builder then failed
        # with "requires at least one non-null timestamp value" for a value
        # that was not null. Data Hub stores timestamps as epoch milliseconds.
        if not math.isfinite(value):
            return None
        return (
            datetime.fromtimestamp(value / 1000, tz=timezone.utc).isoformat().replace("+00:00", "Z")
        )
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return None


def _timestamp_sort_value(value: str) -> tuple[int, datetime | str]:
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return (1, value)
    # A date-only or offset-less value parsed as a naive datetime, and
    # sorting it against an aware one raised TypeError. VI timestamps are UTC,
    # so a naive value sorts as UTC; only the sort key changes.
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return (0, parsed)


def _map_initial_view_input(
    value: MapInitialView | BaseVIEntity | Mapping[str, Any] | Sequence[Sequence[float]] | None,
) -> MapInitialView | None:
    if value is None:
        return None
    if isinstance(value, MapInitialView):
        return value
    if isinstance(value, BaseVIEntity):
        return MapInitialView.model_validate(value.to_vi_dict())
    if isinstance(value, Mapping):
        return MapInitialView.model_validate(value)
    return MapInitialView(
        viewCoordinates=[[float(coordinate) for coordinate in pair] for pair in value]
    )


def _map_result_from_documents(
    *,
    documents: list[_NormalizedInsightDocument],
    latitude_field: str,
    longitude_field: str,
    label_field: str,
    tile_provider: str,
    initial_view: MapInitialView
    | BaseVIEntity
    | Mapping[str, Any]
    | Sequence[Sequence[float]]
    | None,
    zoom: int | float | None,
) -> MapVisualizationResult:
    features: list[MapFeature] = []
    points: list[tuple[float, float]] = []
    resolved_zoom = zoom

    for index, document in enumerate(documents):
        latitude = _coerce_float(_insight_row_value(document, latitude_field))
        longitude = _coerce_float(_insight_row_value(document, longitude_field))
        if latitude is None or longitude is None:
            continue
        # Latitude 999 / longitude -999 became a feature. A value
        # outside the WGS 84 range is skipped like an unreadable one.
        if abs(latitude) > 90 or abs(longitude) > 180:
            continue
        points.append((latitude, longitude))
        event_uuid = (
            f"{document.document_type or 'document'}#{document.document_id or index}#{index}"
        )
        label = _insight_row_value(document, label_field)
        features.append(
            MapFeature(
                geometry=MapGeometry(type="Point", coordinates=[longitude, latitude]),
                properties=MapFeatureProperties.model_validate({
                    "eventCount": 1,
                    "events": [
                        {
                            "objectId": document.document_id,
                            "objectType": document.document_type,
                            "selected": False,
                            "uuid": event_uuid,
                        }
                    ],
                    "selectedEventCount": 0,
                    "label": label,
                }),
                type="Feature",
                uuid=event_uuid,
            )
        )

    if not features:
        raise InsightInputError(
            "map_from_documents requires at least one document with valid coordinates"
        )

    resolved_initial_view = _map_initial_view_input(initial_view)
    if resolved_initial_view is None:
        if len(points) == 1:
            latitude, longitude = points[0]
            lat_padding = 0.0015
            lon_padding = 0.0042
            resolved_initial_view = MapInitialView(
                viewCoordinates=[
                    [latitude + lat_padding, longitude - lon_padding],
                    [latitude - lat_padding, longitude + lon_padding],
                ]
            )
            if resolved_zoom is None:
                resolved_zoom = 18
        else:
            latitudes = [latitude for latitude, _longitude in points]
            longitudes = [longitude for _latitude, longitude in points]
            resolved_initial_view = MapInitialView(
                viewCoordinates=[
                    [max(latitudes), min(longitudes)],
                    [min(latitudes), max(longitudes)],
                ]
            )

    return MapVisualizationResult(
        initialView=resolved_initial_view,
        mapResults=MapResult(
            approxGlobalFeatureCount=len(features),
            eventCount=len(features),
            featureCount=len(features),
            features=FeatureCollection(type="FeatureCollection", features=features),
            hitCount=len(features),
            serviceMode="global",
            type="map",
            view=[],
        ),
        tileProvider=tile_provider,
        zoom=resolved_zoom,
    )


def _timeline_result_from_documents(
    *,
    documents: list[_NormalizedInsightDocument],
    events: list[TimelineEventSpec],
    interval: str | None = None,
    interval_count: int | None = None,
    minimum_cluster_size: int | None = None,
    order: TimelineOrder | BaseVIEntity | Mapping[str, Any] | None = None,
    padding_factor: int | float | None = None,
) -> TimelineVisualizationResult:
    entries: list[TimelineEntry] = []
    swim_lanes: list[TimelineSwimLane] = []
    timestamps: list[str] = []

    for document in documents:
        group_identifier = document.document_id or document.label or "item"
        group = f"{document.document_type or 'document'}#{group_identifier}"
        document_entries: list[TimelineEntry] = []
        for event_index, event in enumerate(events):
            timestamp = _coerce_timestamp_string(
                _insight_row_value(document, event.timestamp_field)
            )
            if timestamp is None:
                continue
            timestamps.append(timestamp)
            event_description = (
                _insight_row_value(document, event.description_field)
                if event.description_field is not None
                else None
            )
            document_entries.append(
                TimelineEntry(
                    endTimestamp=timestamp,
                    entryType=event.type or "object",
                    eventCategory=_insight_field_label(
                        event.timestamp_field,
                        explicit_label=event.label,
                        field_infos=document.field_infos,
                    ),
                    eventDescription=(
                        None if event_description is None else str(event_description)
                    ),
                    eventId=f"{group}#{event_index}#{event.timestamp_field}",
                    eventLabel=(
                        event.event_label
                        or _insight_field_label(
                            event.timestamp_field,
                            explicit_label=event.label,
                            field_infos=document.field_infos,
                        )
                    ),
                    group=group,
                    startTimestamp=timestamp,
                )
            )

        if not document_entries:
            continue

        entries.extend(document_entries)
        swim_lanes.append(
            TimelineSwimLane(
                attachmentsCount=document.attachments_count,
                id=group,
                label=document.label,
                objectId=document.document_id,
                objectType=document.document_type,
                objectTypeLabel=document.type_label,
                selected=False,
            )
        )

    if not entries:
        raise InsightInputError(
            "timeline_from_documents requires at least one non-null timestamp value"
        )

    sorted_timestamps = sorted(timestamps, key=_timestamp_sort_value)
    start_timestamp = sorted_timestamps[0]
    end_timestamp = sorted_timestamps[-1]

    return TimelineVisualizationResult(
        timelineResults=TimelineResult(
            eventCount=len(entries),
            globalMaxTime=end_timestamp,
            globalMinTime=start_timestamp,
            hitCount=len(swim_lanes),
            interval=interval,
            intervalCount=interval_count,
            limit=len(entries),
            maxTime=end_timestamp,
            minTime=start_timestamp,
            minimumClusterSize=minimum_cluster_size,
            order=(
                TimelineOrder.model_validate(order.to_vi_dict())
                if isinstance(order, BaseVIEntity)
                else (TimelineOrder.model_validate(order) if isinstance(order, Mapping) else order)
            ),
            paddingFactor=padding_factor,
            start=1,
            swimLaneEntries=entries,
            swimLanes=swim_lanes,
            type="timeline",
        ),
        timelineViewRange=TimelineViewRange(start=start_timestamp, end=end_timestamp),
    )


def _network_node_id(document: _NormalizedInsightDocument) -> str:
    if not document.document_type or not document.document_id:
        raise InsightInputError(
            "network_from_documents requires each document to include type and id"
        )
    return f"{document.document_type}~{document.document_id}"


def _network_link_resolve_endpoint(
    value: str,
    *,
    node_ids: set[str],
    document_ids: Mapping[str, str | None],
) -> str:
    if value in node_ids:
        return value
    resolved = document_ids.get(value)
    if resolved is None and value in document_ids:
        raise InsightInputError(f"Network endpoint {value!r} is ambiguous across document types")
    if resolved is not None:
        return resolved
    raise InsightInputError(f"Network endpoint {value!r} does not match a supplied document")


def _network_result_from_documents(
    *,
    documents: list[_NormalizedInsightDocument],
    links: list[NetworkLinkSpec],
) -> InsightNetworkData:
    nodes: dict[str, InsightNetworkNode] = {}
    document_id_lookup: dict[str, str | None] = {}
    # A document passed twice consumed a grid slot, then overwrote its
    # own node, leaving a gap in the layout, and its bare id was reported as
    # ambiguous although both copies had the same type.
    unique_documents: list[_NormalizedInsightDocument] = []
    seen_node_ids: set[str] = set()
    for document in documents:
        node_id = _network_node_id(document)
        if node_id in seen_node_ids:
            continue
        seen_node_ids.add(node_id)
        unique_documents.append(document)
    columns = max(1, math.ceil(math.sqrt(max(1, len(unique_documents)))))
    x_spacing = 240
    y_spacing = 180

    for index, document in enumerate(unique_documents):
        node_id = _network_node_id(document)
        row = index // columns
        column = index % columns
        nodes[node_id] = InsightNetworkNode(
            id=node_id,
            label=document.label,
            selected=False,
            type=document.document_type,
            typeLabel=document.type_label,
            x=column * x_spacing,
            y=row * y_spacing,
        )
        if document.document_id in document_id_lookup:
            document_id_lookup[document.document_id] = None
        else:
            document_id_lookup[cast(str, document.document_id)] = node_id

    node_ids = set(nodes)
    resolved_links: list[InsightNetworkLink] = []
    for index, link in enumerate(links):
        source = _network_link_resolve_endpoint(
            link.source,
            node_ids=node_ids,
            document_ids=document_id_lookup,
        )
        target = _network_link_resolve_endpoint(
            link.target,
            node_ids=node_ids,
            document_ids=document_id_lookup,
        )
        resolved_links.append(
            InsightNetworkLink.model_validate({
                **link.to_vi_dict(),
                "id": link.id or f"link-{index + 1}",
                "source": source,
                "target": target,
            })
        )

    return InsightNetworkData(
        links=resolved_links,
        nodes=nodes,
        numNodes=len(nodes),
    )


class SummaryField(BaseVIEntity):
    """One field/value pair shown in a summary cell entry."""

    datahub_type: str | None = Field(default=None, alias="datahubType")
    field_name: str | None = Field(default=None, alias="fieldName")
    formatted_value: Any = Field(default=None, alias="formattedValue")
    name: str | None = None
    type: str | None = None
    value: Any = None


class SummaryEntry(BaseVIEntity):
    """One summarized object -- its fields and metadata -- in a summary cell."""

    attachments_count: int | None = Field(default=None, alias="attachmentsCount")
    fields: list[SummaryField] = Field(default_factory=list)
    highlighting: dict[str, Any] = Field(default_factory=dict)
    id: str | None = None
    label: str | None = None
    selected: bool | None = None
    summary_type: str | None = Field(default=None, alias="summaryType")
    type: str | None = None
    type_label: str | None = Field(default=None, alias="typeLabel")


class SummaryResult(BaseVIEntity):
    """Result payload for a summary cell: the summarized entries and hit counts."""

    hit_count: int | None = Field(default=None, alias="hitCount")
    limit: int | None = None
    results: list[SummaryEntry] = Field(default_factory=list)
    start: int | None = None
    type: str | None = None


class SummaryVisualizationResult(BaseVIEntity):
    """Wrapper holding a summary cell's summary result."""

    summary: SummaryResult | None = None


class MapEvent(BaseVIEntity):
    """One geolocated event contributing to a map feature."""

    object_id: str | None = Field(default=None, alias="objectId")
    object_type: str | None = Field(default=None, alias="objectType")
    selected: bool | None = None
    uuid: str | None = None


class MapFeatureProperties(BaseVIEntity):
    """Aggregated event properties attached to a map feature."""

    event_count: int | None = Field(default=None, alias="eventCount")
    events: list[MapEvent] = Field(default_factory=list)
    selected_event_count: int | None = Field(default=None, alias="selectedEventCount")


class MapGeometry(BaseVIEntity):
    """GeoJSON-style geometry (type plus coordinates) for a map feature."""

    coordinates: Any = None
    type: str | None = None


class MapFeature(BaseVIEntity):
    """One GeoJSON feature (geometry plus properties) rendered on a map cell."""

    geometry: MapGeometry | None = None
    properties: MapFeatureProperties | None = None
    type: str | None = None
    uuid: str | None = None


class FeatureCollection(BaseVIEntity):
    """GeoJSON feature collection rendered by a map cell."""

    features: list[MapFeature] = Field(default_factory=list)
    type: str | None = None


class MapResult(BaseVIEntity):
    """Result payload for a map cell: features plus event/feature counts and view."""

    approx_global_feature_count: int | None = Field(default=None, alias="approxGlobalFeatureCount")
    event_count: int | None = Field(default=None, alias="eventCount")
    feature_count: int | None = Field(default=None, alias="featureCount")
    features: FeatureCollection | None = None
    hit_count: int | None = Field(default=None, alias="hitCount")
    max_events: int | None = Field(default=None, alias="maxEvents")
    max_features: int | None = Field(default=None, alias="maxFeatures")
    service_mode: str | None = Field(default=None, alias="serviceMode")
    type: str | None = None
    view: list[Any] = Field(default_factory=list)


class MapInitialView(BaseVIEntity):
    """Initial map viewport coordinates for a map cell."""

    view_coordinates: list[list[float]] = Field(default_factory=list, alias="viewCoordinates")


class MapVisualizationResult(BaseVIEntity):
    """Wrapper holding a map cell's rendered map results and view state."""

    initial_view: MapInitialView | None = Field(default=None, alias="initialView")
    map_results: MapResult | None = Field(default=None, alias="mapResults")
    tile_provider: str | None = Field(default=None, alias="tileProvider")
    zoom: int | float | None = None


class TimelineOrderField(BaseVIEntity):
    """One sort field (name plus direction) in a timeline ordering."""

    direction: str | None = None
    name: str | None = None


class TimelineOrder(BaseVIEntity):
    """Sort ordering applied to timeline entries."""

    fields: list[TimelineOrderField] = Field(default_factory=list)
    type: str | None = None


class TimelineEntry(BaseVIEntity):
    """One event entry rendered in a timeline swim lane."""

    end_timestamp: str | None = Field(default=None, alias="endTimestamp")
    entry_type: str | None = Field(default=None, alias="entryType")
    event_category: str | None = Field(default=None, alias="eventCategory")
    event_description: str | None = Field(default=None, alias="eventDescription")
    event_id: str | None = Field(default=None, alias="eventId")
    event_label: str | None = Field(default=None, alias="eventLabel")
    group: str | None = None
    start_timestamp: str | None = Field(default=None, alias="startTimestamp")


class TimelineSwimLane(BaseVIEntity):
    """One swim lane (grouping object) in a timeline cell."""

    attachments_count: int | None = Field(default=None, alias="attachmentsCount")
    description: str | None = None
    id: str | None = None
    label: str | None = None
    object_id: str | None = Field(default=None, alias="objectId")
    object_type: str | None = Field(default=None, alias="objectType")
    object_type_label: str | None = Field(default=None, alias="objectTypeLabel")
    selected: bool | None = None


class TimelineResult(BaseVIEntity):
    """Result payload for a timeline cell: entries, swim lanes, and time bounds."""

    event_count: int | None = Field(default=None, alias="eventCount")
    global_max_time: str | None = Field(default=None, alias="globalMaxTime")
    global_min_time: str | None = Field(default=None, alias="globalMinTime")
    hit_count: int | None = Field(default=None, alias="hitCount")
    interval: str | None = None
    interval_count: int | None = Field(default=None, alias="intervalCount")
    limit: int | None = None
    max_time: str | None = Field(default=None, alias="maxTime")
    min_time: str | None = Field(default=None, alias="minTime")
    minimum_cluster_size: int | None = Field(default=None, alias="minimumClusterSize")
    order: TimelineOrder | None = None
    padding_factor: int | float | None = Field(default=None, alias="paddingFactor")
    start: int | None = None
    swim_lane_entries: list[TimelineEntry] = Field(default_factory=list, alias="swimLaneEntries")
    swim_lanes: list[TimelineSwimLane] = Field(default_factory=list, alias="swimLanes")
    type: str | None = None


class TimelineViewRange(BaseVIEntity):
    """Visible start/end time window for a timeline cell."""

    end: str | None = None
    start: str | None = None


class TimelineVisualizationResult(BaseVIEntity):
    """Wrapper holding a timeline cell's results and view range."""

    timeline_results: TimelineResult | None = Field(default=None, alias="timelineResults")
    timeline_view_range: TimelineViewRange | None = Field(default=None, alias="timelineViewRange")


class InsightNetworkNode(BaseVIEntity):
    """One node in a network cell's graph, with style and layout position."""

    adjacent: int | None = None
    default_border_color: str | None = Field(default=None, alias="defaultBorderColor")
    default_border_width: int | float | None = Field(default=None, alias="defaultBorderWidth")
    default_label: str | None = Field(default=None, alias="defaultLabel")
    default_node_color: str | None = Field(default=None, alias="defaultNodeColor")
    default_node_shape: str | None = Field(default=None, alias="defaultNodeShape")
    default_scale: int | float | None = Field(default=None, alias="defaultScale")
    entity_type_name: str | None = Field(default=None, alias="entityTypeName")
    document_id: str | None = Field(default=None, alias="documentId")
    id: str | None = None
    label: str | None = None
    sand_id: str | None = Field(default=None, alias="sandId")
    selected: bool | None = None
    style: dict[str, Any] = Field(default_factory=dict)
    type: str | None = None
    type_label: str | None = Field(default=None, alias="typeLabel")
    valid_from: str | None = Field(default=None, alias="validFrom")
    x: int | float | None = None
    y: int | float | None = None


class InsightNetworkLink(BaseVIEntity):
    """One link (edge) in a network cell's graph, with style."""

    color: str | None = None
    dash_type: str | None = Field(default=None, alias="dashType")
    default_arrow_type: str | None = Field(default=None, alias="defaultArrowType")
    default_color: str | None = Field(default=None, alias="defaultColor")
    default_dash_type: str | None = Field(default=None, alias="defaultDashType")
    default_width: int | float | None = Field(default=None, alias="defaultWidth")
    endpoint_type: str | None = Field(default=None, alias="endpointType")
    id: str | None = None
    label: str | None = None
    relationship_type_id: int | None = Field(default=None, alias="relationshipTypeId")
    source: str | None = None
    style: dict[str, Any] = Field(default_factory=dict)
    subtype: str | None = None
    target: str | None = None
    type: str | None = None
    type_label: str | None = Field(default=None, alias="typeLabel")
    visible: bool | None = None
    width: int | float | None = None


class InsightNetworkData(BaseVIEntity):
    """Graph payload for a network cell: nodes keyed by id plus links."""

    links: list[InsightNetworkLink] = Field(default_factory=list)
    nodes: dict[str, InsightNetworkNode] = Field(default_factory=dict)
    num_nodes: int | None = Field(default=None, alias="numNodes")
    options: VisualizationOptions | None = None
    retain_initial_positions: bool | None = Field(default=None, alias="retainInitialPositions")
    unauthorized_nodes_and_links: dict[str, Any] | None = Field(
        default=None,
        alias="unauthorizedNodesAndLinks",
    )


class NetworkVisualizationResult(BaseVIEntity):
    """Wrapper holding a network cell's graph data and zoom level."""

    network_data: InsightNetworkData | None = Field(default=None, alias="networkData")
    zoom_level: int | float | None = Field(default=None, alias="zoomLevel")


class TextAnalyticsResult(BaseVIEntity):
    """Result payload for a text-analytics cell (schema varies by configuration)."""

    pass


class InsightCell(BaseVIEntity):
    """Base model for one insight cell payload."""

    id: int | None = None
    row: int | None = None
    position: int | None = None
    type: str | None = Field(default=None, alias="type")
    height: int | None = None
    width: int | None = None
    version: int | None = None
    contents: Any = None
    last_modified: datetime | None = Field(default=None, alias="lastModified")

    @classmethod
    def from_vi_dict(
        cls,
        payload: Mapping[str, Any] | BaseVIEntity,
    ) -> InsightCell:
        """Parse a raw insight-cell payload into the correct typed cell model.

        Args:
            payload: Raw or handwritten insight-cell payload.

        Returns:
            The correctly typed insight-cell model.
        """
        return parse_insight_cell(payload)

    @staticmethod
    def _layout_kwargs(
        *,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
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

    @classmethod
    def text(
        cls,
        contents: str,
        *,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> TextInsightCell:
        """Build a text cell.

        Args:
            contents: Plain text or HTML-like content shown in the cell.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.
        """
        return TextInsightCell(
            contents=contents,
            **cls._layout_kwargs(
                row=row,
                position=position,
                height=height,
                width=width,
                extra=extra,
            ),
        )

    @classmethod
    def image(
        cls,
        contents: Any,
        *,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> ImageInsightCell:
        """Build an image cell from an existing image payload or URL-like contents.

        Args:
            contents: Existing image payload, URL-like string, or image-cell contents.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.
        """
        return ImageInsightCell(
            contents=contents,
            **cls._layout_kwargs(
                row=row,
                position=position,
                height=height,
                width=width,
                extra=extra,
            ),
        )

    @classmethod
    def table(
        cls,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> TableCell:
        """Build a table cell from an explicit result payload.

        Args:
            result: Explicit table visualization result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A table cell model.

        Use :meth:`table_from_documents` when you want the SDK to derive rows and
        columns from bound documents.
        """
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        payload["result"] = result
        return cast(TableCell, TableCell.model_validate(payload))

    @classmethod
    def table_from_documents(
        cls,
        *,
        documents: Iterable[Any],
        columns: Iterable[str | tuple[str, str] | TableColumn],
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> TableCell:
        """Build a table cell from bound documents and column specs.

        Args:
            documents: Bound documents or document-like payloads to render. A bound
                ``Document`` costs one synchronous entity-type read per distinct
                document type when the cell is built; a mapping payload costs none.
            columns: Field names, ``(field, label)`` tuples, or ``TableColumn``
                specs that describe the table columns. When the documents span
                more than one type, ``columns`` is ignored and the table shows
                each document's type, label and id.
            result: Must remain ``None`` when using derived-document mode.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A table cell model.

        Raises:
            InsightInputError: If ``result`` is given, a document is neither a
                bound handle nor a mapping, or a column tuple is not
                ``(field, label)``.
        """
        if result is not None:
            raise InsightInputError(
                "Do not combine documents/columns with result=...; use "
                "InsightCell.table(result=...) for manual control."
            )

        normalized_documents = _normalize_insight_documents(documents)
        unique_types = {
            document.document_type
            for document in normalized_documents
            if isinstance(document.document_type, str) and document.document_type
        }
        mixed_types = len(unique_types) > 1
        if mixed_types:
            resolved_columns = list(_TABLE_MIXED_TYPE_COLUMNS)
        else:
            resolved_columns = [_table_column_input(column) for column in columns]
            field_infos = normalized_documents[0].field_infos if normalized_documents else {}
            resolved_columns = [
                TableColumn(
                    field=column.field,
                    label=_insight_field_label(
                        column.field,
                        explicit_label=column.label,
                        field_infos=field_infos,
                    ),
                    type=_insight_field_type(
                        column.field,
                        explicit_type=column.type,
                        field_infos=field_infos,
                    ),
                )
                for column in resolved_columns
            ]

        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        table_result = _table_result_from_documents(
            documents=normalized_documents,
            columns=resolved_columns,
        )
        return cls.table(result=table_result, **payload)

    @classmethod
    def summary(
        cls,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> SummaryCell:
        """Build a summary cell from an explicit result payload.

        Args:
            result: Explicit summary visualization result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A summary cell model.
        """
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        payload["result"] = result
        return cast(SummaryCell, SummaryCell.model_validate(payload))

    @classmethod
    def summary_from_documents(
        cls,
        *,
        documents: Iterable[Any],
        fields: Iterable[str | tuple[str, str] | SummaryFieldSpec],
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> SummaryCell:
        """Build a summary cell from bound documents and summary field specs.

        Args:
            documents: Bound documents or document-like payloads. A bound
                ``Document`` costs one synchronous entity-type read per distinct
                document type when the cell is built; a mapping payload costs none.
            fields: Summary-field specs or shorthand field references. When the
                documents span more than one type, ``fields`` is ignored and each
                entry shows the document's type and id.
            result: Must remain ``None`` when using derived-document mode.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A summary cell model.

        Raises:
            InsightInputError: If ``result`` is given, a document is neither a
                bound handle nor a mapping, or a field tuple is not
                ``(field_name, label)``.
        """
        if result is not None:
            raise InsightInputError(
                "Do not combine documents/fields with result=...; use "
                "InsightCell.summary(result=...) for manual control."
            )

        normalized_documents = _normalize_insight_documents(documents)
        unique_types = {
            document.document_type
            for document in normalized_documents
            if isinstance(document.document_type, str) and document.document_type
        }
        mixed_types = len(unique_types) > 1
        if mixed_types:
            resolved_fields = [
                SummaryFieldSpec(field_name="type", label="Type", type="text"),
                SummaryFieldSpec(field_name="id", label="ID", type="text"),
            ]
        else:
            field_infos = normalized_documents[0].field_infos if normalized_documents else {}
            resolved_fields = [
                SummaryFieldSpec(
                    field_name=field.field_name,
                    label=_insight_field_label(
                        field.field_name,
                        explicit_label=field.label,
                        field_infos=field_infos,
                    ),
                    type=_insight_field_type(
                        field.field_name,
                        explicit_type=field.type,
                        field_infos=field_infos,
                    ),
                )
                for field in (_summary_field_input(field) for field in fields)
            ]

        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        summary_result = _summary_result_from_documents(
            documents=normalized_documents,
            fields=resolved_fields,
        )
        return cls.summary(result=summary_result, **payload)

    @classmethod
    def map(
        cls,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> MapCell:
        """Build a map cell from an explicit result payload.

        Args:
            result: Explicit map visualization result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A map cell model.
        """
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        payload["result"] = result
        return cast(MapCell, MapCell.model_validate(payload))

    @classmethod
    def map_from_documents(
        cls,
        *,
        documents: Iterable[Any],
        latitude_field: str,
        longitude_field: str,
        label_field: str = "_label",
        tile_provider: str = "SAS Open Street Map",
        initial_view: MapInitialView
        | BaseVIEntity
        | Mapping[str, Any]
        | Sequence[Sequence[float]]
        | None = None,
        zoom: int | float | None = None,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> MapCell:
        """Build a map cell from documents with latitude/longitude fields.

        Args:
            documents: Bound documents or document-like payloads. A bound
                ``Document`` costs one synchronous entity-type read per distinct
                document type when the cell is built; a mapping payload costs none.
            latitude_field: VI field containing latitude values.
            longitude_field: VI field containing longitude values.
            label_field: VI field used for point labels.
            tile_provider: Map tile provider name.
            initial_view: Optional initial map view payload or bounds.
            zoom: Optional initial zoom level.
            result: Must remain ``None`` when using derived-document mode.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A static map cell model.

        Raises:
            InsightInputError: If ``result`` is given, a document is neither a
                bound handle nor a mapping, or no document has readable
                coordinates.
        """
        if result is not None:
            raise InsightInputError(
                "Do not combine documents with result=...; use "
                "InsightCell.map(result=...) for manual control."
            )

        normalized_documents = _normalize_insight_documents(documents)
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        map_result = _map_result_from_documents(
            documents=normalized_documents,
            latitude_field=latitude_field,
            longitude_field=longitude_field,
            label_field=label_field,
            tile_provider=tile_provider,
            initial_view=initial_view,
            zoom=zoom,
        )
        return cls.map(result=map_result, **payload)

    @classmethod
    def timeline(
        cls,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> TimelineCell:
        """Build a timeline cell from an explicit result payload.

        Args:
            result: Explicit timeline visualization result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A timeline cell model.
        """
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        payload["result"] = result
        return cast(TimelineCell, TimelineCell.model_validate(payload))

    @classmethod
    def timeline_from_documents(
        cls,
        *,
        documents: Iterable[Any],
        events: Iterable[str | tuple[str, str] | TimelineEventSpec],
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
    ) -> TimelineCell:
        """Build a timeline cell from documents and event specifications.

        Args:
            documents: Bound documents or document-like payloads. A bound
                ``Document`` costs one synchronous entity-type read per distinct
                document type when the cell is built; a mapping payload costs none.
            events: Timeline event specs or shorthand field references. A numeric
                timestamp value is read as epoch milliseconds.
            interval: Optional interval bucket name.
            interval_count: Optional interval bucket count.
            minimum_cluster_size: Optional minimum cluster size.
            order: Optional timeline ordering payload.
            padding_factor: Optional padding factor for the view range.
            result: Must remain ``None`` when using derived-document mode.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A static timeline cell model.

        Raises:
            InsightInputError: If ``result`` is given, a document is neither a
                bound handle nor a mapping, an event tuple is not
                ``(timestamp_field, label)``, or no document has a readable
                timestamp.
        """
        if result is not None:
            raise InsightInputError(
                "Do not combine documents/events with result=...; use "
                "InsightCell.timeline(result=...) for manual control."
            )

        normalized_documents = _normalize_insight_documents(documents)
        unique_types = {
            document.document_type
            for document in normalized_documents
            if isinstance(document.document_type, str) and document.document_type
        }
        field_infos = (
            normalized_documents[0].field_infos
            if normalized_documents and len(unique_types) <= 1
            else {}
        )
        resolved_events = [
            TimelineEventSpec(
                timestamp_field=event.timestamp_field,
                label=_insight_field_label(
                    event.timestamp_field,
                    explicit_label=event.label,
                    field_infos=field_infos,
                ),
                eventLabel=event.event_label,
                description_field=event.description_field,
                type=event.type,
            )
            for event in (_timeline_event_input(event) for event in events)
        ]

        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        timeline_result = _timeline_result_from_documents(
            documents=normalized_documents,
            events=resolved_events,
            interval=interval,
            interval_count=interval_count,
            minimum_cluster_size=minimum_cluster_size,
            order=order,
            padding_factor=padding_factor,
        )
        return cls.timeline(result=timeline_result, **payload)

    @classmethod
    def network(
        cls,
        contents: Any = None,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> NetworkCell:
        """Build a network cell from explicit network payload pieces.

        Args:
            contents: Optional freeform network contents payload.
            result: Explicit network visualization result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A network cell model.
        """
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        payload["contents"] = contents
        payload["result"] = result
        return cast(NetworkCell, NetworkCell.model_validate(payload))

    @classmethod
    def network_from_documents(
        cls,
        *,
        documents: Iterable[Any],
        links: Iterable[tuple[str, str] | NetworkLinkSpec | Mapping[str, Any]] | None = None,
        zoom_level: int | float = 1,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> NetworkCell:
        """Build a network cell from bound documents and optional link specs.

        Args:
            documents: Bound documents or document-like payloads. A bound
                ``Document`` costs one synchronous entity-type read per distinct
                document type when the cell is built; a mapping payload costs none.
            links: Optional explicit network-link specs.
            zoom_level: Initial zoom level for the network.
            result: Must remain ``None`` when using derived-document mode.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A static network cell model.

        Raises:
            InsightInputError: If ``result`` is given, a document is neither a
                bound handle nor a mapping, a document has no type or id, a
                link tuple is not ``(source, target)``, or a link endpoint
                matches no document or more than one.
        """
        if result is not None:
            raise InsightInputError(
                "Do not combine documents/links with result=...; use "
                "InsightCell.network(...) for manual control."
            )

        normalized_documents = _normalize_insight_documents(documents)
        resolved_links = [_network_link_input(link) for link in (links or [])]
        resolved_network_data = _network_result_from_documents(
            documents=normalized_documents,
            links=resolved_links,
        )

        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        return cls.network(
            result=NetworkVisualizationResult(
                networkData=resolved_network_data,
                zoomLevel=zoom_level,
            ),
            **payload,
        )

    @classmethod
    def text_analytics(
        cls,
        *,
        result: Mapping[str, Any] | BaseVIEntity | None = None,
        row: int | None = None,
        position: int | None = None,
        height: int | None = None,
        width: int | None = None,
        **extra: Any,
    ) -> TextAnalyticsCell:
        """Build a text-analytics cell from an explicit result payload.

        Args:
            result: Explicit text-analytics result payload.
            row: Optional grid row index.
            position: Optional position within the row.
            height: Optional cell height.
            width: Optional cell width.
            **extra: Additional raw cell properties.

        Returns:
            A text-analytics cell model.
        """
        payload = cls._layout_kwargs(
            row=row,
            position=position,
            height=height,
            width=width,
            extra=extra,
        )
        payload["result"] = result
        return cast(TextAnalyticsCell, TextAnalyticsCell.model_validate(payload))


class TextInsightCell(InsightCell):
    """Free-text insight cell holding Markdown/HTML contents."""

    type: Literal["TEXT"] = Field(default="TEXT", alias="type")
    contents: str | None = None


class ImageInsightCell(InsightCell):
    """Image insight cell holding an embedded or referenced image."""

    type: Literal["IMAGE"] = Field(default="IMAGE", alias="type")
    contents: Any = None
    image_url: str | None = Field(default=None, alias="image")
    image_location: str | None = Field(default=None, alias="imageLocation")
    annotations: Any = None


class VisualizationInsightCell(InsightCell):
    """Static visualization cell bound to a document query and facet filter."""

    type: Literal["STATIC"] = Field(default="STATIC", alias="type")
    visualization_type: str | None = Field(default=None, alias="visualizationType")
    documents: list[CellDocumentRef] = Field(default_factory=list)
    filter_model: FilterModel | None = Field(default=None, alias="filterModel")
    results_per_page: int | None = Field(default=None, alias="resultsPerPage")
    visualization_options: VisualizationOptions | None = Field(
        default=None,
        alias="visualizationOptions",
    )
    zoom_level: int | float | None = Field(default=None, alias="zoomLevel")
    result: Any = None


class TableCell(VisualizationInsightCell):
    """Static visualization cell rendering results as a table."""

    visualization_type: Literal["Table"] = Field(default="Table", alias="visualizationType")
    result: TableVisualizationResult | None = None

    @property
    def table_result(self) -> TableResult | None:
        """The rendered table result, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.table_results


class SummaryCell(VisualizationInsightCell):
    """Static visualization cell rendering results as a per-object summary."""

    visualization_type: Literal["Summary"] = Field(default="Summary", alias="visualizationType")
    result: SummaryVisualizationResult | None = None

    @property
    def summary_result(self) -> SummaryResult | None:
        """The rendered summary result, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.summary


class MapCell(VisualizationInsightCell):
    """Static visualization cell rendering geolocated results on a map."""

    visualization_type: Literal["Map"] = Field(default="Map", alias="visualizationType")
    result: MapVisualizationResult | None = None

    @property
    def map_result(self) -> MapResult | None:
        """The rendered map result, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.map_results

    @property
    def tile_provider(self) -> str | None:
        """The map tile-provider identifier, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.tile_provider

    @property
    def initial_view(self) -> MapInitialView | None:
        """The initial map viewport, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.initial_view


class TimelineCell(VisualizationInsightCell):
    """Static visualization cell rendering results on a timeline."""

    visualization_type: Literal["Timeline"] = Field(default="Timeline", alias="visualizationType")
    result: TimelineVisualizationResult | None = None

    @property
    def timeline_result(self) -> TimelineResult | None:
        """The rendered timeline result, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.timeline_results

    @property
    def timeline_view_range(self) -> TimelineViewRange | None:
        """The visible timeline time window, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.timeline_view_range


class NetworkCell(VisualizationInsightCell):
    """Static visualization cell rendering results as a node-link graph."""

    visualization_type: Literal["Network"] = Field(default="Network", alias="visualizationType")
    result: NetworkVisualizationResult | None = None

    @property
    def network_data(self) -> InsightNetworkData | None:
        """The rendered network graph data, or ``None`` if the cell has no result."""
        if self.result is None:
            return None
        return self.result.network_data

    @property
    def nodes(self) -> dict[str, InsightNetworkNode]:
        """The network nodes keyed by node id (empty if the cell has no graph data)."""
        network_data = self.network_data
        return network_data.nodes if network_data is not None else {}

    @property
    def links(self) -> list[InsightNetworkLink]:
        """The network links/edges (empty if the cell has no graph data)."""
        network_data = self.network_data
        return network_data.links if network_data is not None else []


class TextAnalyticsCell(VisualizationInsightCell):
    """Static visualization cell rendering text-analytics results."""

    visualization_type: Literal["TextAnalytics"] = Field(
        default="TextAnalytics",
        alias="visualizationType",
    )
    result: TextAnalyticsResult | None = None


InsightTypedCell: TypeAlias = (
    TextInsightCell
    | ImageInsightCell
    | VisualizationInsightCell
    | TableCell
    | SummaryCell
    | MapCell
    | TimelineCell
    | NetworkCell
    | TextAnalyticsCell
    | InsightCell
)

_CELL_CLASS_BY_TYPE_AND_VISUALIZATION: dict[tuple[str, str | None], type[InsightCell]] = {
    ("TEXT", None): TextInsightCell,
    ("IMAGE", None): ImageInsightCell,
    ("STATIC", None): VisualizationInsightCell,
    ("STATIC", "Table"): TableCell,
    ("STATIC", "Summary"): SummaryCell,
    ("STATIC", "Map"): MapCell,
    ("STATIC", "Timeline"): TimelineCell,
    ("STATIC", "Network"): NetworkCell,
    ("STATIC", "TextAnalytics"): TextAnalyticsCell,
}


def parse_insight_cell(payload: Mapping[str, Any] | BaseVIEntity) -> InsightTypedCell:
    """Parse a raw insight-cell payload into the matching typed cell model.

    Args:
        payload: Raw or handwritten insight-cell payload.

    Returns:
        The correctly typed insight-cell model.

    Raises:
        pydantic.ValidationError: If the payload does not fit the typed cell model.
    """
    if isinstance(payload, InsightCell) and payload.__class__ is not InsightCell:
        return cast(InsightTypedCell, payload)
    if isinstance(payload, BaseVIEntity):
        raw_payload = payload.model_dump(by_alias=True, exclude_none=True)
    else:
        raw_payload = dict(payload)
    cell_type = _normalize_cell_type(cast(str | None, raw_payload.get("type")))
    visualization_type = _normalize_visualization_type(
        cast(str | None, raw_payload.get("visualizationType"))
    )
    if cell_type == "LIVE":
        cell_type = "STATIC"
        raw_payload["type"] = "STATIC"
        if visualization_type == "Network":
            network_data = raw_payload.pop("networkData", None)
            zoom_level = raw_payload.pop("zoomLevel", None)
            if network_data is not None:
                raw_payload["result"] = {
                    "networkData": network_data,
                    "zoomLevel": zoom_level,
                }
    if cell_type is not None:
        raw_payload["type"] = cell_type
    if visualization_type is not None:
        raw_payload["visualizationType"] = visualization_type
    cell_cls = _CELL_CLASS_BY_TYPE_AND_VISUALIZATION.get(
        (cast(str, cell_type), visualization_type),
    )
    if cell_cls is None and cell_type is not None:
        cell_cls = _CELL_CLASS_BY_TYPE_AND_VISUALIZATION.get(
            (cast(str, cell_type), None),
            InsightCell,
        )
    if cell_cls is None:
        cell_cls = InsightCell
    return cast(InsightTypedCell, cell_cls.model_validate(raw_payload))


def normalize_insight_cell_payload(cell: Mapping[str, Any] | BaseVIEntity) -> JsonObject:
    """Normalize a typed or raw cell payload into a VI-style dictionary.

    Args:
        cell: Raw or handwritten insight-cell payload.

    Returns:
        A VI-style dictionary payload for the cell.
    """
    if isinstance(cell, InsightCell) and cell.__class__ is not InsightCell:
        return _dump_cell(cell)
    return _dump_cell(parse_insight_cell(cell))


def _dump_cell(cell: InsightCell) -> JsonObject:
    payload = cell.model_dump(by_alias=True, exclude_none=True)
    # exclude_none also dropped an extra the caller set to None, so
    # parse(normalize(cell)) was not the cell. Declared fields stay excluded.
    for key, value in (cell.model_extra or {}).items():
        if value is None and key not in payload:
            payload[key] = None
    return payload


def materialize_notesheet_cell_payload(
    cell: Mapping[str, Any] | BaseVIEntity,
) -> JsonObject:
    """Normalize one notesheet cell payload into the supported static cell shape.

    Thin wrapper around :func:`normalize_insight_cell_payload`; the two produce
    identical output for every supported cell shape and are kept as distinct
    names for call-site readability.

    Args:
        cell: Raw or handwritten insight-cell payload.

    Returns:
        A notesheet-compatible static cell payload.
    """
    return normalize_insight_cell_payload(cell)


def _coerce_cells(value: Any) -> list[InsightTypedCell]:
    if value is None:
        return []
    if not isinstance(value, list):
        return [parse_insight_cell(cast(Mapping[str, Any] | BaseVIEntity, value))]
    coerced: list[InsightTypedCell] = []
    for index, cell in enumerate(value):
        try:
            coerced.append(parse_insight_cell(cast(Mapping[str, Any] | BaseVIEntity, cell)))
        except PydanticValidationError as exc:
            # The validator parses the list itself, so pydantic reported
            # the error at ``cells`` with no index.
            raise InsightInputError(f"cells[{index}]: {exc}") from exc
    return coerced


class InsightCreate(BaseVIEntity):
    """Payload model for creating an insight sheet."""

    name: str
    cells: list[InsightTypedCell] = Field(default_factory=list)
    ux_state: dict[str, Any] | None = Field(default=None, alias="uxState")
    tab_order: int | None = Field(default=None, alias="tabOrder")
    # A default of 1 was an optimistic-concurrency claim the runtime
    # had to pop again before every create.
    version: int | None = None
    type: Literal["NOTESHEET"] = Field(default="NOTESHEET", alias="type")

    @field_validator("cells", mode="before")
    @classmethod
    def _validate_cells(cls, value: Any) -> list[InsightTypedCell]:
        """Coerce incoming cell payloads into typed insight-cell models."""
        return _coerce_cells(value)


class InsightUpdate(BaseVIEntity):
    """Payload model for updating an existing insight sheet."""

    name: str | None = None
    cells: list[InsightTypedCell] | None = None
    ux_state: dict[str, Any] | None = Field(default=None, alias="uxState")
    tab_order: int | None = Field(default=None, alias="tabOrder")
    version: int | None = None

    @field_validator("cells", mode="before")
    @classmethod
    def _validate_cells(cls, value: Any) -> list[InsightTypedCell] | None:
        """Coerce incoming update cell payloads into typed insight-cell models."""
        if value is None:
            return None
        return _coerce_cells(value)


class Insight(InsightCreate):
    """A persisted insight sheet: an ``InsightCreate`` with server id and modified time."""

    id: int | None = None
    last_modified: datetime | None = Field(default=None, alias="lastModified")

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Entity-type configuration records and the ``EntityTypesService`` handle."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, TypeVar, cast

from .._entity_metadata import (
    EntityFieldInfo,
    FileCategoryInfo,
    entity_field_info,
    entity_type_fields,
    entity_type_file_categories,
)
from .._generated.datahub.models.entity_type import EntityType
from .._generated.datahub.models.entity_type_field import EntityTypeField
from .._generated.datahub.models.relationship_type import RelationshipType
from .._service_utils import collection_items
from .._typing import JsonObject
from ..api import DatahubAPI
from ..entities import BaseVIEntity
from ..entities.metadata import EntityMetadataFacade
from ..errors import ValidationError, ensure_admin_success
from ..handles import RawBackedHandle, raw_bool, raw_get, raw_int, raw_str
from ..reference_lists import ReferenceListItemRecord, ReferenceListsService
from ..types import EntityTypeMode
from ._base import admin_scoped
from ._catalog import SearchTypesService
from ._conditions import ConfiguredConditionRecord
from ._records import SearchTypeRecord
from ._relationship_types import RelationshipTypeRecord

logger = logging.getLogger(__name__)


MemoT = TypeVar("MemoT")
EntityModelT = TypeVar("EntityModelT", bound=BaseVIEntity)


class EntityFieldCatalog(Mapping[str, EntityFieldInfo]):
    """Mapping-like view over entity field metadata keyed by field name.

    Args:
        fields: Normalized field metadata keyed by VI field name.
    """

    def __init__(self, fields: Mapping[str, EntityFieldInfo]) -> None:
        """Build the catalog from field metadata.

        Args:
            fields: Normalized field metadata keyed by VI field name.
        """
        self._fields = dict(fields)

    def __getitem__(self, key: str) -> EntityFieldInfo:
        """Return the field metadata for the given field name."""
        return self._fields[key]

    def __iter__(self) -> Iterator[str]:
        """Iterate over the known field names."""
        return iter(self._fields)

    def __len__(self) -> int:
        """Return the number of fields in the catalog."""
        return len(self._fields)

    def __repr__(self) -> str:
        """Return a debug representation."""
        preview = list(self._fields.values())[:5]
        rendered = ", ".join(repr(field) for field in preview)
        if len(self._fields) > 5:
            rendered = f"{rendered}, ..."
        return f"EntityFieldCatalog([{rendered}])"

    def list(self) -> builtins.list[EntityFieldInfo]:
        """Return field metadata records in iteration order."""
        return list(self._fields.values())

    def names(self) -> builtins.list[str]:
        """Return the known field names."""
        return list(self._fields)

    def to_dict(self) -> dict[str, JsonObject]:
        """Return the catalog as a plain field-name keyed dictionary."""
        return {field_name: field.to_dict() for field_name, field in self._fields.items()}


@dataclass(frozen=True)
class EntityEventFieldSources:
    """Source field names feeding one entity event's time and location values."""

    point_timestamp: str | None = None
    interval_start_timestamp: str | None = None
    interval_end_timestamp: str | None = None
    longitude: str | None = None
    latitude: str | None = None
    geo_json: str | None = None

    def to_dict(self) -> JsonObject:
        """Return the event field sources as a JSON-serializable dict."""
        return {
            "point_timestamp": self.point_timestamp,
            "interval_start_timestamp": self.interval_start_timestamp,
            "interval_end_timestamp": self.interval_end_timestamp,
            "longitude": self.longitude,
            "latitude": self.latitude,
            "geo_json": self.geo_json,
        }


@dataclass(frozen=True)
class EntityEventItem:
    """One event definition on an entity type (its time/location mapping)."""

    kind: str
    root: str
    is_child_based: bool
    child_entity_name: str | None
    fields: EntityEventFieldSources
    required_fields: tuple[str, ...] = ()
    label: str | None = None
    description: str | None = None

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"label={self.label!r}", f"kind={self.kind!r}"]
        if self.is_child_based:
            parts.append("is_child_based=True")
            parts.append(f"child_entity_name={self.child_entity_name!r}")
        else:
            parts.append("is_child_based=False")
        if self.root != "/":
            parts.append(f"root={self.root!r}")
        if any(value is not None for value in self.fields.to_dict().values()):
            parts.append(f"fields={self.fields!r}")
        if self.required_fields:
            parts.append(f"required_fields={self.required_fields!r}")
        if self.description is not None:
            parts.append(f"description={self.description!r}")
        return f"EntityEventItem({', '.join(parts)})"

    def to_dict(self) -> JsonObject:
        """Return the event item as a JSON-serializable dict."""
        return {
            "kind": self.kind,
            "root": self.root,
            "is_child_based": self.is_child_based,
            "child_entity_name": self.child_entity_name,
            "fields": self.fields.to_dict(),
            "required_fields": list(self.required_fields),
            "label": self.label,
            "description": self.description,
        }


class EntityTypeFieldRecord(RawBackedHandle):
    """Curated field-definition record for one entity type.

    Args:
        raw: Generated entity-type field payload.
        reference_lists_service: Optional bound reference-list service used for
            resolving reference-data options.
    """

    _hidden_raw_keys = frozenset({
        "localizedLabels",
        "localizedDescriptions",
        "localized_labels",
        "localized_descriptions",
    })

    def __init__(
        self,
        raw: Any,
        *,
        reference_lists_service: ReferenceListsService | None = None,
    ) -> None:
        """Bind the record to a generated field payload.

        Args:
            raw: Generated entity-type field payload.
            reference_lists_service: Optional bound reference-list service used
                for resolving reference-data options.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_reference_lists_service", reference_lists_service)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"name={self.name!r}"]
        if self.label and self.label != self.name:
            parts.append(f"label={self.label!r}")
        if self.data_type:
            parts.append(f"data_type={self.data_type!r}")
        if self.required:
            parts.append("required=True")
        if not self.writable:
            parts.append("writable=False")
        return f"EntityTypeField({', '.join(parts)})"

    @property
    def id(self) -> int | None:
        """The field's server-assigned numeric identifier."""
        return raw_int(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The field's programmatic name."""
        return raw_str(self.raw, "name")

    def _info(self) -> EntityFieldInfo:
        """Return the shared normalized view of this field.

        The record parsed the payload with rules of its own next to
        ``entity_field_info``, the parser ``EntityTypeRecord.fields`` uses, so
        a semantic fixed in one could drift in the other. The record now reads
        every semantic attribute through the shared normalizer.
        """
        try:
            return cast(EntityFieldInfo, object.__getattribute__(self, "_info_cache"))
        except AttributeError:
            pass
        raw = self.raw
        payload = EntityTypeField.from_dict(dict(raw)) if isinstance(raw, Mapping) else raw
        info = entity_field_info(
            payload,
            reference_lists_service=getattr(self, "_reference_lists_service", None),
        )
        if info is None:
            info = EntityFieldInfo(
                name=raw_str(self.raw, "name") or "",
                _reference_lists_service=getattr(self, "_reference_lists_service", None),
            )
        object.__setattr__(self, "_info_cache", info)
        return info

    @property
    def label(self) -> str | None:
        """The field's human-readable display label."""
        return self._info().label

    @property
    def description(self) -> str | None:
        """The field's descriptive text."""
        return self._info().description

    @property
    def data_type(self) -> str | None:
        """The field's physical storage data type."""
        return self._info().data_type

    @property
    def logical_data_type(self) -> str | None:
        """The field's logical data type used for UI and validation."""
        return self._info().logical_data_type

    @property
    def required(self) -> bool:
        """Whether a value is required for this field."""
        return self._info().required

    @property
    def read_only(self) -> bool:
        """Whether this field is read-only in the UI."""
        return self._info().read_only

    @property
    def system_reserved(self) -> bool:
        """Whether this field is reserved and managed by the platform."""
        return self._info().system_reserved

    @property
    def auto_generated(self) -> bool:
        """Whether this field's value is generated automatically by the platform."""
        return self._info().auto_generated

    @property
    def allow_multiple_selections(self) -> bool:
        """Whether this reference field accepts multiple selected values."""
        return self._info().allow_multiple_selections

    @property
    def constraining_list_name(self) -> str | None:
        """The name of the reference list that constrains this field's values."""
        return self._info().constraining_list_name

    @property
    def cascading_reference_data_filter_by_code(self) -> str | None:
        """The parent reference-data code that cascades to filter this field."""
        return self._info().cascading_reference_data_filter_by_code

    @property
    def cascading_reference_data_filter_by_field(self) -> str | None:
        """The sibling field whose value cascades to filter this field's options."""
        return self._info().cascading_reference_data_filter_by_field

    @property
    def owner_name(self) -> str | None:
        """The name of the entity type that owns this field."""
        return raw_str(self.raw, "owner_name", "ownerName")

    @property
    def writable(self) -> bool:
        """Whether this field can be written (not read-only/reserved/generated)."""
        return self._info().writable

    def resolve_reference_options(
        self,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Resolve available reference-list options for this field.

        Args:
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional document field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for this field.

        Raises:
            AdminOperationError: If the field constrains to a reference list but
                no ``ReferenceListsService`` is bound to resolve it.

        Cascading reference-data hierarchies are not part of the first-class
        reference-list SDK surface. If a parent code is resolved, this helper
        returns an empty list instead of reading hierarchy children through an
        unsupported typed endpoint.
        """
        return self._info().resolve_reference_options(
            parent_code=parent_code, field_values=field_values
        )

    async def resolve_reference_options_async(
        self,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously resolve available reference-list options for this field.

        Resolves the same options as :meth:`resolve_reference_options`, with
        the reference-list read awaited.

        Args:
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional document field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for this field.

        Raises:
            AdminOperationError: If the field constrains to a reference list but
                no ``ReferenceListsService`` is bound to resolve it.
        """
        return await self._info().resolve_reference_options_async(
            parent_code=parent_code, field_values=field_values
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the field definition."""
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "data_type": self.data_type,
            "logical_data_type": self.logical_data_type,
            "required": self.required,
            "read_only": self.read_only,
            "system_reserved": self.system_reserved,
            "auto_generated": self.auto_generated,
            "allow_multiple_selections": self.allow_multiple_selections,
            "constraining_list_name": self.constraining_list_name,
            "cascading_reference_data_filter_by_code": (
                self.cascading_reference_data_filter_by_code
            ),
            "cascading_reference_data_filter_by_field": (
                self.cascading_reference_data_filter_by_field
            ),
            "owner_name": self.owner_name,
            "writable": self.writable,
        }


class EntityTypeRecord(RawBackedHandle):
    """Curated entity-type definition record.

    Args:
        raw: Generated entity-type payload.
        entity_types_service: Optional service used for related entity-type lookups.
        reference_lists_service: Optional reference-list service used by field helpers.
    """

    _hidden_raw_keys = frozenset({
        "links",
        "localizedLabels",
        "localizedDescriptions",
        "localized_labels",
        "localized_descriptions",
        "resourceStrings",
        "resource_strings",
        "relationshipsFrom",
        "relationshipsTo",
        "relationships_from",
        "relationships_to",
        "defaultRegularIcon",
        "defaultMapIcon",
        "default_regular_icon",
        "default_map_icon",
    })

    def __init__(
        self,
        raw: Any,
        *,
        entity_types_service: EntityTypesService | None = None,
        reference_lists_service: ReferenceListsService | None = None,
        search_types_service: SearchTypesService | None = None,
    ) -> None:
        """Bind the record to a generated entity-type payload.

        Args:
            raw: Generated entity-type payload.
            entity_types_service: Optional service used for related entity-type
                lookups.
            reference_lists_service: Optional reference-list service used by
                field helpers.
            search_types_service: Optional search-type service used to resolve
                configured events.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_entity_types_service", entity_types_service)
        object.__setattr__(self, "_reference_lists_service", reference_lists_service)
        object.__setattr__(self, "_search_types_service", search_types_service)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"name={self.name!r}"]
        if self.label and self.label != self.name:
            parts.append(f"label={self.label!r}")
        if self.mode:
            parts.append(f"mode={self.mode!r}")
        parts.append(f"fields={len(self.fields(writable_only=False))}")
        return f"EntityType({', '.join(parts)})"

    @property
    def id(self) -> int | None:
        """The entity type's server-assigned numeric identifier."""
        return raw_int(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The entity type's programmatic name."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """The entity type's human-readable display label."""
        return raw_str(self.raw, "label")

    @property
    def description(self) -> str | None:
        """The entity type's descriptive text."""
        return raw_str(self.raw, "description")

    @property
    def mode(self) -> EntityTypeMode | None:
        """Whether the type is ``MANAGED`` by VI or ``SOURCE`` (external)."""
        value = raw_str(self.raw, "type_", "type")
        if value in {"MANAGED", "SOURCE"}:
            return cast(EntityTypeMode, value)
        return None

    @property
    def data_store_name(self) -> str | None:
        """The name of the data store backing this entity type."""
        return raw_str(self.raw, "data_store_name", "dataStoreName")

    @property
    def table_name(self) -> str | None:
        """The physical table name storing this entity type's records."""
        return raw_str(self.raw, "table_name", "tableName")

    @property
    def version(self) -> int | None:
        """The entity type's optimistic-concurrency version."""
        return raw_int(self.raw, "version")

    @property
    def parent_name(self) -> str | None:
        """The name of this entity type's parent type, if it is a child type."""
        return raw_str(self.raw, "parent_name", "parentName")

    @property
    def system_reserved(self) -> bool:
        """Whether this entity type is reserved and managed by the platform."""
        return bool(raw_get(self.raw, "system_reserved", "systemReserved", default=False))

    @property
    def history_enabled(self) -> bool:
        """Whether record-level history tracking is enabled for this entity type."""
        return bool(raw_get(self.raw, "history_enabled", "historyEnabled", default=False))

    @property
    def indexed_for_search(self) -> bool:
        """Whether this entity type's records are indexed for search."""
        return bool(raw_get(self.raw, "indexed_for_search", "indexedForSearch", default=False))

    def _field_catalog(self, *, writable_only: bool = False) -> EntityFieldCatalog:
        reference_lists_service = cast(
            ReferenceListsService | None,
            getattr(self, "_reference_lists_service", None),
        )
        return EntityFieldCatalog(
            entity_type_fields(
                cast(EntityType, self.raw),
                writable_only=writable_only,
                reference_lists_service=reference_lists_service,
            )
        )

    def fields(self, *, writable_only: bool = False) -> builtins.list[EntityFieldInfo]:
        """Return normalized field metadata for this entity type.

        Args:
            writable_only: Whether to omit non-writable fields.

        Returns:
            Normalized field metadata in entity-field order.
        """
        return self._field_catalog(writable_only=writable_only).list()

    @property
    def image_categories(self) -> dict[str, FileCategoryInfo]:
        """The image/file categories configured on this entity type, keyed by name."""
        return entity_type_file_categories(cast(EntityType, self.raw))

    def _relationship_child_entity_types(self) -> builtins.list[EntityTypeRecord]:
        raw_relationships = raw_get(
            self.raw,
            "relationships_from",
            "relationshipsFrom",
            default=[],
        )
        if not isinstance(raw_relationships, list):
            return []

        children: builtins.list[EntityTypeRecord] = []
        seen_names: set[str] = set()
        for relationship in raw_relationships:
            record = RelationshipTypeRecord(cast(RelationshipType, relationship))
            if record.relationship_type != "DIRECT_CHILD":
                continue

            child_name = record.to_object_name
            if child_name is not None:
                if child_name in seen_names:
                    continue
                seen_names.add(child_name)

            children.append(
                EntityTypeRecord(
                    EntityType.from_dict({
                        "name": child_name,
                        "label": record.to_object_label or child_name,
                        "parentName": self.name,
                    }),
                    entity_types_service=cast(
                        EntityTypesService | None,
                        getattr(self, "_entity_types_service", None),
                    ),
                    reference_lists_service=cast(
                        ReferenceListsService | None,
                        getattr(self, "_reference_lists_service", None),
                    ),
                    search_types_service=cast(
                        SearchTypesService | None,
                        getattr(self, "_search_types_service", None),
                    ),
                )
            )
        return children

    def _memo(self, key: str, compute: Callable[[], MemoT]) -> MemoT:
        """Return the cached value for ``key``, computing it once per record.

        Args:
            key: Cache key.
            compute: Produces the value on the first call.

        Returns:
            The value.
        """
        # Every `*_items()` call re-read the search type and, for each
        # child-based event, re-listed every entity type of the tenant: one
        # `to_dict()` with two child events cost 3 GETs and 7 listings. The
        # record is a snapshot, so each lookup happens once; fetch the record
        # again to see later changes.
        try:
            cache = cast(dict[str, Any], object.__getattribute__(self, "_memo_cache"))
        except AttributeError:
            cache = {}
            object.__setattr__(self, "_memo_cache", cache)
        if key not in cache:
            cache[key] = compute()
        return cast(MemoT, cache[key])

    @property
    def child_entity_types(self) -> builtins.list[EntityTypeRecord]:
        """The child entity types parented to this entity type.

        Resolved once per record; the listing behind it is not repeated on
        later reads.
        """
        return list(self._memo("child_entity_types", self._resolve_child_entity_types))

    def _resolve_child_entity_types(self) -> builtins.list[EntityTypeRecord]:
        relationship_children = self._relationship_child_entity_types()
        entity_types_service = cast(
            EntityTypesService | None,
            getattr(self, "_entity_types_service", None),
        )
        if entity_types_service is None:
            return relationship_children

        all_entity_types = entity_types_service.list()
        if relationship_children:
            by_name = {
                entity_type.name: entity_type
                for entity_type in all_entity_types
                if entity_type.name is not None
            }
            resolved = [
                by_name[child.name]
                for child in relationship_children
                if child.name is not None and child.name in by_name
            ]
            if resolved:
                return resolved

        if self.name is None:
            return []
        return [
            entity_type for entity_type in all_entity_types if entity_type.parent_name == self.name
        ]

    @property
    def child_entity_type_names(self) -> builtins.list[str]:
        """The names of the child entity types parented to this entity type."""
        return [
            entity_type.name
            for entity_type in self.child_entity_types
            if entity_type.name is not None
        ]

    def _search_type(self) -> SearchTypeRecord | None:
        # The three ``*_items()`` readers each fetched the
        # search configuration again; the record memoizes it once.
        return self._memo("search_type", self._fetch_search_type)

    def _fetch_search_type(self) -> SearchTypeRecord | None:
        search_types_service = cast(
            SearchTypesService | None,
            getattr(self, "_search_types_service", None),
        )
        if search_types_service is None or self.name is None:
            return None
        return search_types_service.get(name=self.name)

    def _resolve_child_entity_name(self, root: str, child_names: set[str]) -> str | None:
        if root in {"", "/"}:
            return None
        candidate = root.strip("/").split("/")[-1]
        if not candidate:
            return None
        if candidate in child_names:
            return candidate
        for child_name in child_names:
            if child_name.endswith(candidate):
                return child_name
        return candidate

    def _event_items(self) -> builtins.list[EntityEventItem]:
        return list(self._memo("event_items", self._parse_event_items))

    def _parse_event_items(self) -> builtins.list[EntityEventItem]:
        search_type = self._search_type()
        if search_type is None:
            return []
        child_names: set[str] | None = None
        items: builtins.list[EntityEventItem] = []
        for event in search_type.events:
            root = cast(str, event.get("root") or "/")
            field_sources_payload = event.get("fields", {})
            if not isinstance(field_sources_payload, Mapping):
                field_sources_payload = {}
            field_sources = EntityEventFieldSources(
                point_timestamp=cast(
                    str | None,
                    field_sources_payload.get("point_timestamp")
                    or field_sources_payload.get("pointTimestamp"),
                ),
                interval_start_timestamp=cast(
                    str | None,
                    field_sources_payload.get("interval_start_timestamp")
                    or field_sources_payload.get("intervalStartTimestamp"),
                ),
                interval_end_timestamp=cast(
                    str | None,
                    field_sources_payload.get("interval_end_timestamp")
                    or field_sources_payload.get("intervalEndTimestamp"),
                ),
                longitude=cast(str | None, field_sources_payload.get("longitude")),
                latitude=cast(str | None, field_sources_payload.get("latitude")),
                geo_json=cast(
                    str | None,
                    field_sources_payload.get("geo_json") or field_sources_payload.get("geoJson"),
                ),
            )
            has_location = bool(
                field_sources.geo_json or (field_sources.longitude and field_sources.latitude)
            )
            has_time = bool(
                field_sources.point_timestamp
                or field_sources.interval_start_timestamp
                or field_sources.interval_end_timestamp
            )
            if not has_location and not has_time:
                continue
            kind = (
                "time_location"
                if has_location and has_time
                else "location"
                if has_location
                else "time"
            )
            raw_required_fields = event.get("requiredFields", event.get("required_fields", []))
            required_fields = (
                tuple(cast(str, item) for item in raw_required_fields if isinstance(item, str))
                if isinstance(raw_required_fields, Sequence)
                and not isinstance(raw_required_fields, str)
                else ()
            )
            is_child_based = root not in {"", "/"}
            if is_child_based and child_names is None:
                child_names = set(self.child_entity_type_names)
            items.append(
                EntityEventItem(
                    kind=kind,
                    root=root,
                    is_child_based=is_child_based,
                    child_entity_name=(
                        self._resolve_child_entity_name(root, child_names)
                        if child_names is not None
                        else None
                    ),
                    fields=field_sources,
                    required_fields=required_fields,
                    label=cast(str | None, field_sources_payload.get("label")),
                    description=cast(str | None, field_sources_payload.get("description")),
                )
            )
        return items

    def location_items(self) -> builtins.list[EntityEventItem]:
        """Return the configured events that carry location but not time data."""
        return [item for item in self._event_items() if item.kind == "location"]

    def time_items(self) -> builtins.list[EntityEventItem]:
        """Return the configured events that carry time but not location data."""
        return [item for item in self._event_items() if item.kind == "time"]

    def time_location_items(self) -> builtins.list[EntityEventItem]:
        """Return the configured events that carry both time and location data."""
        return [item for item in self._event_items() if item.kind == "time_location"]

    @property
    def conditions(self) -> builtins.list[ConfiguredConditionRecord]:
        """The styling conditions configured on this entity type's visual styles."""
        styles = raw_get(self.raw, "styles", default=[])
        if not isinstance(styles, list):
            return []
        conditions: builtins.list[ConfiguredConditionRecord] = []
        for style in styles:
            condition_id = raw_str(style, "condition_id", "conditionId")
            if not condition_id:
                continue
            conditions.append(
                ConfiguredConditionRecord(
                    condition_id=condition_id,
                    style_id=raw_str(style, "id"),
                    evaluation_order=raw_int(style, "evaluation_order", "evaluationOrder"),
                    source="entity_style",
                )
            )
        return conditions

    def field(self, name: str) -> EntityFieldInfo | None:
        """Return one normalized field definition by field name.

        Args:
            name: Field name to look up.

        Returns:
            The matching normalized field metadata, or ``None`` when not present.
        """
        return self._field_catalog(writable_only=False).get(name)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the entity-type definition."""
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "mode": self.mode,
            "data_store_name": self.data_store_name,
            "table_name": self.table_name,
            "version": self.version,
            "parent_name": self.parent_name,
            "system_reserved": self.system_reserved,
            "history_enabled": self.history_enabled,
            "indexed_for_search": self.indexed_for_search,
            "child_entity_type_names": self.child_entity_type_names,
            "location_items": [item.to_dict() for item in self.location_items()],
            "time_items": [item.to_dict() for item in self.time_items()],
            "time_location_items": [item.to_dict() for item in self.time_location_items()],
            "conditions": [condition.to_dict() for condition in self.conditions],
            "fields": [field.to_dict() for field in self.fields(writable_only=False)],
        }


class EntityTypeSummaryRecord(RawBackedHandle):
    """Compact listing view of one entity type (``GET /admin/storedObjects/listAll``).

    Cheaper than :class:`EntityTypeRecord`: it carries the identity, storage
    and indexing flags plus the field names, but no field definitions, events
    or conditions. Use :meth:`EntityTypesService.get` for the full record.

    Args:
        raw: The generated ``EntityTypeSummary`` model or a mapping with the
            same fields.
    """

    _hidden_raw_keys = frozenset({"fields", "links"})

    def __init__(self, raw: Any) -> None:
        """Wrap a generated ``EntityTypeSummary`` payload.

        Args:
            raw: The generated ``EntityTypeSummary`` model or a mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"id={self.id!r}", f"name={self.name!r}"]
        if self.mode is not None:
            parts.append(f"mode={self.mode!r}")
        if self.is_child:
            parts.append(f"parent={self.parent_name!r}")
        return f"EntityTypeSummary({', '.join(parts)})"

    @property
    def id(self) -> int | None:
        """The stored-object id."""
        return raw_int(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The entity type's programmatic name."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """The entity type's display label."""
        return raw_str(self.raw, "label")

    @property
    def data_store_name(self) -> str | None:
        """The data store backing the type."""
        return raw_str(self.raw, "data_store_name", "dataStoreName")

    @property
    def table_name(self) -> str | None:
        """The table the type is stored in."""
        return raw_str(self.raw, "table_name", "tableName")

    @property
    def parent_name(self) -> str | None:
        """The parent entity type name for a child type, else ``None``."""
        return raw_str(self.raw, "parent_name", "parentName")

    @property
    def system_reserved(self) -> bool | None:
        """Whether the type is reserved by the system."""
        return raw_bool(self.raw, "system_reserved", "systemReserved")

    @property
    def indexed_for_search(self) -> bool | None:
        """Whether the type is indexed for search."""
        return raw_bool(self.raw, "indexed_for_search", "indexedForSearch")

    @property
    def mode(self) -> EntityTypeMode | None:
        """Whether the type is ``MANAGED`` by VI or ``SOURCE`` (external)."""
        value = raw_str(self.raw, "type_", "type")
        if value in {"MANAGED", "SOURCE"}:
            return cast(EntityTypeMode, value)
        return None

    @property
    def marker_color(self) -> str | None:
        """The map marker colour configured for the type."""
        return raw_str(self.raw, "marker_color", "markerColor")

    @property
    def field_names(self) -> builtins.list[str]:
        """The names of the type's fields, in configuration order."""
        fields = raw_get(self.raw, "fields")
        if not isinstance(fields, list):
            return []
        names = [raw_str(item, "name") for item in fields]
        return [name for name in names if name is not None]

    @property
    def is_child(self) -> bool:
        """Whether the type is a child entity type (has a parent)."""
        return bool(self.parent_name)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the summary."""
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "data_store_name": self.data_store_name,
            "table_name": self.table_name,
            "parent_name": self.parent_name,
            "system_reserved": self.system_reserved,
            "indexed_for_search": self.indexed_for_search,
            "mode": self.mode,
            "marker_color": self.marker_color,
            "field_names": self.field_names,
            "is_child": self.is_child,
        }


class EntityTypesService(EntityMetadataFacade):
    """Service for listing and reconstructing entity-type definitions.

    Args:
        datahub_api: Generated Data Hub API namespace used for metadata lookups.
        reference_lists_service: Optional bound reference-list service used by
            field helpers.
    """

    def __init__(
        self,
        *,
        datahub_api: DatahubAPI,
        reference_lists_service: ReferenceListsService | None = None,
        search_types_service: SearchTypesService | None = None,
    ) -> None:
        """Bind the service to its generated API and helper services.

        Args:
            datahub_api: Generated Data Hub API namespace used for metadata
                lookups.
            reference_lists_service: Optional bound reference-list service used
                by field helpers.
            search_types_service: Optional search-type service used to resolve
                entity events.
        """
        super().__init__(datahub_api=admin_scoped(datahub_api))
        self._reference_lists_service = reference_lists_service
        self._search_types_service = search_types_service

    def list(self, *, exclude_unauthorized: bool = False) -> builtins.list[EntityTypeRecord]:
        """List entity types as curated records.

        Args:
            exclude_unauthorized: Whether unauthorized types should be excluded.

        Returns:
            Curated entity-type records.
        """
        entity_types = super().list_entity_types(exclude_unauthorized=exclude_unauthorized)
        return [
            EntityTypeRecord(
                item,
                entity_types_service=self,
                reference_lists_service=self._reference_lists_service,
                search_types_service=self._search_types_service,
            )
            for item in entity_types
        ]

    async def list_async(
        self,
        *,
        exclude_unauthorized: bool = False,
    ) -> builtins.list[EntityTypeRecord]:
        """Asynchronously list entity types as curated records.

        Args:
            exclude_unauthorized: Whether unauthorized types should be excluded.

        Returns:
            Curated entity-type records.
        """
        entity_types = await super().list_entity_types_async(
            exclude_unauthorized=exclude_unauthorized
        )
        return [
            EntityTypeRecord(
                item,
                entity_types_service=self,
                reference_lists_service=self._reference_lists_service,
                # The sync list() passes search_types_service; without it
                # here, async-obtained records silently return empty event data
                # (the search-type lookup has no service to resolve against).
                search_types_service=self._search_types_service,
            )
            for item in entity_types
        ]

    def get(
        self,
        *,
        name: str | None = None,
        entity_type_id: str | None = None,
        exclude_unauthorized: bool = False,
    ) -> EntityTypeRecord | None:
        """Fetch one entity type by name or id.

        Args:
            name: Optional entity type name.
            entity_type_id: Optional stored-object id.
            exclude_unauthorized: Whether unauthorized types should be excluded.

        Returns:
            The matching entity-type record, or ``None`` when not found.
        """
        result = super().get_entity_type(
            name=name,
            entity_type_id=entity_type_id,
            exclude_unauthorized=exclude_unauthorized,
        )
        resolved = cast(EntityType | None, ensure_admin_success(result, missing_is_none=True))
        if resolved is None:
            return None
        return EntityTypeRecord(
            resolved,
            entity_types_service=self,
            reference_lists_service=self._reference_lists_service,
            search_types_service=self._search_types_service,
        )

    async def get_async(
        self,
        *,
        name: str | None = None,
        entity_type_id: str | None = None,
        exclude_unauthorized: bool = False,
    ) -> EntityTypeRecord | None:
        """Asynchronously fetch one entity type by name or id.

        Args:
            name: Optional entity type name.
            entity_type_id: Optional stored-object id.
            exclude_unauthorized: Whether unauthorized types should be excluded.

        Returns:
            The matching entity-type record, or ``None`` when not found.
        """
        result = await super().get_entity_type_async(
            name=name,
            entity_type_id=entity_type_id,
            exclude_unauthorized=exclude_unauthorized,
        )
        resolved = cast(EntityType | None, ensure_admin_success(result, missing_is_none=True))
        if resolved is None:
            return None
        return EntityTypeRecord(
            resolved,
            entity_types_service=self,
            reference_lists_service=self._reference_lists_service,
            search_types_service=self._search_types_service,
        )

    def list_summaries(
        self, *, exclude_unauthorized: bool = False
    ) -> builtins.list[EntityTypeSummaryRecord]:
        """List every entity type in its compact summary form.

        One request through ``GET /admin/storedObjects/listAll``; cheaper than
        :meth:`list` when only names, ids, storage and indexing flags are
        needed.

        Args:
            exclude_unauthorized: Whether unauthorized types should be excluded.

        Returns:
            Summary records in server order.

        Raises:
            AdminOperationError: When the Data Hub call fails.
        """
        result = ensure_admin_success(
            self._datahub_api.get_all_stored_objects_for_listing(
                exclude_unauthorized=exclude_unauthorized
            )
        )
        return [EntityTypeSummaryRecord(item) for item in collection_items(result)]

    async def list_summaries_async(
        self, *, exclude_unauthorized: bool = False
    ) -> builtins.list[EntityTypeSummaryRecord]:
        """Async variant of :meth:`list_summaries`.

        Args:
            exclude_unauthorized: Whether unauthorized types should be excluded.

        Returns:
            Summary records in server order.

        Raises:
            AdminOperationError: When the Data Hub call fails.
        """
        result = ensure_admin_success(
            await self._datahub_api.get_all_stored_objects_for_listing_async(
                exclude_unauthorized=exclude_unauthorized
            )
        )
        return [EntityTypeSummaryRecord(item) for item in collection_items(result)]

    @staticmethod
    def _assert_one_selector(entity_type_id: str | None, name: str | None) -> None:
        if (name is None) == (entity_type_id is None):
            raise ValidationError("Provide exactly one of name or entity_type_id")

    def delete(self, *, entity_type_id: str | None = None, name: str | None = None) -> None:
        """Hard-delete an entity type by id or name.

        This removes the stored object **and every document of the type**;
        there is no undo. It does not remove the type's SAND search type or
        its access rules; delete those separately
        (``client.admin.search_types.delete(name=...)``) or a later re-create
        of the same name fails.

        Args:
            entity_type_id: The stored-object id.
            name: The entity type name. Exactly one of the two is required.

        Raises:
            ValidationError: When neither or both selectors are given.
            AdminNotFoundError: When the type does not exist.
            AdminOperationError: When the Data Hub refuses the delete.
        """
        self._assert_one_selector(entity_type_id, name)
        if name is not None:
            result = self._datahub_api.delete_stored_object_by_name(name=name)
        else:
            result = self._datahub_api.delete_stored_object(entity_type_id=entity_type_id)
        ensure_admin_success(result)

    async def delete_async(
        self, *, entity_type_id: str | None = None, name: str | None = None
    ) -> None:
        """Async variant of :meth:`delete`.

        Args:
            entity_type_id: The stored-object id.
            name: The entity type name. Exactly one of the two is required.

        Raises:
            ValidationError: When neither or both selectors are given.
            AdminNotFoundError: When the type does not exist.
            AdminOperationError: When the Data Hub refuses the delete.
        """
        self._assert_one_selector(entity_type_id, name)
        if name is not None:
            result = await self._datahub_api.delete_stored_object_by_name_async(name=name)
        else:
            result = await self._datahub_api.delete_stored_object_async(
                entity_type_id=entity_type_id
            )
        ensure_admin_success(result)

    def reconstruct(self, *, entity_type_id: str) -> EntityTypeRecord:
        """Reconstruct an entity type from its stored-object id.

        Args:
            entity_type_id: Stored-object identifier.

        Returns:
            The reconstructed entity-type record.
        """
        return EntityTypeRecord(
            cast(
                EntityType,
                ensure_admin_success(
                    self._datahub_api.reconstruct_stored_object(entity_type_id=entity_type_id)
                ),
            ),
            entity_types_service=self,
            reference_lists_service=self._reference_lists_service,
            search_types_service=self._search_types_service,
        )

    async def reconstruct_async(self, *, entity_type_id: str) -> EntityTypeRecord:
        """Asynchronously reconstruct an entity type from its stored-object id.

        Args:
            entity_type_id: Stored-object identifier.

        Returns:
            The reconstructed entity-type record.
        """
        return EntityTypeRecord(
            cast(
                EntityType,
                ensure_admin_success(
                    await self._datahub_api.reconstruct_stored_object_async(
                        entity_type_id=entity_type_id
                    )
                ),
            ),
            entity_types_service=self,
            reference_lists_service=self._reference_lists_service,
            search_types_service=self._search_types_service,
        )

    def hydrate(
        self,
        model_cls: type[EntityModelT],
        payload: Mapping[str, Any] | BaseVIEntity,
    ) -> EntityModelT:
        """Validate a payload with one generated or handwritten entity model.

        Args:
            model_cls: Model class to validate against.
            payload: Raw or model payload using VI field names.

        Returns:
            A validated model instance.
        """
        return super().hydrate(model_cls, payload)

    def fields(
        self,
        *,
        name: str,
        writable_only: bool = True,
        required_only: bool = False,
    ) -> EntityFieldCatalog:
        """Return field metadata for one entity type.

        Args:
            name: Entity type name.
            writable_only: Whether to omit non-writable fields.
            required_only: Whether to return only required fields.

        Returns:
            Normalized field metadata keyed by field name.
        """
        entity_type = self.get(name=name, exclude_unauthorized=False)
        return _fields_of(entity_type, writable_only=writable_only, required_only=required_only)

    async def fields_async(
        self,
        *,
        name: str,
        writable_only: bool = True,
        required_only: bool = False,
    ) -> EntityFieldCatalog:
        """Async variant of :meth:`fields`.

        Args:
            name: Entity type name.
            writable_only: Whether to omit non-writable fields.
            required_only: Whether to return only required fields.

        Returns:
            Normalized field metadata keyed by field name.
        """
        entity_type = await self.get_async(name=name, exclude_unauthorized=False)
        return _fields_of(entity_type, writable_only=writable_only, required_only=required_only)

    def child_fields(
        self,
        *,
        parent_name: str,
        child_name: str,
        writable_only: bool = True,
    ) -> EntityFieldCatalog:
        """Return field metadata for a child entity type when the parent matches.

        Args:
            parent_name: Parent entity type name.
            child_name: Child entity type name.
            writable_only: Whether to omit non-writable fields.

        Returns:
            Normalized child-field metadata keyed by field name.
        """
        child_type = self.get(name=child_name, exclude_unauthorized=False)
        return _child_fields_of(child_type, parent_name=parent_name, writable_only=writable_only)

    async def child_fields_async(
        self,
        *,
        parent_name: str,
        child_name: str,
        writable_only: bool = True,
    ) -> EntityFieldCatalog:
        """Async variant of :meth:`child_fields`.

        Args:
            parent_name: Parent entity type name.
            child_name: Child entity type name.
            writable_only: Whether to omit non-writable fields.

        Returns:
            Normalized child-field metadata keyed by field name.
        """
        child_type = await self.get_async(name=child_name, exclude_unauthorized=False)
        return _child_fields_of(child_type, parent_name=parent_name, writable_only=writable_only)


def _fields_of(
    entity_type: EntityTypeRecord | None, *, writable_only: bool, required_only: bool
) -> EntityFieldCatalog:
    """Return the requested slice of a record's field catalog."""
    if entity_type is None:
        return EntityFieldCatalog({})
    catalog = entity_type._field_catalog(writable_only=writable_only)
    if not required_only:
        return catalog
    return EntityFieldCatalog({
        field_name: info for field_name, info in catalog.items() if info.required
    })


def _child_fields_of(
    child_type: EntityTypeRecord | None, *, parent_name: str, writable_only: bool
) -> EntityFieldCatalog:
    """Return a child type's field catalog when it belongs to ``parent_name``."""
    if child_type is None:
        return EntityFieldCatalog({})
    if child_type.parent_name not in {parent_name, None}:
        return EntityFieldCatalog({})
    return child_type._field_catalog(writable_only=writable_only)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship-type records and their reader, below ``sasvi.admin`` and ``sasvi.documents``."""
# This lived in ``sasvi.admin._relationship_types``. ``sasvi.documents`` reads relationship
# types to pick and validate a link, so it imported ``sasvi.admin`` inside a function to stay out of
# an import cycle. Nothing here needs the admin package, so the module sits below both and
# ``sasvi.admin`` re-exports its names.

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast

from ._admin_scope import admin_scoped
from ._errors_build import http_status_error as _http_status_error
from ._errors_build import malformed_success_error as _malformed_success_error
from ._generated.datahub import errors as _datahub_errors
from ._generated.datahub.models.relationship_type import RelationshipType
from ._generated.datahub.models.relationship_type_field import RelationshipTypeField
from ._generated.datahub.types import UNSET
from ._generated_reply import generated_reply, generated_reply_async
from ._typing import JsonObject
from .api import DatahubAPI
from .api._namespace import _LazyOp
from .errors import (
    ensure_admin_success,
)
from .handles import RawBackedHandle, raw_get, raw_int, raw_str, raw_to_python

if TYPE_CHECKING:
    from ._generated.datahub.api.relationship_types import (
        get_relationship_types as _list_types_op,
    )
else:
    # Imported on first use, so building a client loads none of them.
    _list_types_op = _LazyOp(
        "sasvi._generated.datahub.api.relationship_types.get_relationship_types"
    )

logger = logging.getLogger(__name__)

__all__ = [
    "RelationshipTypeFieldRecord",
    "RelationshipTypeRecord",
    "RelationshipTypesService",
]


class RelationshipTypeFieldRecord(RawBackedHandle):
    """Curated field-definition record for one relationship type.

    Args:
        raw: Generated relationship-type field payload.
    """

    _hidden_raw_keys = frozenset({
        "localizedLabels",
        "localizedDescriptions",
        "localized_labels",
        "localized_descriptions",
        "clientFieldProperties",
        "client_field_properties",
        "authorizedToRevealMasked",
        "authorized_to_reveal_masked",
    })

    def __init__(self, raw: Any) -> None:
        """Bind the record to a generated relationship-type field payload.

        Args:
            raw: Generated relationship-type field payload.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"name={self.name!r}"]
        if self.label and self.label != self.name:
            parts.append(f"label={self.label!r}")
        if self.data_type:
            parts.append(f"data_type={self.data_type!r}")
        if self.required:
            parts.append("required=True")
        if self.read_only:
            parts.append("read_only=True")
        return f"RelationshipTypeField({', '.join(parts)})"

    @property
    def id(self) -> int | None:
        """The field's server-assigned numeric identifier."""
        return raw_int(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The field's programmatic name."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """The field's human-readable display label."""
        return raw_str(self.raw, "label")

    @property
    def description(self) -> str | None:
        """The field's descriptive text."""
        return raw_str(self.raw, "description")

    @property
    def column_name(self) -> str | None:
        """The physical column name storing this relationship field's values."""
        return raw_str(self.raw, "column_name", "columnName")

    @property
    def data_type(self) -> str | None:
        """The field's physical storage data type."""
        return raw_str(self.raw, "data_type", "dataType")

    @property
    def logical_data_type(self) -> str | None:
        """The field's logical data type used for UI and validation."""
        return raw_str(self.raw, "logical_data_type", "logicalDataType")

    @property
    def required(self) -> bool:
        """Whether a value is required for this field."""
        return bool(raw_get(self.raw, "required", default=False))

    @property
    def read_only(self) -> bool:
        """Whether this field is read-only in the UI."""
        return bool(raw_get(self.raw, "read_only", "readOnly", default=False))

    @property
    def system_reserved(self) -> bool:
        """Whether this field is reserved and managed by the platform."""
        return bool(raw_get(self.raw, "system_reserved", "systemReserved", default=False))

    @property
    def hidden(self) -> bool:
        """Whether this field is hidden from the relationship UI."""
        return bool(raw_get(self.raw, "hidden", default=False))

    @property
    def owner_name(self) -> str | None:
        """The name of the relationship type that owns this field."""
        return raw_str(self.raw, "owner_name", "ownerName")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the relationship field definition."""
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "column_name": self.column_name,
            "data_type": self.data_type,
            "logical_data_type": self.logical_data_type,
            "required": self.required,
            "read_only": self.read_only,
            "system_reserved": self.system_reserved,
            "hidden": self.hidden,
            "owner_name": self.owner_name,
        }


class RelationshipTypeRecord(RawBackedHandle):
    """Curated relationship-type definition record.

    Args:
        raw: Generated relationship-type payload.
    """

    _hidden_raw_keys = frozenset({
        "links",
        "localizedLabels",
        "localizedDescriptions",
        "localized_labels",
        "localized_descriptions",
        "localizedReverseLabels",
        "localized_reverse_labels",
        "joinConditions",
        "join_conditions",
        "styles",
        "fields",
    })

    def __init__(self, raw: Any) -> None:
        """Bind the record to a generated relationship-type payload.

        Args:
            raw: Generated relationship-type payload.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"name={self.name!r}"]
        if self.label and self.label != self.name:
            parts.append(f"label={self.label!r}")
        if self.relationship_type:
            parts.append(f"type={self.relationship_type!r}")
        if self.cardinality:
            parts.append(f"cardinality={self.cardinality!r}")
        direction = self._direction_summary()
        if direction:
            parts.append(f"direction={direction!r}")
        if self.join_key_field_name:
            parts.append(f"join_key={self.join_key_field_name!r}")
        if self.managed:
            parts.append("managed=True")
        parts.append(f"fields={len(self.fields)}")
        return f"RelationshipType({', '.join(parts)})"

    def _from_summary(self) -> str | None:
        return self.from_object_name or self.from_object_label

    def _to_summary(self) -> str | None:
        if self.to_object_name:
            return self.to_object_name
        if self.to_object_label:
            return self.to_object_label
        if self.to_object_type_field_name:
            return f"dynamic({self.to_object_type_field_name})"
        return None

    def _direction_summary(self) -> str | None:
        start = self._from_summary()
        end = self._to_summary()
        if start and end:
            return f"{start} -> {end}"
        return start or end

    def other_entity_type_name(self, entity_type_name: str) -> str | None:
        """Return the opposite endpoint entity type for a participating entity.

        Args:
            entity_type_name: Entity type name on one side of the relationship.

        Returns:
            The opposite endpoint entity type name, or ``None`` when the given
            entity type is not part of the relationship.
        """
        if self.from_object_name == entity_type_name:
            return self.to_object_name
        if self.to_object_name == entity_type_name:
            return self.from_object_name
        return None

    def other_entity_type_label(self, entity_type_name: str) -> str | None:
        """Return the opposite endpoint entity label for a participating entity.

        Args:
            entity_type_name: Entity type name on one side of the relationship.

        Returns:
            The opposite endpoint entity label, or ``None`` when the given
            entity type is not part of the relationship.
        """
        if self.from_object_name == entity_type_name:
            return self.to_object_label
        if self.to_object_name == entity_type_name:
            return self.from_object_label
        return None

    def matches_endpoints(self, from_type: str, to_type: str) -> bool:
        """Return whether the relationship can connect the given endpoint types.

        Direction matters: ``from_type`` must be the relationship's ``from``
        entity. A relationship whose ``to`` end is chosen per record by a
        type field, rather than fixed, matches any ``to_type``.

        Args:
            from_type: Entity type name at the ``from`` end.
            to_type: Entity type name at the ``to`` end.

        Returns:
            ``True`` when the relationship can link ``from_type`` to
            ``to_type``.
        """
        if self.from_object_name != from_type:
            return False
        if self.to_object_name == to_type:
            return True
        return self.to_object_name is None and self.to_object_type_field_name is not None

    def supports_endpoints(self, left_type: str, right_type: str) -> bool:
        """Return whether the relationship can connect the given endpoints in either order.

        Args:
            left_type: Entity type name at one end.
            right_type: Entity type name at the other end.

        Returns:
            ``True`` when :meth:`matches_endpoints` holds for
            ``(left_type, right_type)`` or for ``(right_type, left_type)``.
        """
        return self.matches_endpoints(left_type, right_type) or self.matches_endpoints(
            right_type,
            left_type,
        )

    @property
    def id(self) -> int | None:
        """The relationship type's server-assigned numeric identifier."""
        return raw_int(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The relationship type's programmatic name."""
        return raw_str(self.raw, "name")

    @property
    def qualified_name(self) -> str | None:
        """The relationship's fully-qualified name including its endpoint scope."""
        value = raw_get(self.raw, "qualified_name", "qualifiedName")
        if isinstance(value, str):
            return value
        payload = raw_to_python(self.raw)
        if isinstance(payload, Mapping):
            resolved = payload.get("qualified_name") or payload.get("qualifiedName")
            if isinstance(resolved, str):
                return resolved
        return None

    @property
    def label(self) -> str | None:
        """The forward-direction display label for the relationship."""
        return raw_str(self.raw, "label")

    @property
    def reverse_name(self) -> str | None:
        """The programmatic name for the reverse direction of the relationship."""
        return raw_str(self.raw, "reverse_name", "reverseName")

    @property
    def reverse_label(self) -> str | None:
        """The display label for the reverse direction of the relationship."""
        return raw_str(self.raw, "reverse_label", "reverseLabel")

    @property
    def description(self) -> str | None:
        """The relationship type's descriptive text."""
        return raw_str(self.raw, "description")

    @property
    def relationship_type(self) -> str | None:
        """The relationship's kind (e.g. DIRECT_CHILD or a standard relationship)."""
        return raw_str(self.raw, "type_", "type")

    @property
    def cardinality(self) -> str | None:
        """The relationship's cardinality (e.g. one-to-one or one-to-many)."""
        return raw_str(self.raw, "cardinality")

    @property
    def from_object_name(self) -> str | None:
        """The name of the entity type at the relationship's source endpoint."""
        return raw_str(self.raw, "from_object_name", "fromObjectName")

    @property
    def from_object_label(self) -> str | None:
        """The label of the entity type at the relationship's source endpoint."""
        return raw_str(self.raw, "from_object_label", "fromObjectLabel")

    @property
    def to_object_name(self) -> str | None:
        """The name of the entity type at the relationship's target endpoint."""
        return raw_str(self.raw, "to_object_name", "toObjectName")

    @property
    def to_object_label(self) -> str | None:
        """The label of the entity type at the relationship's target endpoint."""
        return raw_str(self.raw, "to_object_label", "toObjectLabel")

    @property
    def managed(self) -> bool:
        """Whether the platform manages this relationship's persistence."""
        return bool(raw_get(self.raw, "managed", default=False))

    @property
    def required(self) -> bool:
        """Whether this relationship is required for its source entity."""
        return bool(raw_get(self.raw, "required", default=False))

    @property
    def system_reserved(self) -> bool:
        """Whether this relationship type is reserved and managed by the platform."""
        return bool(raw_get(self.raw, "system_reserved", "systemReserved", default=False))

    @property
    def symmetric(self) -> bool:
        """Whether the relationship reads the same in both directions."""
        return bool(raw_get(self.raw, "symmetric", default=False))

    @property
    def join_key_field_name(self) -> str | None:
        """The source field whose value joins to the target endpoint."""
        return raw_str(self.raw, "join_key_field_name", "joinKeyFieldName")

    @property
    def to_object_type_field_name(self) -> str | None:
        """The field naming the target entity type for a dynamically-typed endpoint."""
        return raw_str(self.raw, "to_object_type_field_name", "toObjectTypeFieldName")

    @property
    def fields(self) -> builtins.list[RelationshipTypeFieldRecord]:
        """The field definitions carried on this relationship type."""
        raw_fields = raw_get(self.raw, "fields")
        if raw_fields in (None, UNSET):
            return []
        return [
            RelationshipTypeFieldRecord(cast(RelationshipTypeField, item))
            for item in cast(list[Any], raw_fields)
        ]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the relationship-type definition."""
        return {
            "id": self.id,
            "name": self.name,
            "qualified_name": self.qualified_name,
            "label": self.label,
            "reverse_name": self.reverse_name,
            "reverse_label": self.reverse_label,
            "description": self.description,
            "relationship_type": self.relationship_type,
            "cardinality": self.cardinality,
            "from_object_name": self.from_object_name,
            "from_object_label": self.from_object_label,
            "to_object_name": self.to_object_name,
            "to_object_label": self.to_object_label,
            "managed": self.managed,
            "required": self.required,
            "system_reserved": self.system_reserved,
            "symmetric": self.symmetric,
            "join_key_field_name": self.join_key_field_name,
            "to_object_type_field_name": self.to_object_type_field_name,
            "fields": [field.to_dict() for field in self.fields],
        }


class RelationshipTypesService:
    """Lookup service for relationship-type definitions.

    Args:
        datahub_api: Generated Data Hub API namespace used for relationship lookups.
    """

    def __init__(self, *, datahub_api: DatahubAPI) -> None:
        """Bind the service to a generated Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub API namespace used for relationship
                lookups.
        """
        self._datahub_api = admin_scoped(datahub_api)

    def list(self, *, type_: str | None = None) -> builtins.list[RelationshipTypeRecord]:
        """List relationship types, optionally restricted by relationship category.

        Args:
            type_: Optional relationship category/type filter.

        Returns:
            Curated relationship-type records.

        Raises:
            AdminNotFoundError: When the route answers 404.
            AdminOperationError: When the server rejects the call, or answers
                200 with a body that is not a relationship type or a list of them.
        """
        # The endpoint answers with a bare list or a single object, while the
        # spec declares one relationship type. The request went by hand
        # for that; the generated operation sends the same one, and the reply's
        # status and body are read here.
        generated_client = cast(Any, self._datahub_api._client)
        reply = generated_reply(
            lambda: _list_types_op.sync_detailed(client=generated_client, type_=cast(Any, type_)),
            _datahub_errors,
        )
        return _relationship_types_from_response(reply.as_response(), generated_client)

    async def list_async(
        self, *, type_: str | None = None
    ) -> builtins.list[RelationshipTypeRecord]:
        """Asynchronously list relationship types, optionally restricted by category.

        Args:
            type_: Optional relationship category/type filter.

        Returns:
            Curated relationship-type records.

        Raises:
            AdminNotFoundError: When the route answers 404.
            AdminOperationError: When the server rejects the call, or answers
                200 with a body that is not a relationship type or a list of them.
        """
        # See list().
        generated_client = cast(Any, self._datahub_api._client)
        reply = await generated_reply_async(
            lambda: _list_types_op.asyncio_detailed(
                client=generated_client, type_=cast(Any, type_)
            ),
            _datahub_errors,
        )
        return _relationship_types_from_response(reply.as_response(), generated_client)

    def get(self, *, qualified_name: str) -> RelationshipTypeRecord | None:
        """Fetch one relationship type by qualified name.

        Args:
            qualified_name: Fully qualified relationship-type name.

        Returns:
            The relationship type record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        result = self._datahub_api.get_relationship_types(qualified_name=qualified_name)
        resolved = cast(RelationshipType | None, ensure_admin_success(result, missing_is_none=True))
        if resolved is None:
            return None
        return RelationshipTypeRecord(resolved)

    async def get_async(self, *, qualified_name: str) -> RelationshipTypeRecord | None:
        """Asynchronously fetch one relationship type by qualified name.

        Args:
            qualified_name: Fully qualified relationship-type name.

        Returns:
            The relationship type record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        result = await self._datahub_api.get_relationship_types_async(qualified_name=qualified_name)
        resolved = cast(RelationshipType | None, ensure_admin_success(result, missing_is_none=True))
        if resolved is None:
            return None
        return RelationshipTypeRecord(resolved)

    def for_entity_type(
        self,
        *,
        entity_type_name: str,
        other_entity_type_name: str | None = None,
        type_: str | None = None,
    ) -> builtins.list[RelationshipTypeRecord]:
        """Return relationship types connected to one entity type.

        Args:
            entity_type_name: Entity type name to match on either side.
            other_entity_type_name: Optional other endpoint entity type name.
            type_: Optional relationship category/type filter.

        Returns:
            Curated relationship-type records whose ``from`` or ``to`` side matches
            the given entity type name, optionally filtered by the opposite side.

        Raises:
            AdminNotFoundError: When the listing route answers 404.
            AdminOperationError: When the server rejects the listing.
        """
        return [
            relationship_type
            for relationship_type in self.list(type_=type_)
            if entity_type_name
            in {
                relationship_type.from_object_name,
                relationship_type.to_object_name,
            }
            if other_entity_type_name is None
            or relationship_type.other_entity_type_name(entity_type_name) == other_entity_type_name
        ]

    async def for_entity_type_async(
        self,
        *,
        entity_type_name: str,
        other_entity_type_name: str | None = None,
        type_: str | None = None,
    ) -> builtins.list[RelationshipTypeRecord]:
        """Asynchronously return relationship types connected to one entity type.

        Args:
            entity_type_name: Entity type name to match on either side.
            other_entity_type_name: Optional other endpoint entity type name.
            type_: Optional relationship category/type filter.

        Returns:
            Curated relationship-type records whose ``from`` or ``to`` side matches
            the given entity type name, optionally filtered by the opposite side.

        Raises:
            AdminNotFoundError: When the listing route answers 404.
            AdminOperationError: When the server rejects the listing.
        """
        return [
            relationship_type
            for relationship_type in await self.list_async(type_=type_)
            if entity_type_name
            in {
                relationship_type.from_object_name,
                relationship_type.to_object_name,
            }
            if other_entity_type_name is None
            or relationship_type.other_entity_type_name(entity_type_name) == other_entity_type_name
        ]

    def reconstruct(self, *, relationship_type_id: str) -> RelationshipTypeRecord:
        """Reconstruct a relationship type from its stored-object id.

        Args:
            relationship_type_id: Stored-object identifier.

        Returns:
            The reconstructed relationship type record.

        Raises:
            AdminNotFoundError: When no relationship type has that id.
            AdminOperationError: When the server rejects the call.
        """
        result = self._datahub_api.reconstruct_relationship(
            relationship_type_id=relationship_type_id
        )
        return RelationshipTypeRecord(cast(RelationshipType, ensure_admin_success(result)))

    async def reconstruct_async(self, *, relationship_type_id: str) -> RelationshipTypeRecord:
        """Asynchronously reconstruct a relationship type from its stored-object id.

        Args:
            relationship_type_id: Stored-object identifier.

        Returns:
            The reconstructed relationship type record.

        Raises:
            AdminNotFoundError: When no relationship type has that id.
            AdminOperationError: When the server rejects the call.
        """
        result = await self._datahub_api.reconstruct_relationship_async(
            relationship_type_id=relationship_type_id
        )
        return RelationshipTypeRecord(cast(RelationshipType, ensure_admin_success(result)))


def _relationship_types_from_response(
    response: Any, generated_client: Any
) -> builtins.list[RelationshipTypeRecord]:
    """Parse one ``GET /admin/relationships`` answer into relationship-type records.

    Shared by :meth:`RelationshipTypesService.list` and its async twin, which
    differ only in how they send the request.

    Args:
        response: The ``httpx2`` response.
        generated_client: The generated client the request went through; its
            ``raise_on_unexpected_status`` decides whether an undocumented
            status raises.

    Returns:
        Curated relationship-type records.

    Raises:
        AdminNotFoundError: When the route answers 404.
        AdminOperationError: When the server rejects the call, or answers 200
            with a body that is not a relationship type or a list of them.
    """
    action = "listing relationship types"
    if response.status_code == 200:
        try:
            payload = response.json()
        except ValueError as exc:
            raise _malformed_success_error(
                "admin", action, status_code=response.status_code, content=response.content
            ) from exc
        if isinstance(payload, list):
            members: builtins.list[Any] = payload
        elif isinstance(payload, Mapping):
            members = [payload]
        else:
            # This raised with no status at all, so a caller could not
            # tell a shape failure from a transport one.
            raise _malformed_success_error(
                "admin", action, status_code=response.status_code, content=response.content
            )
        records: builtins.list[RelationshipTypeRecord] = []
        dropped = 0
        for item in members:
            if not isinstance(item, Mapping):
                dropped += 1
                continue
            # A member that was an object but did not fit the model
            # raised a bare TypeError with no status.
            try:
                records.append(RelationshipTypeRecord(RelationshipType.from_dict(item)))
            except (AttributeError, KeyError, TypeError, ValueError) as exc:
                raise _malformed_success_error(
                    "admin",
                    action,
                    status_code=response.status_code,
                    content=response.content,
                ) from exc
        if dropped:
            # Members that were not objects vanished without a trace.
            logger.warning(
                "Listing relationship types dropped %d member(s) that were not objects.",
                dropped,
            )
        return records

    # Route through the shared converter so the typed subclass,
    # the server error code and the details survive, like every other
    # admin failure.
    error = _http_status_error(
        "admin", action, status_code=response.status_code, content=response.content
    )
    # A 404 answered two ways, AdminNotFoundError when the body was a
    # SAS error and an empty catalogue when it was not, and with
    # ``raise_on_unexpected_status`` off a 401, 403 or 500 became an empty
    # catalogue in silence, so ``relationships.create`` reported "no
    # relationship type exists" for a permission problem. A 404 is the
    # route's documented not-found answer and is always raised; the other
    # statuses honour the flag, and the empty fallback is logged.
    if response.status_code == 404 or getattr(generated_client, "raise_on_unexpected_status", True):
        raise error
    logger.warning(
        "Listing relationship types answered HTTP %s; returning an empty catalogue "
        "because raise_on_unexpected_status is off. %s",
        response.status_code,
        error,
    )
    return []

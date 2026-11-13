# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read-only facade over Data Hub entity-type metadata."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, TypeVar, cast

from .._generated.datahub.models.entity_type import EntityType
from ..errors import NotFoundError, ValidationError, ensure_datahub_success
from .base import BaseVIEntity

EntityModelT = TypeVar("EntityModelT", bound=BaseVIEntity)


class EntityMetadataFacade:
    """Thin metadata facade over Data Hub stored-object operations.

    Args:
        datahub_api: Generated Data Hub API namespace used for metadata calls.
    """

    def __init__(self, *, datahub_api: Any) -> None:
        """Bind the facade to a generated Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub API namespace used for metadata calls.
        """
        self._datahub_api = datahub_api

    def list_entity_types(self, *, exclude_unauthorized: bool = False) -> list[EntityType]:
        """List entity-type stored objects.

        Args:
            exclude_unauthorized: Whether unauthorized entity types should be omitted.

        Returns:
            Generated entity-type payloads.
        """
        result = ensure_datahub_success(
            self._datahub_api.get_all_stored_objects(exclude_unauthorized=exclude_unauthorized)
        )
        return cast("list[EntityType]", result) or []

    async def list_entity_types_async(
        self,
        *,
        exclude_unauthorized: bool = False,
    ) -> list[EntityType]:
        """Asynchronously list entity-type stored objects.

        Args:
            exclude_unauthorized: Whether unauthorized entity types should be omitted.

        Returns:
            Generated entity-type payloads.
        """
        result = ensure_datahub_success(
            await self._datahub_api.get_all_stored_objects_async(
                exclude_unauthorized=exclude_unauthorized
            )
        )
        return cast("list[EntityType]", result) or []

    def get_entity_type(
        self,
        *,
        name: str | None = None,
        entity_type_id: str | None = None,
        exclude_unauthorized: bool = False,
    ) -> EntityType | None:
        """Fetch one entity type by name or stored-object id.

        Args:
            name: Optional entity type name.
            entity_type_id: Optional stored-object identifier.
            exclude_unauthorized: Whether unauthorized entity types should be omitted.

        Returns:
            The entity-type payload, or ``None`` when it does not exist.

        Raises:
            ValidationError: When neither or both of ``name``/``entity_type_id``
                are provided.
            DocumentOperationError: When the Data Hub call fails.
        """
        if (name is None) == (entity_type_id is None):
            raise ValidationError("Provide exactly one of name or entity_type_id")
        if name is not None:
            result = self._datahub_api.get_stored_object_by_name(
                name=name,
                exclude_unauthorized=exclude_unauthorized,
            )
        else:
            result = self._datahub_api.get_stored_object(
                entity_type_id=entity_type_id,
                exclude_unauthorized=exclude_unauthorized,
            )
        return cast("EntityType | None", ensure_datahub_success(result, missing_is_none=True))

    async def get_entity_type_async(
        self,
        *,
        name: str | None = None,
        entity_type_id: str | None = None,
        exclude_unauthorized: bool = False,
    ) -> EntityType | None:
        """Asynchronously fetch one entity type by name or stored-object id.

        Args:
            name: Optional entity type name.
            entity_type_id: Optional stored-object identifier.
            exclude_unauthorized: Whether unauthorized entity types should be omitted.

        Returns:
            The entity-type payload, or ``None`` when it does not exist.

        Raises:
            ValidationError: When neither or both of ``name``/``entity_type_id``
                are provided.
            DocumentOperationError: When the Data Hub call fails.
        """
        if (name is None) == (entity_type_id is None):
            raise ValidationError("Provide exactly one of name or entity_type_id")
        if name is not None:
            result = await self._datahub_api.get_stored_object_by_name_async(
                name=name,
                exclude_unauthorized=exclude_unauthorized,
            )
        else:
            result = await self._datahub_api.get_stored_object_async(
                entity_type_id=entity_type_id,
                exclude_unauthorized=exclude_unauthorized,
            )
        return cast("EntityType | None", ensure_datahub_success(result, missing_is_none=True))

    def hydrate(
        self,
        model_cls: type[EntityModelT],
        payload: Mapping[str, Any] | BaseVIEntity,
    ) -> EntityModelT:
        """Validate a payload with a handwritten entity model.

        Args:
            model_cls: Handwritten or generated entity model class.
            payload: Raw VI payload or existing entity model.

        Returns:
            The validated entity model instance.
        """
        return model_cls.from_vi_dict(payload)


def filter_entity_types(
    entity_types: Sequence[EntityType],
    *,
    include: Sequence[str] = (),
    exclude: Sequence[str] = (),
) -> list[EntityType]:
    """Filter entity types by include/exclude name lists.

    Args:
        entity_types: Generated entity-type payloads to filter.
        include: Optional entity type names that must be kept.
        exclude: Optional entity type names that must be removed.

    Returns:
        Filtered entity-type payloads in input order.

    Raises:
        ValidationError: When an entity type carries no name.
        NotFoundError: When a name in ``include`` is not among ``entity_types``.
    """
    include_set = set(include)
    exclude_set = set(exclude)

    selected: list[EntityType] = []
    seen_names: set[str] = set()

    for entity_type in entity_types:
        name = getattr(entity_type, "name", None)
        if not isinstance(name, str) or not name:
            raise ValidationError("Entity type is missing a name")
        seen_names.add(name)
        if include_set and name not in include_set:
            continue
        if name in exclude_set:
            continue
        selected.append(entity_type)

    missing = include_set - seen_names
    if missing:
        missing_text = ", ".join(sorted(missing))
        raise NotFoundError(f"Requested entity types were not found: {missing_text}")

    return selected

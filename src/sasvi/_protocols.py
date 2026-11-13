# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Structural protocols for the document and alert surfaces other layers use.

Lets the search and workflow layers depend on the minimal contract of the
documents and alerts services without importing their concrete implementations.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    # Import the concrete result types only under type checking. At runtime,
    # ``sasvi.documents`` / ``sasvi.alerts`` import the search layer (which imports
    # this module), so importing them here for real would form a cycle.
    # ``from __future__ import annotations`` keeps the annotations below as
    # strings, so they are never evaluated at runtime.
    from ._document_runtime_core import JsonPatchOperation
    from .admin import EntityEventItem
    from .alerts import Alert
    from .documents import Document


class DocumentLookupProtocol(Protocol):
    """Protocol for looking up one bound document by type and id."""

    def get(self, *, entity_type_name: str, document_id: str) -> Document | None:
        """Fetch a bound document by entity type and document id.

        Args:
            entity_type_name: VI entity type name.
            document_id: VI document identifier.

        Returns:
            The bound :class:`~sasvi.documents.Document`, or ``None`` when it does
            not exist.
        """
        ...

    async def get_async(self, *, entity_type_name: str, document_id: str) -> Document | None:
        """Asynchronously fetch a bound document by entity type and document id.

        Args:
            entity_type_name: VI entity type name.
            document_id: VI document identifier.

        Returns:
            The bound :class:`~sasvi.documents.Document`, or ``None`` when it does
            not exist.
        """
        ...


@runtime_checkable
class DocumentHandleProtocol(Protocol):
    """What the workflow layer needs from a bound document."""

    # ``sasvi.workflows`` imported ``Document`` to run ``isinstance`` on it, and
    # ``sasvi.documents`` imports ``sasvi.workflows`` to list a document's tasks. The check is
    # structural now, so neither package imports the other at module level.

    @property
    def document_type(self) -> str:
        """Entity type name of the document."""
        ...

    @property
    def document_id(self) -> str:
        """Identifier of the document."""
        ...

    def update(self, mapping: Mapping[str, Any]) -> object:
        """Update document fields from a mapping.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The updated document.
        """
        ...

    async def update_async(self, mapping: Mapping[str, Any]) -> object:
        """Asynchronously update document fields from a mapping.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The updated document.
        """
        ...


@runtime_checkable
class PreparedUpdateProtocol(Protocol):
    """A document whose field update splits into a validation and a write.

    A caller with an irreversible step in between, such as completing a
    workflow task, validates first, takes the step, then writes. A handle that offers
    only ``update`` does not satisfy this protocol, and the caller falls back to
    the one-step update after the irreversible step.
    """

    # A field refused after the completion left the task completed and the document
    # unchanged.

    def prepare_update(self, mapping: Mapping[str, Any]) -> Sequence[JsonPatchOperation]:
        """Validate a field update and build its patch, without writing.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The patch operations for :meth:`apply_update`.
        """
        ...

    def apply_update(self, operations: Sequence[JsonPatchOperation]) -> object:
        """Write the patch built by :meth:`prepare_update`.

        Args:
            operations: Patch operations from :meth:`prepare_update`.

        Returns:
            The updated document.
        """
        ...

    async def prepare_update_async(
        self, mapping: Mapping[str, Any]
    ) -> Sequence[JsonPatchOperation]:
        """Asynchronously validate a field update and build its patch.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The patch operations for :meth:`apply_update_async`.
        """
        ...

    async def apply_update_async(self, operations: Sequence[JsonPatchOperation]) -> object:
        """Asynchronously write the patch built by :meth:`prepare_update_async`.

        Args:
            operations: Patch operations from :meth:`prepare_update_async`.

        Returns:
            The updated document.
        """
        ...


class EntityEventMetadataProtocol(Protocol):
    """What the documents layer needs to read an entity type's event items."""

    # The client injects an implementation from ``sasvi.admin`` into its
    # ``DocumentCollection``, so ``sasvi.documents`` does not import ``sasvi.admin``.

    def location_items(self, entity_type: Any) -> list[EntityEventItem]:
        """Return the configured location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The location event items, empty when none are configured.
        """
        ...

    async def location_items_async(self, entity_type: Any) -> list[EntityEventItem]:
        """Asynchronously return the configured location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The location event items, empty when none are configured.
        """
        ...

    def time_items(self, entity_type: Any) -> list[EntityEventItem]:
        """Return the configured time event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time event items, empty when none are configured.
        """
        ...

    async def time_items_async(self, entity_type: Any) -> list[EntityEventItem]:
        """Asynchronously return the configured time event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time event items, empty when none are configured.
        """
        ...

    def time_location_items(self, entity_type: Any) -> list[EntityEventItem]:
        """Return the configured time-location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time-location event items, empty when none are configured.
        """
        ...

    async def time_location_items_async(self, entity_type: Any) -> list[EntityEventItem]:
        """Asynchronously return the configured time-location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time-location event items, empty when none are configured.
        """
        ...


class AlertLookupProtocol(Protocol):
    """Protocol for looking up one bound alert by id."""

    def get(self, *, alert_id: str) -> Alert | None:
        """Fetch a bound alert by alert id.

        Args:
            alert_id: Alert identifier.

        Returns:
            The bound :class:`~sasvi.alerts.Alert`, or ``None`` when it does not
            exist.
        """
        ...

    async def get_async(self, *, alert_id: str) -> Alert | None:
        """Asynchronously fetch a bound alert by alert id.

        Args:
            alert_id: Alert identifier.

        Returns:
            The bound :class:`~sasvi.alerts.Alert`, or ``None`` when it does not
            exist.
        """
        ...


__all__ = [
    "AlertLookupProtocol",
    "DocumentHandleProtocol",
    "DocumentLookupProtocol",
    "EntityEventMetadataProtocol",
    "PreparedUpdateProtocol",
]

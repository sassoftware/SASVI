# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The entity event metadata the documents layer reads, as an injected provider."""
# ``Document.location_items()``, ``time_items()`` and ``time_location_items()`` built an
# ``EntityTypeRecord`` and a ``SearchTypesService`` through a function-level import of
# ``sasvi.admin``, the edge that kept ``sasvi.documents`` and ``sasvi.admin`` in one import cycle.
# The client now builds this provider and hands it to its ``DocumentCollection``, so the documents
# layer depends on ``EntityEventMetadataProtocol`` and imports nothing from here.

from __future__ import annotations

import builtins
from typing import Any

from ..api import SandAPI
from ._catalog import SearchTypesService
from ._entity_types import EntityEventItem, EntityTypeRecord

__all__ = ["EntityEventMetadataProvider"]


class EntityEventMetadataProvider:
    """Reads the configured event items of an entity type.

    Args:
        sand_api: Generated SAND namespace used to resolve the search type that
            carries the event items. ``None`` leaves the items empty.
    """

    def __init__(self, *, sand_api: SandAPI | None = None) -> None:
        """Bind the provider to a SAND namespace.

        Args:
            sand_api: Generated SAND namespace, or ``None`` when the client has
                none.
        """
        self._search_types = SearchTypesService(sand_api=sand_api) if sand_api is not None else None

    def _record(self, entity_type: Any) -> EntityTypeRecord:
        # The search type is read here, the one request behind the event items,
        # and handed to the record's memo, so the async twin can await the same
        # read and leave the record's item parsing free of I/O.
        record = EntityTypeRecord(entity_type, search_types_service=self._search_types)
        if self._search_types is not None and record.name is not None:
            search_type = self._search_types.get(name=record.name)
            record._memo("search_type", lambda: search_type)
        return record

    async def _record_async(self, entity_type: Any) -> EntityTypeRecord:
        record = EntityTypeRecord(entity_type, search_types_service=self._search_types)
        if self._search_types is not None and record.name is not None:
            search_type = await self._search_types.get_async(name=record.name)
            record._memo("search_type", lambda: search_type)
        return record

    def location_items(self, entity_type: Any) -> builtins.list[EntityEventItem]:
        """Return the configured location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The location event items, empty when none are configured.
        """
        return self._record(entity_type).location_items()

    async def location_items_async(self, entity_type: Any) -> builtins.list[EntityEventItem]:
        """Asynchronously return the configured location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The location event items, empty when none are configured.
        """
        return (await self._record_async(entity_type)).location_items()

    def time_items(self, entity_type: Any) -> builtins.list[EntityEventItem]:
        """Return the configured time event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time event items, empty when none are configured.
        """
        return self._record(entity_type).time_items()

    async def time_items_async(self, entity_type: Any) -> builtins.list[EntityEventItem]:
        """Asynchronously return the configured time event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time event items, empty when none are configured.
        """
        return (await self._record_async(entity_type)).time_items()

    def time_location_items(self, entity_type: Any) -> builtins.list[EntityEventItem]:
        """Return the configured time-location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time-location event items, empty when none are configured.
        """
        return self._record(entity_type).time_location_items()

    async def time_location_items_async(self, entity_type: Any) -> builtins.list[EntityEventItem]:
        """Asynchronously return the configured time-location event items of an entity type.

        Args:
            entity_type: Generated entity-type payload.

        Returns:
            The time-location event items, empty when none are configured.
        """
        return (await self._record_async(entity_type)).time_location_items()

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship links of a bound top-level document.

Listing a document's links takes up to three strategies, tried in order: the
per-type link counts, the relationship-type catalogue, and an untyped read. The
class below sends the requests and picks the strategy. The functions above it
are the pure parts: reading a link payload, deduplicating links, matching
catalogue entries to the document, and synthesizing the link a heterogeneous
relationship type implies.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from typing import Any, cast

from ._document_runtime_metadata import DocumentRuntimeError, _document_label, _field_values
from ._document_runtime_state import DocumentRuntimeState
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.relationship_link import RelationshipLink
from ._generated.datahub.models.relationship_type import RelationshipType
from ._generated.datahub.types import UNSET, Unset
from ._relationship_types import RelationshipTypesService
from .errors import (
    AdminOperationError,
    DocumentNotFoundError,
    DocumentOperationError,
    MalformedResponseError,
    ensure_datahub_success,
)

logger = logging.getLogger(__name__)


def _untyped_links(payload: Any, *, start: int, limit: int) -> list[RelationshipLink]:
    """Read the links an untyped link query returned.

    The untyped query answers a collection, a bare list or one link. The
    collection and the list are sliced to ``start``/``limit``; one link is not.

    Args:
        payload: The decoded response body.
        start: Zero-based offset into the links.
        limit: Largest number of links to return.

    Returns:
        The links, empty when the body is neither shape.
    """
    if isinstance(payload, dict):
        raw_items = payload.get("items")
        if isinstance(raw_items, list):
            return [
                RelationshipLink.from_dict(item)
                for item in raw_items[start : start + limit]
                if isinstance(item, dict)
            ]
        return [RelationshipLink.from_dict(payload)]
    if isinstance(payload, list):
        return [
            RelationshipLink.from_dict(item)
            for item in payload[start : start + limit]
            if isinstance(item, dict)
        ]
    return []


def _typed_links(payload: Any) -> list[RelationshipLink]:
    """Read the links a query for one relationship type returned.

    Args:
        payload: The decoded response body: a collection or one link.

    Returns:
        Every link in the body, empty when the body is not an object.
    """
    if not isinstance(payload, dict):
        return []
    raw_items = payload.get("items")
    if isinstance(raw_items, list):
        return [RelationshipLink.from_dict(item) for item in raw_items if isinstance(item, dict)]
    return [RelationshipLink.from_dict(payload)]


def _relationship_link_key(link: RelationshipLink) -> tuple[str, str, str, str, str]:
    """Return the key two copies of one link share.

    Args:
        link: A relationship link.

    Returns:
        The link's id when it has one, else its type and both endpoints.
    """
    link_id = getattr(link, "id", UNSET)
    if isinstance(link_id, str) and link_id:
        return ("id", link_id, "", "", "")
    return (
        cast(str, getattr(link, "relationship_type_name", "") or ""),
        cast(str, getattr(link, "from_object_type_name", "") or ""),
        cast(str, getattr(link, "from_object_id", "") or ""),
        cast(str, getattr(link, "to_object_type_name", "") or ""),
        cast(str, getattr(link, "to_object_id", "") or ""),
    )


def _relationship_type_specs(
    definitions: Sequence[Mapping[str, Any]], document_type: str
) -> list[tuple[str, str]]:
    """Pick the relationship types that can link a document of ``document_type``.

    Args:
        definitions: Relationship-type catalogue entries.
        document_type: Entity type name of the document.

    Returns:
        One ``(relationship name, from-type)`` pair per matching type, in
        catalogue order, without repeats.
    """
    specs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in definitions:
        relationship_name = item.get("name")
        from_type = item.get("fromObjectName")
        to_type = item.get("toObjectName")
        if not isinstance(relationship_name, str) or not relationship_name:
            continue
        if not isinstance(from_type, str) or not from_type:
            continue
        if document_type == from_type:
            spec = (relationship_name, from_type)
        elif isinstance(to_type, str) and document_type == to_type:
            spec = (relationship_name, from_type)
        else:
            continue
        if spec in seen:
            continue
        seen.add(spec)
        specs.append(spec)
    return specs


def _relationship_type_definition(
    definitions: Sequence[dict[str, Any]],
    *,
    relationship_name: str,
    relationship_qualified_name: str | None,
    from_type: str,
) -> dict[str, Any] | None:
    """Find the catalogue entry for one relationship type.

    Args:
        definitions: Relationship-type catalogue entries.
        relationship_name: Name of the relationship type.
        relationship_qualified_name: Qualified name, which wins when it matches.
        from_type: Entity type name the relationship starts from.

    Returns:
        The first matching entry, or ``None``.
    """
    for item in definitions:
        if relationship_qualified_name and item.get("qualifiedName") == relationship_qualified_name:
            return item
        if item.get("name") == relationship_name and item.get("fromObjectName") == from_type:
            return item
    return None


def _synthesized_links(
    definition: Mapping[str, Any],
    *,
    relationship_name: str,
    document_type: str,
    document_id: str,
    snapshot: EnrichedDocument,
) -> list[RelationshipLink]:
    """Build the link a heterogeneous relationship type implies for a document.

    A heterogeneous type stores its target in two of the source document's
    fields: the target id in the join-key field and the target's entity type in
    another. No link record exists, so the link is built from those fields.

    Args:
        definition: The relationship type's catalogue entry.
        relationship_name: Name of the relationship type.
        document_type: Entity type name of the source document.
        document_id: Identifier of the source document.
        snapshot: The source document, whose fields name the target.

    Returns:
        The one implied link, or an empty list when the type is not
        heterogeneous from ``document_type`` or the fields name no target.
    """
    join_key = definition.get("joinKeyFieldName")
    target_type_field = definition.get("toObjectTypeFieldName")
    from_object_name = definition.get("fromObjectName")
    if (
        not isinstance(join_key, str)
        or not join_key
        or not isinstance(target_type_field, str)
        or not target_type_field
        or from_object_name != document_type
    ):
        return []
    field_values = _field_values(snapshot)
    target_id = field_values.get(join_key)
    target_type = field_values.get(target_type_field)
    if not isinstance(target_id, str) or not target_id:
        return []
    if not isinstance(target_type, str) or not target_type:
        return []
    return [
        RelationshipLink(
            relationship_type_name=relationship_name,
            relationship_type_label=cast(str | Unset, definition.get("label", UNSET)),
            qualified_type_name=cast(
                str | Unset,
                definition.get("qualifiedName", definition.get("qualified_name", UNSET)),
            ),
            from_object_type_name=document_type,
            from_object_id=document_id,
            from_object_display_label=_document_label(snapshot) or UNSET,
            to_object_type_name=target_type,
            to_object_id=target_id,
            type_="DocumentLink",
        )
    ]


def _normalize_relationship_link(body: Any) -> RelationshipLink:
    """Turn a caller's relationship payload into a link typed ``DocumentLink``.

    Args:
        body: A generated relationship link or a raw payload dict.

    Returns:
        The link, with ``DocumentLink`` as its type when it had none. A
        generated link is updated in place and returned.

    Raises:
        DocumentOperationError: If ``body`` is neither shape.
    """
    if isinstance(body, RelationshipLink):
        if getattr(body, "type_", UNSET) is UNSET:
            body.type_ = "DocumentLink"
        return body
    if isinstance(body, dict):
        payload = dict(body)
        payload.setdefault("@type", "DocumentLink")
        return RelationshipLink.from_dict(payload)
    raise DocumentRuntimeError("Relationship body must be a RelationshipLink or dict payload")


class DocumentRelationshipOperations(DocumentRuntimeState):
    """Relationship-link operations of a bound top-level document."""

    def list_relationships(
        self,
        *,
        start: int = 0,
        limit: int = 100,
        relationship_name: str | None = None,
    ) -> list[RelationshipLink]:
        """List relationship links connected to the current document.

        Every link is read from the service first; ``start`` and ``limit``
        then slice that list on the client. They bound what is returned, not
        what is requested, and no total is reported.

        Args:
            start: Zero-based offset into the links read, applied client-side.
            limit: Largest number of links to return from that offset.
            relationship_name: Optional relationship type name filter.

        Returns:
            Generated relationship-link payloads.
        """
        count_items = self._relationship_link_count_items()
        if count_items:
            return self._list_relationships_from_counts(
                count_items,
                relationship_name=relationship_name,
                start=start,
                limit=limit,
            )

        if relationship_name is None:
            return self._list_relationships_for_all_types(start=start, limit=limit)
        # Apply the same start/limit slice the other branches honor — otherwise a
        # filtered paged query silently returns every link of that type from
        # offset 0.
        typed = self._list_relationships_for_type(
            relationship_name=relationship_name,
            from_type=self.document_type,
        )
        return typed[start : start + limit]

    async def list_relationships_async(
        self,
        *,
        start: int = 0,
        limit: int = 100,
        relationship_name: str | None = None,
    ) -> list[RelationshipLink]:
        """Asynchronously list relationship links connected to the current document.

        Every link is read from the service first; ``start`` and ``limit``
        then slice that list on the client, as in :meth:`list_relationships`.

        Args:
            start: Zero-based offset into the links read, applied client-side.
            limit: Largest number of links to return from that offset.
            relationship_name: Optional relationship type name filter.

        Returns:
            Generated relationship-link payloads.
        """
        count_items = await self._relationship_link_count_items_async()
        if count_items:
            return await self._list_relationships_from_counts_async(
                count_items,
                relationship_name=relationship_name,
                start=start,
                limit=limit,
            )

        if relationship_name is None:
            return await self._list_relationships_for_all_types_async(start=start, limit=limit)
        # Apply the same start/limit slice the other branches honor — otherwise a
        # filtered paged query silently returns every link of that type from
        # offset 0.
        typed = await self._list_relationships_for_type_async(
            relationship_name=relationship_name,
            from_type=self.document_type,
        )
        return typed[start : start + limit]

    def _list_relationships_for_all_types(
        self,
        *,
        start: int = 0,
        limit: int = 100,
    ) -> list[RelationshipLink]:
        relationship_specs = _relationship_type_specs(
            self._relationship_type_definitions(), self.document_type
        )
        if not relationship_specs:
            return self._list_relationships_untyped(start=start, limit=limit)

        links: list[RelationshipLink] = []
        seen_ids: set[str] = set()
        for relationship_name, from_type in relationship_specs:
            for link in self._list_relationships_for_type(
                relationship_name=relationship_name,
                from_type=from_type,
            ):
                link_id = getattr(link, "id", UNSET)
                if isinstance(link_id, str) and link_id:
                    if link_id in seen_ids:
                        continue
                    seen_ids.add(link_id)
                links.append(link)
        return links[start : start + limit]

    async def _list_relationships_for_all_types_async(
        self,
        *,
        start: int = 0,
        limit: int = 100,
    ) -> list[RelationshipLink]:
        relationship_specs = _relationship_type_specs(
            await self._relationship_type_definitions_async(), self.document_type
        )
        if not relationship_specs:
            return await self._list_relationships_untyped_async(start=start, limit=limit)

        links: list[RelationshipLink] = []
        seen_ids: set[str] = set()
        for relationship_name, from_type in relationship_specs:
            for link in await self._list_relationships_for_type_async(
                relationship_name=relationship_name,
                from_type=from_type,
            ):
                link_id = getattr(link, "id", UNSET)
                if isinstance(link_id, str) and link_id:
                    if link_id in seen_ids:
                        continue
                    seen_ids.add(link_id)
                links.append(link)
        return links[start : start + limit]

    def _list_relationships_untyped(
        self,
        *,
        start: int = 0,
        limit: int = 100,
    ) -> list[RelationshipLink]:
        response = cast(
            Any,
            self.datahub_api.get_relationship_link_or_links_detailed(
                field_entity_id=self.document_id,
                field_entity_type_name=self.document_type,
                field_include_entity_labels=UNSET,
                include_entity_labels=UNSET,
            ),
        )
        parsed = ensure_datahub_success(response.parsed, missing_is_none=True)
        if parsed is None and int(getattr(response, "status_code", 200)) == 404:
            return []
        return _untyped_links(
            json.loads(response.content.decode("utf-8")), start=start, limit=limit
        )

    async def _list_relationships_untyped_async(
        self,
        *,
        start: int = 0,
        limit: int = 100,
    ) -> list[RelationshipLink]:
        response = cast(
            Any,
            await self.datahub_api.get_relationship_link_or_links_detailed_async(
                field_entity_id=self.document_id,
                field_entity_type_name=self.document_type,
                field_include_entity_labels=UNSET,
                include_entity_labels=UNSET,
            ),
        )
        parsed = ensure_datahub_success(response.parsed, missing_is_none=True)
        if parsed is None and int(getattr(response, "status_code", 200)) == 404:
            return []
        return _untyped_links(
            json.loads(response.content.decode("utf-8")), start=start, limit=limit
        )

    def _list_relationships_from_counts(
        self,
        count_items: Sequence[Any],
        *,
        relationship_name: str | None,
        start: int,
        limit: int,
    ) -> list[RelationshipLink]:
        links: list[RelationshipLink] = []
        seen_keys: set[tuple[str, str, str, str, str]] = set()

        for item in count_items:
            name = getattr(item, "relationship_name", UNSET)
            from_type = getattr(item, "from_entity_type_name", UNSET)
            link_count = getattr(item, "link_count", UNSET)
            if not isinstance(name, str) or not name:
                continue
            if relationship_name is not None and name != relationship_name:
                continue
            if not isinstance(from_type, str) or not from_type:
                continue
            if isinstance(link_count, int) and link_count <= 0:
                continue

            resolved = self._list_relationships_for_type(
                relationship_name=name,
                from_type=from_type,
            )
            if not resolved:
                resolved = self._synthesize_heterogeneous_relationships(
                    relationship_name=name,
                    relationship_qualified_name=getattr(item, "relationship_qualified_name", UNSET),
                    from_type=from_type,
                )
            for link in resolved:
                key = _relationship_link_key(link)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                links.append(link)

        return links[start : start + limit]

    async def _list_relationships_from_counts_async(
        self,
        count_items: Sequence[Any],
        *,
        relationship_name: str | None,
        start: int,
        limit: int,
    ) -> list[RelationshipLink]:
        links: list[RelationshipLink] = []
        seen_keys: set[tuple[str, str, str, str, str]] = set()

        for item in count_items:
            name = getattr(item, "relationship_name", UNSET)
            from_type = getattr(item, "from_entity_type_name", UNSET)
            link_count = getattr(item, "link_count", UNSET)
            if not isinstance(name, str) or not name:
                continue
            if relationship_name is not None and name != relationship_name:
                continue
            if not isinstance(from_type, str) or not from_type:
                continue
            if isinstance(link_count, int) and link_count <= 0:
                continue

            resolved = await self._list_relationships_for_type_async(
                relationship_name=name,
                from_type=from_type,
            )
            if not resolved:
                resolved = await self._synthesize_heterogeneous_relationships_async(
                    relationship_name=name,
                    relationship_qualified_name=getattr(item, "relationship_qualified_name", UNSET),
                    from_type=from_type,
                )
            for link in resolved:
                key = _relationship_link_key(link)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                links.append(link)

        return links[start : start + limit]

    def _relationship_link_count_items(self) -> list[Any]:
        if not hasattr(self.datahub_api, "get_count_links"):
            return []
        try:
            result = ensure_datahub_success(
                self.datahub_api.get_count_links(
                    entity_type_name=self.document_type,
                    entity_id=self.document_id,
                    accept_item="application/vnd.sas.investigation.link.count",
                )
            )
        except (AttributeError, DocumentOperationError) as exc:
            # The listing fell back to another enumeration strategy
            # (typed specs, then untyped) with no log line, so a permission
            # problem on the count route was invisible.
            logger.warning(
                "Reading the link counts of %s/%s failed (%s); listing relationships "
                "from the relationship-type catalogue instead.",
                self.document_type,
                self.document_id,
                exc,
            )
            return []
        if result is None:
            return []
        items = getattr(result, "items", UNSET)
        if items is UNSET or not isinstance(items, Sequence):
            return []
        return list(items)

    async def _relationship_link_count_items_async(self) -> list[Any]:
        if not hasattr(self.datahub_api, "get_count_links"):
            return []
        try:
            result = ensure_datahub_success(
                await self.datahub_api.get_count_links_async(
                    entity_type_name=self.document_type,
                    entity_id=self.document_id,
                    accept_item="application/vnd.sas.investigation.link.count",
                )
            )
        except (AttributeError, DocumentOperationError) as exc:
            # The listing fell back to another enumeration strategy
            # (typed specs, then untyped) with no log line, so a permission
            # problem on the count route was invisible.
            logger.warning(
                "Reading the link counts of %s/%s failed (%s); listing relationships "
                "from the relationship-type catalogue instead.",
                self.document_type,
                self.document_id,
                exc,
            )
            return []
        if result is None:
            return []
        items = getattr(result, "items", UNSET)
        if items is UNSET or not isinstance(items, Sequence):
            return []
        return list(items)

    def _list_relationships_for_type(
        self,
        *,
        relationship_name: str,
        from_type: str,
    ) -> list[RelationshipLink]:
        response = cast(
            Any,
            self.datahub_api.get_relationship_link_or_links_detailed(
                field_relationship_name=relationship_name,
                field_from_entity_type_name=from_type,
                field_entity_id=self.document_id,
                field_entity_type_name=self.document_type,
                field_include_entity_labels=UNSET,
                include_entity_labels=UNSET,
            ),
        )
        parsed = ensure_datahub_success(response.parsed, missing_is_none=True)
        if parsed is None and int(getattr(response, "status_code", 200)) == 404:
            return []
        return _typed_links(json.loads(response.content.decode("utf-8")))

    async def _list_relationships_for_type_async(
        self,
        *,
        relationship_name: str,
        from_type: str,
    ) -> list[RelationshipLink]:
        response = cast(
            Any,
            await self.datahub_api.get_relationship_link_or_links_detailed_async(
                field_relationship_name=relationship_name,
                field_from_entity_type_name=from_type,
                field_entity_id=self.document_id,
                field_entity_type_name=self.document_type,
                field_include_entity_labels=UNSET,
                include_entity_labels=UNSET,
            ),
        )
        parsed = ensure_datahub_success(response.parsed, missing_is_none=True)
        if parsed is None and int(getattr(response, "status_code", 200)) == 404:
            return []
        return _typed_links(json.loads(response.content.decode("utf-8")))

    def _synthesize_heterogeneous_relationships(
        self,
        *,
        relationship_name: str,
        relationship_qualified_name: Any,
        from_type: str,
    ) -> list[RelationshipLink]:
        definition = _relationship_type_definition(
            self._relationship_type_definitions(),
            relationship_name=relationship_name,
            relationship_qualified_name=(
                cast(str, relationship_qualified_name)
                if isinstance(relationship_qualified_name, str)
                else None
            ),
            from_type=from_type,
        )
        if definition is None:
            return []
        return _synthesized_links(
            definition,
            relationship_name=relationship_name,
            document_type=self.document_type,
            document_id=self.document_id,
            snapshot=self.snapshot,
        )

    async def _synthesize_heterogeneous_relationships_async(
        self,
        *,
        relationship_name: str,
        relationship_qualified_name: Any,
        from_type: str,
    ) -> list[RelationshipLink]:
        definition = _relationship_type_definition(
            await self._relationship_type_definitions_async(),
            relationship_name=relationship_name,
            relationship_qualified_name=(
                cast(str, relationship_qualified_name)
                if isinstance(relationship_qualified_name, str)
                else None
            ),
            from_type=from_type,
        )
        if definition is None:
            return []
        return _synthesized_links(
            definition,
            relationship_name=relationship_name,
            document_type=self.document_type,
            document_id=self.document_id,
            snapshot=self.snapshot,
        )

    def _relationship_type_definitions(self) -> list[dict[str, Any]]:
        # This was a second, hand-rolled read of /admin/relationships
        # that returned an empty catalogue on any status, a policy that had
        # already drifted from RelationshipTypesService.list(). One parser now.
        try:
            records = RelationshipTypesService(datahub_api=self.datahub_api).list(type_="LINK")
        except (AdminOperationError, MalformedResponseError) as exc:
            # A user without rights to the catalogue silently got the
            # untyped enumeration; the fallback is now logged.
            logger.warning(
                "Listing relationship types for %s/%s failed (HTTP %s: %s); listing "
                "relationships without the catalogue instead.",
                self.document_type,
                self.document_id,
                exc.status_code,
                exc,
            )
            return []
        return [
            cast(dict[str, Any], cast(RelationshipType, record.raw).to_dict()) for record in records
        ]

    async def _relationship_type_definitions_async(self) -> list[dict[str, Any]]:
        # This was a second, hand-rolled read of /admin/relationships
        # that returned an empty catalogue on any status, a policy that had
        # already drifted from RelationshipTypesService.list(). One parser now.
        try:
            records = await RelationshipTypesService(datahub_api=self.datahub_api).list_async(
                type_="LINK"
            )
        except (AdminOperationError, MalformedResponseError) as exc:
            # A user without rights to the catalogue silently got the
            # untyped enumeration; the fallback is now logged.
            logger.warning(
                "Listing relationship types for %s/%s failed (HTTP %s: %s); listing "
                "relationships without the catalogue instead.",
                self.document_type,
                self.document_id,
                exc.status_code,
                exc,
            )
            return []
        return [
            cast(dict[str, Any], cast(RelationshipType, record.raw).to_dict()) for record in records
        ]

    def create_relationship(self, *, body: object) -> RelationshipLink:
        """Create one relationship link from a raw or generated payload.

        Args:
            body: Relationship payload accepted by the Data Hub endpoint.

        Returns:
            The created relationship-link payload.
        """
        self.assert_mutable("update")
        normalized = _normalize_relationship_link(body)
        created = ensure_datahub_success(
            self.datahub_api.create_new_internal_relationship_link(body=normalized)
        )
        if created is None:
            raise DocumentRuntimeError("Relationship create returned no payload")
        return cast(RelationshipLink, created)

    async def create_relationship_async(self, *, body: object) -> RelationshipLink:
        """Asynchronously create one relationship link from a raw or generated payload.

        Args:
            body: Relationship payload accepted by the Data Hub endpoint.

        Returns:
            The created relationship-link payload.
        """
        await self.assert_mutable_async("update")
        normalized = _normalize_relationship_link(body)
        created = ensure_datahub_success(
            await self.datahub_api.create_new_internal_relationship_link_async(body=normalized)
        )
        if created is None:
            raise DocumentRuntimeError("Relationship create returned no payload")
        return cast(RelationshipLink, created)

    def _assert_link_belongs(self, link: RelationshipLink) -> None:
        """Raise unless the current document is one endpoint of ``link``."""
        matches_from = (
            getattr(link, "from_object_type_name", UNSET) == self.document_type
            and getattr(link, "from_object_id", UNSET) == self.document_id
        )
        matches_to = (
            getattr(link, "to_object_type_name", UNSET) == self.document_type
            and getattr(link, "to_object_id", UNSET) == self.document_id
        )
        if not (matches_from or matches_to):
            link_id = getattr(link, "id", None)
            raise DocumentRuntimeError(
                f"Relationship link {link_id!r} does not belong to "
                f"{self.document_type!r}/{self.document_id!r}"
            )

    def get_owned_relationship(self, *, relationship_link_id: str) -> RelationshipLink:
        """Fetch one relationship link and verify it touches the current document.

        Args:
            relationship_link_id: Relationship-link identifier.

        Returns:
            The generated relationship-link payload.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentRuntimeError: If neither of the link's endpoints is the
                current document.
        """
        relationship = ensure_datahub_success(
            self.datahub_api.get_relationship_link(
                field_id=relationship_link_id,
                field_include_display_label=True,
            ),
            missing_is_none=True,
        )
        if not isinstance(relationship, RelationshipLink):
            # A missing link must stay a DocumentNotFoundError so bound
            # doc.relationships.* callers can tell "gone" from "not yours" or a
            # server failure, matching the root relationships service.
            raise DocumentNotFoundError(
                f"Relationship link {relationship_link_id!r} was not found", status_code=404
            )
        self._assert_link_belongs(relationship)
        return relationship

    async def get_owned_relationship_async(self, *, relationship_link_id: str) -> RelationshipLink:
        """Asynchronously fetch one relationship link and verify its ownership.

        Args:
            relationship_link_id: Relationship-link identifier.

        Returns:
            The generated relationship-link payload.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentRuntimeError: If neither of the link's endpoints is the
                current document.
        """
        relationship = ensure_datahub_success(
            await self.datahub_api.get_relationship_link_async(
                field_id=relationship_link_id,
                field_include_display_label=True,
            ),
            missing_is_none=True,
        )
        if not isinstance(relationship, RelationshipLink):
            # A missing link must stay a DocumentNotFoundError so bound
            # doc.relationships.* callers can tell "gone" from "not yours" or a
            # server failure, matching the root relationships service.
            raise DocumentNotFoundError(
                f"Relationship link {relationship_link_id!r} was not found", status_code=404
            )
        self._assert_link_belongs(relationship)
        return relationship

    def delete_relationship(self, *, relationship_link_id: str) -> None:
        """Delete one relationship link by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentRuntimeError: If the link does not touch the current document.
        """
        self.assert_mutable("update")
        self.get_owned_relationship(relationship_link_id=relationship_link_id)
        ensure_datahub_success(
            self.datahub_api.delete_relationship_link(field_id=relationship_link_id)
        )

    async def delete_relationship_async(self, *, relationship_link_id: str) -> None:
        """Asynchronously delete one relationship link by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentRuntimeError: If the link does not touch the current document.
        """
        await self.assert_mutable_async("update")
        await self.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        ensure_datahub_success(
            await self.datahub_api.delete_relationship_link_async(field_id=relationship_link_id)
        )

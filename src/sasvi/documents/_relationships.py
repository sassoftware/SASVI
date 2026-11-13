# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Create, read, edit, and audit relationships between Data Hub documents.

Provides the ``RelationshipCreateInput`` and ``RelationshipLinkUpdate`` payload
dataclasses and the ``DocumentRelationshipsService`` helper used by the
documents feature layer to create typed relationships, query the relationship
types valid between documents, edit a link, and read its version and action
history.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.datahub.models.action import Action
from .._generated.datahub.models.action_summary import ActionSummary
from .._generated.datahub.models.relationship_link import RelationshipLink
from .._generated.datahub.models.sas_error import SasError
from .._generated.datahub.models.version import Version
from .._generated.datahub.models.version_summary import VersionSummary
from .._generated.datahub.types import UNSET, Response, Unset

# A plain import. The reader was in sasvi.admin, which made this a
# function-level import that closed the documents/admin cycle.
from .._relationship_types import RelationshipTypeRecord, RelationshipTypesService
from .._service_utils import Page, bind_page, paginate, paginate_async
from .._typing import JsonObject
from ..errors import DocumentNotFoundError, DocumentOperationError, ensure_datahub_success
from ..handles import raw_get, raw_to_python
from ._history import _action_type_query
from ._wrappers import (
    ActionRecord,
    ActionSummaryRecord,
    RelationshipLinkRecord,
    VersionRecord,
    VersionSummaryRecord,
)

if TYPE_CHECKING:
    from ..api import DatahubAPI
    from ..types import ActionType

logger = logging.getLogger(__name__)


def _normalize_datetime_value(value: datetime | str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return value


@dataclass(frozen=True)
class _NormalizedDocumentRef:
    document_type: str
    document_id: str
    label: str | None = None

    def to_dict(self) -> JsonObject:
        """Return the normalized document reference as a JSON-serializable mapping."""
        return {
            "document_type": self.document_type,
            "document_id": self.document_id,
            "label": self.label,
        }


def _normalize_document_ref(value: Any) -> _NormalizedDocumentRef:
    if isinstance(value, tuple) and len(value) == 2:
        return _NormalizedDocumentRef(document_type=str(value[0]), document_id=str(value[1]))

    candidates: list[tuple[str | None, str | None]] = [
        (
            cast(str | None, getattr(value, "document_type", None)),
            cast(str | None, getattr(value, "document_id", None)),
        ),
        (
            cast(str | None, getattr(value, "entity_type_name", None)),
            cast(str | None, getattr(value, "document_id", None)),
        ),
        (
            cast(str | None, getattr(value, "type", None)),
            cast(str | None, getattr(value, "id", None)),
        ),
        (
            cast(str | None, getattr(value, "child_type", None)),
            cast(str | None, getattr(value, "child_id", None)),
        ),
    ]
    for document_type, document_id in candidates:
        if isinstance(document_type, str) and document_id is not None:
            return _NormalizedDocumentRef(
                document_type=document_type,
                document_id=str(document_id),
                label=cast(str | None, getattr(value, "label", None)),
            )
    raise DocumentOperationError(
        "Document reference must be a bound document, a (type, id) tuple, "
        "or an object exposing document-like identifier attributes"
    )


def _relationship_field_values_payload(field_values: Any | None) -> dict[str, Any] | None:
    if field_values is None:
        return None
    payload = raw_to_python(field_values)
    if isinstance(payload, Mapping):
        return cast(dict[str, Any], dict(payload))
    raise DocumentOperationError("Relationship field_values must be a mapping-like payload")


def _relationship_choices(candidates: list[RelationshipTypeRecord]) -> str:
    return ", ".join(
        sorted({
            cast(str, relationship.qualified_name or relationship.name or "<unnamed>")
            for relationship in candidates
        })
    )


@dataclass(frozen=True)
class RelationshipCreateInput:
    """Curated relationship-create helper payload."""

    from_document: Any
    to_document: Any
    relationship: str | None = None
    field_values: Any | None = None
    valid_from: datetime | str | None = None
    valid_to: datetime | str | None = None
    _resolved_payload: JsonObject | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        """Keep a private copy of the field values."""
        # The builder held the caller's mapping by reference, so an edit
        # made after construction changed what was sent. The search and alert
        # builders already took their own copies; these two were not covered.
        if self.field_values is not None:
            object.__setattr__(self, "field_values", raw_to_python(self.field_values))

    def to_dict(self) -> JsonObject:
        """Return the create input as a normalized, JSON-serializable mapping.

        Endpoint and datetime fields are normalized (document refs flattened,
        datetimes rendered to wire strings); use this for logging or previews.

        Returns:
            The relationship-create payload as plain Python types.
        """
        return {
            "from_document": _normalize_document_ref(self.from_document).to_dict(),
            "to_document": _normalize_document_ref(self.to_document).to_dict(),
            "relationship": self.relationship,
            "field_values": raw_to_python(self.field_values),
            "valid_from": _normalize_datetime_value(self.valid_from),
            "valid_to": _normalize_datetime_value(self.valid_to),
        }

    def raw_dict(self) -> JsonObject:
        """Return the exact wire payload resolved for this relationship.

        Returns:
            The generated relationship payload as plain Python types.

        Raises:
            DocumentOperationError: If the input has not yet been resolved to a
                concrete wire payload (call it via the service, which resolves the
                relationship type before sending).
        """
        if self._resolved_payload is None:
            raise DocumentOperationError(
                "RelationshipCreateInput.raw_dict() requires a resolved relationship payload"
            )
        return cast(JsonObject, raw_to_python(self._resolved_payload))

    def _with_resolved_payload(self, payload: JsonObject) -> RelationshipCreateInput:
        return RelationshipCreateInput(
            from_document=self.from_document,
            to_document=self.to_document,
            relationship=self.relationship,
            field_values=self.field_values,
            valid_from=self.valid_from,
            valid_to=self.valid_to,
            _resolved_payload=payload,
        )


@dataclass(frozen=True, slots=True)
class RelationshipLinkUpdate:
    """Partial edit of a relationship link.

    Every field defaults to ``None``, meaning "leave unchanged". ``field_values``
    are merged onto the link's existing values field by field. Clearing a
    validity bound is not expressible here; send a full payload through
    ``update(body=...)`` for that.

    Args:
        field_values: Relationship field values to set, keyed by field name.
        valid_from: New validity start as a ``datetime`` or ISO-8601 string.
        valid_to: New validity end as a ``datetime`` or ISO-8601 string.
    """

    field_values: Mapping[str, Any] | None = None
    valid_from: datetime | str | None = None
    valid_to: datetime | str | None = None

    def __post_init__(self) -> None:
        """Keep a private copy of the field values."""
        # See RelationshipCreateInput.
        if self.field_values is not None:
            object.__setattr__(
                self, "field_values", _relationship_field_values_payload(self.field_values)
            )

    def to_dict(self) -> JsonObject:
        """Return the update in constructor shape with datetimes rendered.

        Returns:
            The update as plain Python types, ``None`` for untouched fields.
        """
        return {
            "field_values": raw_to_python(self.field_values),
            "valid_from": _normalize_datetime_value(self.valid_from),
            "valid_to": _normalize_datetime_value(self.valid_to),
        }

    def raw_dict(self) -> JsonObject:
        """Return the camelCase wire fragment this update merges onto the link.

        Returns:
            Only the fields being changed, in wire naming (``fieldValues``,
            ``validFrom``, ``validTo``).
        """
        fragment: JsonObject = {}
        field_values = _relationship_field_values_payload(self.field_values)
        if field_values is not None:
            fragment["fieldValues"] = field_values
        valid_from = _normalize_datetime_value(self.valid_from)
        if valid_from is not None:
            fragment["validFrom"] = valid_from
        valid_to = _normalize_datetime_value(self.valid_to)
        if valid_to is not None:
            fragment["validTo"] = valid_to
        return fragment

    def is_empty(self) -> bool:
        """Return whether the update changes nothing."""
        return self.field_values is None and self.valid_from is None and self.valid_to is None


class DocumentRelationshipsService:
    """Root helper for creating, discovering, editing, and auditing document relationships.

    Links are addressed by id, mirroring ``attachments.get/delete``. Edits go
    through ``PUT /links/{id}`` as a read-modify-write guarded by the link's
    ETag; there is no ``patch()`` because the generated PATCH binding is broken
    (see ``website/docs/Contributing/Upstream-Spec-Issues.md``).
    """

    def __init__(self, *, datahub_api: DatahubAPI) -> None:
        """Bind the service to a Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub client namespace used to create and
                query relationships and to resolve relationship types.
        """
        self._datahub_api = datahub_api
        self._relationship_types = RelationshipTypesService(datahub_api=datahub_api)

    # -- discovery -----------------------------------------------------------

    def between(
        self,
        *,
        from_document: Any,
        to_document: Any,
    ) -> list[RelationshipTypeRecord]:
        """List relationship types valid between two documents.

        Args:
            from_document: Source document, a ``(type, id)`` tuple, or any object
                exposing document-like identifier attributes.
            to_document: Target document reference in the same accepted forms.

        Returns:
            The relationship types whose endpoints support the two documents'
            types, in either direction.

        Raises:
            DocumentOperationError: If either argument cannot be normalized into
                a document reference.
        """
        left = _normalize_document_ref(from_document)
        right = _normalize_document_ref(to_document)
        return self.for_types(from_type=left.document_type, to_type=right.document_type)

    async def between_async(
        self,
        *,
        from_document: Any,
        to_document: Any,
    ) -> list[RelationshipTypeRecord]:
        """Asynchronously list relationship types valid between two documents.

        Args:
            from_document: Source document, a ``(type, id)`` tuple, or any object
                exposing document-like identifier attributes.
            to_document: Target document reference in the same accepted forms.

        Returns:
            The relationship types whose endpoints support the two documents'
            types, in either direction.

        Raises:
            DocumentOperationError: If either argument cannot be normalized into
                a document reference.
        """
        left = _normalize_document_ref(from_document)
        right = _normalize_document_ref(to_document)
        return await self.for_types_async(from_type=left.document_type, to_type=right.document_type)

    def for_types(
        self,
        *,
        from_type: str,
        to_type: str,
    ) -> list[RelationshipTypeRecord]:
        """List relationship types valid between two document types.

        Args:
            from_type: Source document/entity type name.
            to_type: Target document/entity type name.

        Returns:
            The relationship types whose endpoints support the pair of types in
            either direction.
        """
        return [
            relationship
            for relationship in self._relationship_types.list()
            if relationship.supports_endpoints(from_type, to_type)
        ]

    async def for_types_async(
        self,
        *,
        from_type: str,
        to_type: str,
    ) -> list[RelationshipTypeRecord]:
        """Asynchronously list relationship types valid between two document types.

        Args:
            from_type: Source document/entity type name.
            to_type: Target document/entity type name.

        Returns:
            The relationship types whose endpoints support the pair of types in
            either direction.
        """
        return [
            relationship
            for relationship in await self._relationship_types.list_async()
            if relationship.supports_endpoints(from_type, to_type)
        ]

    # -- create --------------------------------------------------------------

    def create(
        self,
        *,
        from_document: Any,
        to_document: Any,
        relationship: str | None = None,
        field_values: Any | None = None,
        valid_from: datetime | str | None = None,
        valid_to: datetime | str | None = None,
    ) -> RelationshipLinkRecord:
        """Create a relationship link between two documents.

        Resolves the relationship type (inferring it when unambiguous), orients
        the endpoints to match the type's declared direction, and persists the
        link.

        Args:
            from_document: Source document, a ``(type, id)`` tuple, or any object
                exposing document-like identifier attributes.
            to_document: Target document reference in the same accepted forms.
            relationship: Relationship type name or qualified name. Optional when
                exactly one type is valid between the two document types.
            field_values: Optional mapping-like payload of relationship field
                values.
            valid_from: Optional validity start as a ``datetime`` or ISO-8601 string.
            valid_to: Optional validity end as a ``datetime`` or ISO-8601 string.

        Returns:
            The created relationship link.

        Raises:
            DocumentOperationError: If a document reference cannot be normalized,
                the relationship type is missing, ambiguous, or unsupported for
                the endpoints, or ``field_values`` is not mapping-like.
            MalformedResponseError: If the create was accepted but the answer
                names no link. The link may have been created.
        """
        request = RelationshipCreateInput(
            from_document=from_document,
            to_document=to_document,
            relationship=relationship,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
        )
        resolved = self._resolve_input(request)
        payload = RelationshipLink.from_dict(resolved.raw_dict())
        created = ensure_datahub_success(
            self._datahub_api.create_new_internal_relationship_link(body=payload)
        )
        return _created_link_record(created)

    async def create_async(
        self,
        *,
        from_document: Any,
        to_document: Any,
        relationship: str | None = None,
        field_values: Any | None = None,
        valid_from: datetime | str | None = None,
        valid_to: datetime | str | None = None,
    ) -> RelationshipLinkRecord:
        """Asynchronously create a relationship link between two documents.

        Args:
            from_document: Source document, a ``(type, id)`` tuple, or any object
                exposing document-like identifier attributes.
            to_document: Target document reference in the same accepted forms.
            relationship: Relationship type name or qualified name. Optional when
                exactly one type is valid between the two document types.
            field_values: Optional mapping-like payload of relationship field
                values.
            valid_from: Optional validity start as a ``datetime`` or ISO-8601 string.
            valid_to: Optional validity end as a ``datetime`` or ISO-8601 string.

        Returns:
            The created relationship link.

        Raises:
            DocumentOperationError: If a document reference cannot be normalized,
                the relationship type is missing, ambiguous, or unsupported for
                the endpoints, or ``field_values`` is not mapping-like.
            MalformedResponseError: If the create was accepted but the answer
                names no link. The link may have been created.
        """
        request = RelationshipCreateInput(
            from_document=from_document,
            to_document=to_document,
            relationship=relationship,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
        )
        resolved = await self._resolve_input_async(request)
        payload = RelationshipLink.from_dict(resolved.raw_dict())
        created = ensure_datahub_success(
            await self._datahub_api.create_new_internal_relationship_link_async(body=payload)
        )
        return _created_link_record(created)

    # -- read / edit / remove ------------------------------------------------

    def get(self, *, relationship_link_id: str) -> RelationshipLinkRecord | None:
        """Fetch one relationship link by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Returns:
            The link record, or ``None`` when no link has that id.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            self._datahub_api.get_relationship_link(
                field_id=relationship_link_id,
                field_include_display_label=True,
            ),
            missing_is_none=True,
        )
        return (
            RelationshipLinkRecord(cast(RelationshipLink, result)) if result is not None else None
        )

    async def get_async(self, *, relationship_link_id: str) -> RelationshipLinkRecord | None:
        """Asynchronously fetch one relationship link by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Returns:
            The link record, or ``None`` when no link has that id.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            await self._datahub_api.get_relationship_link_async(
                field_id=relationship_link_id,
                field_include_display_label=True,
            ),
            missing_is_none=True,
        )
        return (
            RelationshipLinkRecord(cast(RelationshipLink, result)) if result is not None else None
        )

    def update(
        self,
        *,
        relationship_link_id: str,
        changes: RelationshipLinkUpdate | None = None,
        field_values: Mapping[str, Any] | None = None,
        valid_from: datetime | str | None = None,
        valid_to: datetime | str | None = None,
        body: Any | None = None,
        if_match: str | None = None,
    ) -> RelationshipLinkRecord:
        """Edit a relationship link's field values or validity window.

        Reads the current link and its ETag, merges the requested changes onto
        it, and sends the result back with ``If-Match`` so a concurrent edit
        fails with :class:`~sasvi.errors.DocumentConflictError` instead of being
        overwritten. When the server returns no ETag the update is sent without
        a precondition and a WARNING is logged.

        ``valid_from`` / ``valid_to`` only persist on relationship types that
        define a validity window; on other types the server accepts the PUT
        (the link's version still increments) and drops the bounds silently
        (live-verified 2026-09-13). Read the link back if you need to confirm.

        Args:
            relationship_link_id: Relationship-link identifier.
            changes: Typed partial update. Mutually exclusive with the loose
                keyword arguments and with ``body``.
            field_values: Field values to merge onto the link's existing values.
            valid_from: New validity start (``None`` leaves it unchanged).
            valid_to: New validity end (``None`` leaves it unchanged).
            body: Advanced escape hatch: a full ``RelationshipLink`` model or
                wire-shaped dict sent as-is. Required to clear a validity
                bound. Pass the ETag you read it with as ``if_match``: without
                it the precondition comes from a fresh read, so edits made
                since you built ``body`` are overwritten (a WARNING is logged).
            if_match: ETag of the link as the caller last read it (for example
                from ``client.api.datahub.get_relationship_link_detailed``).
                Sent as ``If-Match`` instead of the ETag of the fresh read, so
                a link changed since then fails with 412.

        Returns:
            The updated relationship link.

        Raises:
            DocumentOperationError: If ``body`` is combined with structured
                arguments, ``changes`` is combined with loose arguments, the
                update is empty, or the server answers 428 (precondition
                required) because no ETag could be read.
            DocumentNotFoundError: If no link has that id.
            DocumentConflictError: If the link changed since it was read (412).
        """
        resolved = self._resolve_update_changes(
            changes=changes,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
            body=body,
        )
        existing, etag = self._fetch_link_with_etag(relationship_link_id)
        payload = (
            self._update_body(body) if resolved is None else self._merge_link(existing, resolved)
        )
        result = self._datahub_api.update_relationship_link_by_id(
            body=payload,
            field_id=relationship_link_id,
            if_match=self._precondition(
                relationship_link_id, etag, if_match=if_match, body_given=body is not None
            ),
        )
        updated = ensure_datahub_success(self._reject_precondition_required(result))
        return _updated_link_record(updated, relationship_link_id)

    async def update_async(
        self,
        *,
        relationship_link_id: str,
        changes: RelationshipLinkUpdate | None = None,
        field_values: Mapping[str, Any] | None = None,
        valid_from: datetime | str | None = None,
        valid_to: datetime | str | None = None,
        body: Any | None = None,
        if_match: str | None = None,
    ) -> RelationshipLinkRecord:
        """Asynchronously edit a relationship link's field values or validity window.

        See :meth:`update` for the ETag and validity-window semantics.

        Args:
            relationship_link_id: Relationship-link identifier.
            changes: Typed partial update. Mutually exclusive with the loose
                keyword arguments and with ``body``.
            field_values: Field values to merge onto the link's existing values.
            valid_from: New validity start (``None`` leaves it unchanged).
            valid_to: New validity end (``None`` leaves it unchanged).
            body: Advanced escape hatch: a full ``RelationshipLink`` model or
                wire-shaped dict sent as-is; pair it with ``if_match``.
            if_match: ETag of the link as the caller last read it, sent as
                ``If-Match`` instead of the ETag of the fresh read.

        Returns:
            The updated relationship link.

        Raises:
            DocumentOperationError: If ``body`` is combined with structured
                arguments, ``changes`` is combined with loose arguments, the
                update is empty, or the server answers 428.
            DocumentNotFoundError: If no link has that id.
            DocumentConflictError: If the link changed since it was read (412).
        """
        resolved = self._resolve_update_changes(
            changes=changes,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
            body=body,
        )
        existing, etag = await self._fetch_link_with_etag_async(relationship_link_id)
        payload = (
            self._update_body(body) if resolved is None else self._merge_link(existing, resolved)
        )
        result = await self._datahub_api.update_relationship_link_by_id_async(
            body=payload,
            field_id=relationship_link_id,
            if_match=self._precondition(
                relationship_link_id, etag, if_match=if_match, body_given=body is not None
            ),
        )
        updated = ensure_datahub_success(self._reject_precondition_required(result))
        return _updated_link_record(updated, relationship_link_id)

    def remove(self, *, relationship_link_id: str) -> None:
        """Remove one relationship link by id.

        Removing a link detaches the two documents; the documents themselves
        are left intact.

        Args:
            relationship_link_id: Relationship-link identifier.

        Raises:
            DocumentNotFoundError: If no link has that id.
        """
        ensure_datahub_success(
            self._datahub_api.delete_relationship_link(field_id=relationship_link_id)
        )

    async def remove_async(self, *, relationship_link_id: str) -> None:
        """Asynchronously remove one relationship link by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Raises:
            DocumentNotFoundError: If no link has that id.
        """
        ensure_datahub_success(
            await self._datahub_api.delete_relationship_link_async(field_id=relationship_link_id)
        )

    # -- version history -----------------------------------------------------

    def versions(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 40,
    ) -> list[VersionSummaryRecord]:
        """List one page of a link's version history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Version summaries, newest first; empty when the link has none.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return self._versions_page(
            relationship_link_id=relationship_link_id, start=start, limit=limit
        ).items

    def _versions_page(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 40,
    ) -> Page[VersionSummaryRecord]:
        """Fetch one page of a link's version history, with the server's count.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            One page of version summaries with the Data Hub's own count.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            self._datahub_api.get_version_history_summary_link(
                field_id=relationship_link_id,
                include_display_label=True,
                start=start,
                limit=limit,
            ),
            missing_is_none=True,
        )
        # Returning a bare list threw the collection envelope away, so
        # the exhaustive walk never saw the Data Hub's own count and stopped on
        # the first page the server clamped short.
        return bind_page(result, lambda item: VersionSummaryRecord(cast(VersionSummary, item)))

    async def versions_async(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 40,
    ) -> list[VersionSummaryRecord]:
        """Asynchronously list one page of a link's version history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Version summaries, newest first; empty when the link has none.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return (
            await self._versions_page_async(
                relationship_link_id=relationship_link_id, start=start, limit=limit
            )
        ).items

    async def _versions_page_async(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 40,
    ) -> Page[VersionSummaryRecord]:
        """Async variant of :meth:`_versions_page`.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            One page of version summaries with the Data Hub's own count.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            await self._datahub_api.get_version_history_summary_link_async(
                field_id=relationship_link_id,
                include_display_label=True,
                start=start,
                limit=limit,
            ),
            missing_is_none=True,
        )
        return bind_page(result, lambda item: VersionSummaryRecord(cast(VersionSummary, item)))

    def versions_all(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 40,
        max_items: int | None = None,
    ) -> list[VersionSummaryRecord]:
        """List a link's whole version history, paging until exhausted.

        Args:
            relationship_link_id: Relationship-link identifier.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of versions returned.

        Returns:
            Every version summary, newest first.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a page.
        """
        _require_batch_size(batch_size)
        return list(
            paginate(
                lambda start, limit: self._versions_page(
                    relationship_link_id=relationship_link_id, start=start, limit=limit
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.version,
                label="relationship link versions",
            )
        )

    async def versions_all_async(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 40,
        max_items: int | None = None,
    ) -> list[VersionSummaryRecord]:
        """Asynchronously list a link's whole version history.

        Args:
            relationship_link_id: Relationship-link identifier.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of versions returned.

        Returns:
            Every version summary, newest first.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a page.
        """
        _require_batch_size(batch_size)

        async def _page(start: int, limit: int) -> Page[VersionSummaryRecord]:
            return await self._versions_page_async(
                relationship_link_id=relationship_link_id, start=start, limit=limit
            )

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.version,
                label="relationship link versions",
            )
        ]

    def version(
        self,
        *,
        relationship_link_id: str,
        version: str | int,
        changed_only: bool = False,
    ) -> VersionRecord | None:
        """Fetch one historical version of a link with its field values.

        Args:
            relationship_link_id: Relationship-link identifier.
            version: Version identifier as reported by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The version, or ``None`` when the link or version does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            self._datahub_api.get_version_history_link(
                version=str(version),
                field_id=relationship_link_id,
                include_display_label=True,
                changed_only=changed_only,
            ),
            missing_is_none=True,
        )
        return VersionRecord(cast(Version, result)) if result is not None else None

    async def version_async(
        self,
        *,
        relationship_link_id: str,
        version: str | int,
        changed_only: bool = False,
    ) -> VersionRecord | None:
        """Asynchronously fetch one historical version of a link.

        Args:
            relationship_link_id: Relationship-link identifier.
            version: Version identifier as reported by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The version, or ``None`` when the link or version does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            await self._datahub_api.get_version_history_link_async(
                version=str(version),
                field_id=relationship_link_id,
                include_display_label=True,
                changed_only=changed_only,
            ),
            missing_is_none=True,
        )
        return VersionRecord(cast(Version, result)) if result is not None else None

    # -- action history ------------------------------------------------------

    def actions(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> list[ActionSummaryRecord]:
        """List one page of a link's action history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Action summaries; empty when the link has none.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value or
                the Data Hub rejects the read.
        """
        return self._actions_page(
            relationship_link_id=relationship_link_id,
            start=start,
            limit=limit,
            action_type=action_type,
            sort_by=sort_by,
        ).items

    def _actions_page(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> Page[ActionSummaryRecord]:
        """Fetch one page of a link's action history, with the server's count.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            One page of action summaries with the Data Hub's own count.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value or
                the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            self._datahub_api.get_action_history_summary_link(
                field_id=relationship_link_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                action_type=_action_type_query(action_type),
            ),
            missing_is_none=True,
        )
        # See the version listing above.
        return bind_page(result, lambda item: ActionSummaryRecord(cast(ActionSummary, item)))

    async def actions_async(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> list[ActionSummaryRecord]:
        """Asynchronously list one page of a link's action history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Action summaries; empty when the link has none.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value or
                the Data Hub rejects the read.
        """
        return (
            await self._actions_page_async(
                relationship_link_id=relationship_link_id,
                start=start,
                limit=limit,
                action_type=action_type,
                sort_by=sort_by,
            )
        ).items

    async def _actions_page_async(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> Page[ActionSummaryRecord]:
        """Async variant of :meth:`_actions_page`.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            One page of action summaries with the Data Hub's own count.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value or
                the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            await self._datahub_api.get_action_history_summary_link_async(
                field_id=relationship_link_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                action_type=_action_type_query(action_type),
            ),
            missing_is_none=True,
        )
        return bind_page(result, lambda item: ActionSummaryRecord(cast(ActionSummary, item)))

    def actions_all(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 50,
        max_items: int | None = None,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> list[ActionSummaryRecord]:
        """List a link's whole action history, paging until exhausted.

        Args:
            relationship_link_id: Relationship-link identifier.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of actions returned.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Every matching action summary.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0,
                ``action_type`` holds an unknown value, or the Data Hub rejects
                a page.
        """
        _require_batch_size(batch_size)
        return list(
            paginate(
                lambda start, limit: self._actions_page(
                    relationship_link_id=relationship_link_id,
                    start=start,
                    limit=limit,
                    action_type=action_type,
                    sort_by=sort_by,
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.action_id,
                label="relationship link actions",
            )
        )

    async def actions_all_async(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 50,
        max_items: int | None = None,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> list[ActionSummaryRecord]:
        """Asynchronously list a link's whole action history.

        Args:
            relationship_link_id: Relationship-link identifier.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of actions returned.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Every matching action summary.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0,
                ``action_type`` holds an unknown value, or the Data Hub rejects
                a page.
        """
        _require_batch_size(batch_size)

        async def _page(start: int, limit: int) -> Page[ActionSummaryRecord]:
            return await self._actions_page_async(
                relationship_link_id=relationship_link_id,
                start=start,
                limit=limit,
                action_type=action_type,
                sort_by=sort_by,
            )

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.action_id,
                label="relationship link actions",
            )
        ]

    def action(self, *, relationship_link_id: str, action_id: str) -> ActionRecord | None:
        """Fetch one action-history entry of a link with its detail blocks.

        Args:
            relationship_link_id: Relationship-link identifier.
            action_id: Action identifier as reported by :meth:`actions`.

        Returns:
            The action, or ``None`` when the link or action does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            self._datahub_api.get_action_history_link(
                action_id=action_id,
                field_id=relationship_link_id,
            ),
            missing_is_none=True,
        )
        return ActionRecord(cast(Action, result)) if result is not None else None

    async def action_async(
        self, *, relationship_link_id: str, action_id: str
    ) -> ActionRecord | None:
        """Asynchronously fetch one action-history entry of a link.

        Args:
            relationship_link_id: Relationship-link identifier.
            action_id: Action identifier as reported by :meth:`actions`.

        Returns:
            The action, or ``None`` when the link or action does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        result = ensure_datahub_success(
            await self._datahub_api.get_action_history_link_async(
                action_id=action_id,
                field_id=relationship_link_id,
            ),
            missing_is_none=True,
        )
        return ActionRecord(cast(Action, result)) if result is not None else None

    # -- internals -----------------------------------------------------------

    def _resolve_update_changes(
        self,
        *,
        changes: RelationshipLinkUpdate | None,
        field_values: Mapping[str, Any] | None,
        valid_from: datetime | str | None,
        valid_to: datetime | str | None,
        body: Any | None,
    ) -> RelationshipLinkUpdate | None:
        loose_given = any(value is not None for value in (field_values, valid_from, valid_to))
        if body is not None:
            if changes is not None or loose_given:
                raise DocumentOperationError(
                    "Use either body or changes/field_values/valid_from/valid_to "
                    "when updating a relationship link"
                )
            return None
        if changes is not None and loose_given:
            raise DocumentOperationError(
                "Pass either changes or field_values/valid_from/valid_to, not both"
            )
        resolved = (
            changes
            if changes is not None
            else RelationshipLinkUpdate(
                field_values=field_values, valid_from=valid_from, valid_to=valid_to
            )
        )
        if resolved.is_empty():
            raise DocumentOperationError(
                "Relationship link update has no changes",
                remediation=(
                    "Pass field_values, valid_from, or valid_to (or a RelationshipLinkUpdate "
                    "with at least one of them), or body= for a full replacement."
                ),
            )
        return resolved

    def _fetch_link_with_etag(
        self, relationship_link_id: str
    ) -> tuple[RelationshipLink, str | None]:
        response = cast(
            Response[Any],
            self._datahub_api.get_relationship_link_detailed(
                field_id=relationship_link_id,
                field_include_display_label=True,
            ),
        )
        return self._link_and_etag(relationship_link_id, response)

    async def _fetch_link_with_etag_async(
        self, relationship_link_id: str
    ) -> tuple[RelationshipLink, str | None]:
        response = cast(
            Response[Any],
            await self._datahub_api.get_relationship_link_detailed_async(
                field_id=relationship_link_id,
                field_include_display_label=True,
            ),
        )
        return self._link_and_etag(relationship_link_id, response)

    def _link_and_etag(
        self, relationship_link_id: str, response: Response[Any]
    ) -> tuple[RelationshipLink, str | None]:
        parsed = ensure_datahub_success(response.parsed, missing_is_none=True)
        if not isinstance(parsed, RelationshipLink):
            raise DocumentNotFoundError(
                f"Relationship link {relationship_link_id!r} was not found", status_code=404
            )
        etag = response.headers.get("ETag") if response.headers is not None else None
        return parsed, etag

    def _precondition(
        self,
        relationship_link_id: str,
        etag: str | None,
        *,
        if_match: str | None,
        body_given: bool,
    ) -> str | Unset:
        if if_match is not None:
            return if_match
        if body_given:
            # Body= is built from the caller's own earlier read, but the
            # ETag comes from the read just made here, so it cannot detect an
            # edit that landed in between and a stale body silently wins.
            logger.warning(
                "Relationship link %s update: body= was sent without if_match, so "
                "If-Match carries the ETag of a fresh read and cannot detect edits "
                "made since the body was read; pass if_match to guard it.",
                relationship_link_id,
            )
        return self._if_match(relationship_link_id, etag)

    def _if_match(self, relationship_link_id: str, etag: str | None) -> str | Unset:
        if etag is None:
            # Hard rule 6: sending the PUT without a precondition downgrades to
            # last-writer-wins, so the downgrade must be visible in the logs.
            logger.warning(
                "Relationship link %s update: the server returned no ETag, sending PUT "
                "without If-Match; a concurrent edit may be overwritten.",
                relationship_link_id,
            )
            return UNSET
        return etag

    def _merge_link(
        self, existing: RelationshipLink, changes: RelationshipLinkUpdate
    ) -> RelationshipLink:
        payload = cast(dict[str, Any], existing.to_dict())
        payload.pop("links", None)
        payload.setdefault("@type", "DocumentLink")
        fragment = changes.raw_dict()
        new_field_values = fragment.pop("fieldValues", None)
        if isinstance(new_field_values, Mapping):
            current = payload.get("fieldValues")
            merged = dict(current) if isinstance(current, Mapping) else {}
            merged.update(new_field_values)
            payload["fieldValues"] = merged
        payload.update(fragment)
        return RelationshipLink.from_dict(payload)

    def _update_body(self, body: Any) -> RelationshipLink:
        if isinstance(body, RelationshipLink):
            return body
        if isinstance(body, Mapping):
            payload = dict(body)
            payload.setdefault("@type", "DocumentLink")
            return RelationshipLink.from_dict(payload)
        raise DocumentOperationError(
            "Relationship link body must be a RelationshipLink or dict payload"
        )

    def _reject_precondition_required(self, result: Any) -> Any:
        if isinstance(result, SasError) and raw_get(result, "http_status_code") == 428:
            raise DocumentOperationError(
                "Relationship link update requires an If-Match precondition, but the "
                "server returned no ETag to send",
                status_code=428,
                remediation=(
                    "Re-read the link with client.api.datahub.get_relationship_link_detailed "
                    "and retry once the server exposes an ETag."
                ),
                raw=result,
            )
        return result

    def _resolve_input(self, request: RelationshipCreateInput) -> RelationshipCreateInput:
        left = _normalize_document_ref(request.from_document)
        right = _normalize_document_ref(request.to_document)
        candidates = self.for_types(from_type=left.document_type, to_type=right.document_type)
        return self._resolve_with_candidates(request, left=left, right=right, candidates=candidates)

    async def _resolve_input_async(
        self, request: RelationshipCreateInput
    ) -> RelationshipCreateInput:
        left = _normalize_document_ref(request.from_document)
        right = _normalize_document_ref(request.to_document)
        candidates = await self.for_types_async(
            from_type=left.document_type, to_type=right.document_type
        )
        return self._resolve_with_candidates(request, left=left, right=right, candidates=candidates)

    def _resolve_with_candidates(
        self,
        request: RelationshipCreateInput,
        *,
        left: _NormalizedDocumentRef,
        right: _NormalizedDocumentRef,
        candidates: list[RelationshipTypeRecord],
    ) -> RelationshipCreateInput:
        relationship_type = self._resolve_relationship_type(
            relationship=request.relationship,
            from_type=left.document_type,
            to_type=right.document_type,
            candidates=candidates,
        )
        oriented_from, oriented_to = self._orient_endpoints(
            relationship_type=relationship_type,
            left=left,
            right=right,
        )
        payload: dict[str, Any] = {
            "relationshipTypeName": relationship_type.name,
            "fromObjectTypeName": oriented_from.document_type,
            "fromObjectId": oriented_from.document_id,
            "toObjectTypeName": oriented_to.document_type,
            "toObjectId": oriented_to.document_id,
            "@type": "DocumentLink",
        }
        if relationship_type.qualified_name:
            payload["qualifiedTypeName"] = relationship_type.qualified_name
        field_values = _relationship_field_values_payload(request.field_values)
        if field_values:
            payload["fieldValues"] = field_values
        normalized_valid_from = _normalize_datetime_value(request.valid_from)
        if normalized_valid_from is not None:
            payload["validFrom"] = normalized_valid_from
        normalized_valid_to = _normalize_datetime_value(request.valid_to)
        if normalized_valid_to is not None:
            payload["validTo"] = normalized_valid_to
        return request._with_resolved_payload(cast(JsonObject, payload))

    def _resolve_relationship_type(
        self,
        *,
        relationship: str | None,
        from_type: str,
        to_type: str,
        candidates: list[RelationshipTypeRecord],
    ) -> RelationshipTypeRecord:
        if relationship is None:
            if not candidates:
                raise DocumentOperationError(
                    f"No relationship type exists between {from_type!r} and {to_type!r}"
                )
            if len(candidates) > 1:
                raise DocumentOperationError(
                    f"Multiple relationship types exist between {from_type!r} and {to_type!r}: "
                    f"{_relationship_choices(candidates)}"
                )
            return candidates[0]

        qualified_matches = [item for item in candidates if item.qualified_name == relationship]
        if len(qualified_matches) == 1:
            return qualified_matches[0]
        if len(qualified_matches) > 1:
            raise DocumentOperationError(
                f"Relationship {relationship!r} is ambiguous between {from_type!r} and "
                f"{to_type!r}: {_relationship_choices(qualified_matches)}"
            )

        name_matches = [item for item in candidates if item.name == relationship]
        if len(name_matches) == 1:
            return name_matches[0]
        if len(name_matches) > 1:
            raise DocumentOperationError(
                f"Relationship {relationship!r} is ambiguous between {from_type!r} and "
                f"{to_type!r}: {_relationship_choices(name_matches)}"
            )

        valid_choices = _relationship_choices(candidates)
        if valid_choices:
            raise DocumentOperationError(
                f"Relationship {relationship!r} is not valid between {from_type!r} and "
                f"{to_type!r}. Valid choices: {valid_choices}"
            )
        raise DocumentOperationError(
            f"Relationship {relationship!r} is not valid between {from_type!r} and {to_type!r}"
        )

    def _orient_endpoints(
        self,
        *,
        relationship_type: RelationshipTypeRecord,
        left: _NormalizedDocumentRef,
        right: _NormalizedDocumentRef,
    ) -> tuple[_NormalizedDocumentRef, _NormalizedDocumentRef]:
        if relationship_type.matches_endpoints(left.document_type, right.document_type):
            return left, right
        if relationship_type.matches_endpoints(right.document_type, left.document_type):
            return right, left
        raise DocumentOperationError(
            f"Relationship {relationship_type.qualified_name or relationship_type.name!r} "
            f"does not support endpoints {left.document_type!r} and {right.document_type!r}"
        )


def _require_batch_size(batch_size: int) -> None:
    if batch_size <= 0:
        raise DocumentOperationError("batch_size must be greater than 0")


def _link_id(link: Any) -> str | None:
    value = getattr(link, "id", None)
    return value if isinstance(value, str) and value else None


def _created_link_record(created: Any) -> RelationshipLinkRecord:
    """Bind a created link, refusing an echo that does not name the link.

    Args:
        created: The parsed create response.

    Returns:
        The bound link record.

    Raises:
        MalformedResponseError: When the server accepted the create but the
            answer names no link. The link may have been created.
    """
    # A create echo without an id returned a record whose id was None or
    # "", so every later call on it addressed nothing, and the caller could not
    # tell the link had been created.
    if created is None or _link_id(created) is None:
        raise _malformed_success_error(
            "document",
            "creating the relationship link",
            status_code=201,
            content=b"",
        )
    return RelationshipLinkRecord(cast(RelationshipLink, created))


def _updated_link_record(updated: Any, requested_id: str) -> RelationshipLinkRecord:
    """Bind an updated link to the id that was updated.

    Args:
        updated: The parsed update response.
        requested_id: The id the caller updated.

    Returns:
        The bound link record.

    Raises:
        DocumentOperationError: When the server returned no payload, or a
            different link than the one updated.
    """
    if updated is None:
        raise DocumentOperationError("Relationship link update returned no payload")
    echoed = _link_id(updated)
    if echoed is None:
        cast(Any, updated).id = requested_id
    elif echoed != requested_id:
        raise DocumentOperationError(
            f"Relationship link update for {requested_id!r} answered with link {echoed!r}"
        )
    return RelationshipLinkRecord(cast(RelationshipLink, updated))

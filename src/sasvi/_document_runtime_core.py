# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Mutable runtime backing bound top-level document handles.

Implements ``DocumentRuntime``, the stateful object that the public
``Document`` handle delegates to. This module owns the document's own writes:
releasing its lock, deleting it, and patching its fields under the lock. The
related-resource operations live in their own modules and are combined here:

* ``_document_runtime_state``: fields, snapshot refresh, SOURCE-type guard.
* ``_document_runtime_comments``: comments and comment categories.
* ``_document_runtime_attachments``: attachments and images.
* ``_document_runtime_relationships``: relationship links.
* ``_document_runtime_history``: versions, actions and field history.
* ``_document_runtime_conditions``: entity-type styling conditions.
* ``_document_runtime_sheet_ops``: sheets, insights and workspaces.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, TypeAlias, cast

from ._document_runtime_attachments import DocumentAttachmentOperations
from ._document_runtime_comments import DocumentCommentOperations
from ._document_runtime_conditions import DocumentConditionOperations
from ._document_runtime_history import DocumentHistoryOperations
from ._document_runtime_metadata import (
    DocumentRuntimeError,
    _field_values,
    _missing_error,
    _snapshot_version,
    _validated_serialized_field_values,
)
from ._document_runtime_relationships import DocumentRelationshipOperations
from ._document_runtime_sheet_ops import DocumentSheetOperations
from ._document_write import (
    DeleteDocumentWrite,
    JsonPatchWrite,
    WriteRequest,
    locked_write,
    locked_write_async,
)
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.json_patch_add_operation import JsonPatchAddOperation
from ._generated.datahub.models.json_patch_copy_operation import JsonPatchCopyOperation
from ._generated.datahub.models.json_patch_move_operation import JsonPatchMoveOperation
from ._generated.datahub.models.json_patch_remove_operation import JsonPatchRemoveOperation
from ._generated.datahub.models.json_patch_replace_operation import JsonPatchReplaceOperation
from ._generated.datahub.models.json_patch_test_operation import JsonPatchTestOperation
from .errors import (
    DocumentNotFoundError,
    ensure_datahub_success,
    ensure_search_success,
)

JsonPatchOperation: TypeAlias = (
    JsonPatchAddOperation | JsonPatchRemoveOperation | JsonPatchReplaceOperation
)

#: What `patch_document` accepts. `list` is invariant, so a list built as
#: `list[JsonPatchOperation]` cannot be passed where this is expected, even
#: though every element is valid.
JsonPatchBody: TypeAlias = list[
    JsonPatchAddOperation
    | JsonPatchCopyOperation
    | JsonPatchMoveOperation
    | JsonPatchRemoveOperation
    | JsonPatchReplaceOperation
    | JsonPatchTestOperation
]

__all__ = [
    "DocumentRuntime",
    "DocumentRuntimeError",
    "ensure_datahub_success",
    "ensure_search_success",
]


def _no_state() -> None:
    return None


async def _no_state_async() -> None:
    return None


def _delete_request(_state: None, _if_match: str | None) -> WriteRequest:
    return DeleteDocumentWrite()


def _field_patch_operations(
    snapshot: EnrichedDocument, values: Mapping[str, Any]
) -> list[JsonPatchOperation]:
    """Build the JSON Patch that writes ``values`` onto the document's fields.

    A field the snapshot already holds is replaced; any other field is added.

    Args:
        snapshot: The document as the caller last read it.
        values: Serialized field values keyed by VI field name.

    Returns:
        One patch operation per field, in the order of ``values``.
    """
    existing_fields = _field_values(snapshot)
    operations: list[JsonPatchOperation] = []
    for name, value in values.items():
        operation_cls = (
            JsonPatchReplaceOperation if name in existing_fields else JsonPatchAddOperation
        )
        operations.append(
            operation_cls(
                path=f"/fieldValues/{name}",
                op="replace" if operation_cls is JsonPatchReplaceOperation else "add",
                value=value,
            )
        )
    return operations


class DocumentRuntime(
    DocumentCommentOperations,
    DocumentAttachmentOperations,
    DocumentRelationshipOperations,
    DocumentHistoryOperations,
    DocumentConditionOperations,
    DocumentSheetOperations,
):
    """Mutable runtime backing a bound top-level document.

    Holds the cached document snapshot plus the generated API namespaces (see
    :class:`~sasvi._document_runtime_state.DocumentRuntimeState`). Combines the
    comment, attachment, image, relationship, history, condition, sheet,
    insight and workspace operations the public ``Document`` handle delegates
    to, and adds the document's own lock release, delete and field writes.
    """

    def __repr__(self) -> str:
        """Return a debug representation naming the document type and id."""
        return f"DocumentRuntime(type={self.document_type!r}, id={self.document_id!r})"

    def release_lock(self, *, force: bool = False) -> bool:
        """Release a lock left on this document.

        A killed process, a second Ctrl-C, or an event loop torn down straight
        after a cancellation leaves the document locked for every analyst. This
        call clears that lock. Unlike the release inside a locked write, which
        logs and carries on so the write keeps its own outcome, this is the
        recovery path and it raises when it fails.

        Args:
            force: Send the release without first asking whether the calling
                user holds the lock.

        Returns:
            ``True`` when a release was sent and accepted. ``False`` when the
            calling user holds no lock: the check said so and nothing was sent,
            or the release itself answered 404.
        """
        # An interrupted write left the document locked and the SDK had no call that cleared
        # it.
        if not force:
            held = ensure_datahub_success(
                self.datahub_api.get_is_document_locked(
                    type_=self.document_type,
                    id=self.document_id,
                ),
                missing_is_none=True,
            )
            if not held:
                return False
        # A release of a lock that is not held answers 404 on some
        # tenants. The generated unlock has no 404 branch, so the facade raised
        # DocumentNotFoundError before `missing_is_none` could see it, and the
        # quiet success the docstring promised for `force=True` never happened.
        try:
            ensure_datahub_success(
                self.datahub_api.delete_document_lock(
                    type_=self.document_type,
                    id=self.document_id,
                ),
                missing_is_none=True,
            )
        except DocumentNotFoundError:
            return False
        return True

    async def release_lock_async(self, *, force: bool = False) -> bool:
        """Asynchronously release a lock left on this document.

        See :meth:`release_lock`.

        Args:
            force: Send the release without first asking whether the calling
                user holds the lock.

        Returns:
            ``True`` when a release was sent and accepted. ``False`` when the
            calling user holds no lock: the check said so and nothing was sent,
            or the release itself answered 404.
        """
        # See release_lock.
        if not force:
            held = ensure_datahub_success(
                await self.datahub_api.get_is_document_locked_async(
                    type_=self.document_type,
                    id=self.document_id,
                ),
                missing_is_none=True,
            )
            if not held:
                return False
        # See release_lock.
        try:
            ensure_datahub_success(
                await self.datahub_api.delete_document_lock_async(
                    type_=self.document_type,
                    id=self.document_id,
                ),
                missing_is_none=True,
            )
        except DocumentNotFoundError:
            return False
        return True

    def delete(self) -> None:
        """Delete the document, taking and releasing its edit lock.

        Raises:
            DocumentRuntimeError: If the document type is a read-only SOURCE
                entity type and therefore cannot be deleted.
        """
        self.assert_mutable("delete")
        # A failed unlock used to replace the delete's own outcome.
        locked_write(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation="Delete",
            read=_no_state,
            build=_delete_request,
            precondition=False,
        )

    async def delete_async(self) -> None:
        """Asynchronously delete the document, taking and releasing its edit lock.

        Raises:
            DocumentRuntimeError: If the document type is a read-only SOURCE
                entity type and therefore cannot be deleted.
        """
        await self.assert_mutable_async("delete")
        # A failed unlock used to replace the delete's own outcome.
        await locked_write_async(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation="Delete",
            read=_no_state_async,
            build=_delete_request,
            precondition=False,
        )

    def field_value(self, name: str) -> object | None:
        """Return the current value for one document field.

        Args:
            name: VI field name to read from the current snapshot.

        Returns:
            The current field value, or ``None`` when the field is absent.
        """
        return _field_values(self.snapshot).get(name)

    def set_field_value(self, name: str, value: Any) -> EnrichedDocument:
        """Update one document field and persist the change.

        Args:
            name: VI field name to update.
            value: Replacement field value.

        Returns:
            The refreshed generated document snapshot.
        """
        return self.update_field_values({name: value})

    async def set_field_value_async(self, name: str, value: Any) -> EnrichedDocument:
        """Asynchronously update one document field and persist the change.

        Args:
            name: VI field name to update.
            value: Replacement field value.

        Returns:
            The refreshed generated document snapshot.
        """
        return await self.update_field_values_async({name: value})

    def update_field_values(self, values: Mapping[str, Any]) -> EnrichedDocument:
        """Update multiple document fields in one patch operation.

        Args:
            values: Field values keyed by VI field name.

        Returns:
            The refreshed generated document snapshot.
        """
        return self.apply_field_update(self.prepare_field_update(values))

    def prepare_field_update(self, values: Mapping[str, Any]) -> list[JsonPatchOperation]:
        """Validate a field update and build its patch, without writing anything.

        A caller with an irreversible step between validation and the write,
        such as completing a workflow task, needs the unknown-field and
        SOURCE-type refusals before that step, not after it.

        Args:
            values: Field values keyed by VI field name.

        Returns:
            The patch operations for :meth:`apply_field_update`. Empty when
            ``values`` is empty.

        Raises:
            DocumentRuntimeError: When the entity type is SOURCE, a field is
                unknown or not writable, or the metadata cannot be resolved.
        """
        # A field refused after a task completion left the task completed and the document
        # unchanged.
        # assert_mutable() and the field serializer each fetched the
        # entity type, so an ordinary update cost two identical metadata GETs.
        # One fetch, then pure validation over the result.
        entity_type = self.entity_type()
        self._assert_mutable_for(entity_type, "update")
        return _field_patch_operations(
            self.snapshot,
            _validated_serialized_field_values(
                values, entity_type=entity_type, entity_name=self.document_type
            ),
        )

    def apply_field_update(self, operations: Sequence[JsonPatchOperation]) -> EnrichedDocument:
        """Write the patch built by :meth:`prepare_field_update`.

        Args:
            operations: Patch operations from :meth:`prepare_field_update`.

        Returns:
            The refreshed generated document snapshot, or the current one when
            there is nothing to write.
        """
        if not operations:
            return self.snapshot
        return self._apply_patch_operations(operations=operations)

    async def update_field_values_async(self, values: Mapping[str, Any]) -> EnrichedDocument:
        """Asynchronously update multiple document fields in one patch operation.

        Args:
            values: Field values keyed by VI field name.

        Returns:
            The refreshed generated document snapshot.
        """
        return await self.apply_field_update_async(await self.prepare_field_update_async(values))

    async def prepare_field_update_async(
        self, values: Mapping[str, Any]
    ) -> list[JsonPatchOperation]:
        """Async variant of :meth:`prepare_field_update`.

        Args:
            values: Field values keyed by VI field name.

        Returns:
            The patch operations for :meth:`apply_field_update_async`. Empty
            when ``values`` is empty.

        Raises:
            DocumentRuntimeError: When the entity type is SOURCE, a field is
                unknown or not writable, or the metadata cannot be resolved.
        """
        # Both of these used to run before the first await and both
        # reached the SYNCHRONOUS metadata call, so an ordinary
        # `await doc.update_async(...)` blocked the event loop on two HTTP round
        # trips before it yielded. Fetch once, natively async, then validate.
        entity_type = await self.entity_type_async()
        self._assert_mutable_for(entity_type, "update")
        return _field_patch_operations(
            self.snapshot,
            _validated_serialized_field_values(
                values, entity_type=entity_type, entity_name=self.document_type
            ),
        )

    async def apply_field_update_async(
        self, operations: Sequence[JsonPatchOperation]
    ) -> EnrichedDocument:
        """Async variant of :meth:`apply_field_update`.

        Args:
            operations: Patch operations from :meth:`prepare_field_update_async`.

        Returns:
            The refreshed generated document snapshot, or the current one when
            there is nothing to write.
        """
        if not operations:
            return self.snapshot
        return await self._apply_patch_operations_async(operations=operations)

    def _apply_patch_operations(
        self,
        *,
        operations: Sequence[JsonPatchOperation],
    ) -> EnrichedDocument:
        # A field patch is path-scoped, not a whole-body write, so its
        # state is the snapshot the caller already holds rather than a fresh GET,
        # which keeps the request budget fixed. It is captured once, under
        # the lock, so a concurrent refresh() cannot swap it between the ETag
        # read and the version fallback.
        written = locked_write(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation="Field update",
            read=lambda: self.snapshot,
            build=lambda _snapshot, _if_match: JsonPatchWrite(list(operations)),
            version_of=_snapshot_version,
        )
        if written.document is None:
            return self.refresh()
        self.snapshot = written.document
        return self.snapshot

    def _apply_patch_operations_locked(
        self,
        *,
        operation: str,
        build: Callable[[EnrichedDocument], Sequence[JsonPatchOperation]],
    ) -> EnrichedDocument:
        """Patch the document from a read of it made under its lock.

        Args:
            operation: Short description for log lines and error text.
            build: Turns the parent as read under the lock (depth 1) into the
                JSON Patch to send. It runs under the lock and must not
                perform I/O.

        Returns:
            The document after the write.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document changed under the SDK's feet.
        """

        # A child create with images matched the created child against
        # a sibling list read before the lock, so a sibling another writer
        # added in between made the match see two new ids and refuse to say
        # which was the caller's. The list is read here, under the lock.
        def read() -> EnrichedDocument:
            parent = ensure_datahub_success(
                self.datahub_api.get_document(
                    entity_type_name=self.document_type,
                    document_id=self.document_id,
                    depth="1",
                    include_display_label=True,
                )
            )
            if parent is None:
                raise _missing_error(
                    f"Document {self.document_type}/{self.document_id} was not found"
                )
            return cast(EnrichedDocument, parent)

        written = locked_write(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation=operation,
            read=read,
            build=lambda parent, _if_match: JsonPatchWrite(list(build(parent))),
            version_of=_snapshot_version,
        )
        if written.document is None:
            return self.refresh()
        self.snapshot = written.document
        return self.snapshot

    async def _apply_patch_operations_locked_async(
        self,
        *,
        operation: str,
        build: Callable[[EnrichedDocument], Sequence[JsonPatchOperation]],
    ) -> EnrichedDocument:
        """Asynchronously patch the document from a read of it made under its lock.

        See :meth:`_apply_patch_operations_locked`.

        Args:
            operation: Short description for log lines and error text.
            build: Turns the parent as read under the lock (depth 1) into the
                JSON Patch to send. It runs under the lock and must not
                perform I/O.

        Returns:
            The document after the write.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document changed under the SDK's feet.
        """

        # See the sync twin.
        async def read() -> EnrichedDocument:
            parent = ensure_datahub_success(
                await self.datahub_api.get_document_async(
                    entity_type_name=self.document_type,
                    document_id=self.document_id,
                    depth="1",
                    include_display_label=True,
                )
            )
            if parent is None:
                raise _missing_error(
                    f"Document {self.document_type}/{self.document_id} was not found"
                )
            return cast(EnrichedDocument, parent)

        written = await locked_write_async(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation=operation,
            read=read,
            build=lambda parent, _if_match: JsonPatchWrite(list(build(parent))),
            version_of=_snapshot_version,
        )
        if written.document is None:
            return await self.refresh_async()
        self.snapshot = written.document
        return self.snapshot

    async def _apply_patch_operations_async(
        self,
        *,
        operations: Sequence[JsonPatchOperation],
    ) -> EnrichedDocument:
        # See the sync twin.
        async def read() -> EnrichedDocument:
            return self.snapshot

        written = await locked_write_async(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation="Field update",
            read=read,
            build=lambda _snapshot, _if_match: JsonPatchWrite(list(operations)),
            version_of=_snapshot_version,
        )
        if written.document is None:
            return await self.refresh_async()
        self.snapshot = written.document
        return self.snapshot

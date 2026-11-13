# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Child documents: the bound ``ChildDocument`` handle and the collections that reach it.

``Document.children`` is a :class:`ChildrenManager`. Its ``of(child_type)``
returns the :class:`ChildDocumentCollection` that lists, fetches, creates and
deletes the children of one child type. A child is stored inside its parent
document, so creating or deleting one is a locked write of the parent.
"""

from __future__ import annotations

import builtins
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, cast

from .._document_runtime import (
    ChildDocumentRuntime,
    DocumentRuntime,
    DocumentRuntimeError,
    _field_values,
    _rewrite_children_locked,
    _rewrite_children_locked_async,
    ensure_datahub_success,
)
from .._document_runtime_metadata import _validated_serialized_field_values
from .._generated.datahub.models.document import Document as PlainDocument
from .._generated.datahub.models.enriched_document import EnrichedDocument
from .._generated.datahub.models.entity_type import EntityType
from .._generated.datahub.models.json_patch_add_operation import JsonPatchAddOperation
from .._generated.datahub.types import UNSET
from .._service_utils import Page, paginate, paginate_async, server_count
from .._typing import JsonObject
from ..errors import DocumentNotFoundError, DocumentOperationError
from ..handles import RawBackedHandle
from ._create import (
    _created_child_id,
    _match_created_child,
    _mutable_entity_type,
    _mutable_entity_type_async,
)
from ._managers import ChildHistoryManager, ChildImagesManager
from ._payloads import _clone_data
from .helpers import (
    ChildImageCreateInput,
    _autosave_disabled_message,
    _unknown_attribute_error,
)


class ChildDocument(RawBackedHandle):
    """Bound child document exposed through a parent document relationship.

    Args:
        runtime: Child-document runtime that owns the child snapshot.
    """

    history: ChildHistoryManager
    images: ChildImagesManager
    _runtime: ChildDocumentRuntime
    _raw_attr = "_runtime"

    def __init__(self, runtime: ChildDocumentRuntime) -> None:
        """Bind a child-document snapshot and attach its managers.

        Args:
            runtime: Child-document runtime that owns the child snapshot.
        """
        object.__setattr__(self, "_runtime", runtime)
        object.__setattr__(self, "history", ChildHistoryManager(runtime))
        object.__setattr__(self, "images", ChildImagesManager(runtime))

    def __repr__(self) -> str:
        """Return a representation with parent/child ids, label, and fields."""
        label = (
            self.fields.get("displayLabel") or self.fields.get("title") or self.fields.get("name")
        )
        parts = [
            f"parent_type={self.parent_type!r}",
            f"parent_id={self.parent_id!r}",
            f"child_type={self.child_type!r}",
            f"child_id={self.child_id!r}",
        ]
        if label:
            parts.append(f"label={label!r}")
        preview = []
        # See helpers._document_repr_fields.
        for key in ("title",):
            value = self.fields.get(key)
            if value is None or value == label:
                continue
            preview.append(f"{key}={value!r}")
            if len(preview) == 2:
                break
        if preview:
            parts.append(f"fields={{ {', '.join(preview)} }}")
        return f"ChildDocument({', '.join(parts)})"

    def __eq__(self, other: object) -> bool:
        """Compare two child handles by parent, child type and child id."""
        # See Document.__eq__.
        if not isinstance(other, ChildDocument):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the child handle by parent, child type and child id."""
        return hash(self._identity())

    def _identity(self) -> tuple[str, str, str, str]:
        return (self.parent_type, self.parent_id, self.child_type, self.child_id)

    if not TYPE_CHECKING:
        # Hidden from type checkers: a visible ``__getattr__`` makes every unknown
        # attribute, typos included, type as ``Any``. Field values are not
        # attributes; this only makes the error say where they are.

        def __getattr__(self, name: str) -> Any:
            """Raise for an attribute the child document does not have, pointing to ``fields``.

            Args:
                name: The attribute name being accessed.

            Raises:
                AttributeError: Always. Read field values with ``fields[name]``
                    or ``get_field(name)``.
            """
            raise _unknown_attribute_error(self, name)

    def __setattr__(self, name: str, value: Any) -> None:
        """Allow internal attributes but reject direct field assignment.

        Args:
            name: The attribute name being assigned.
            value: The value being assigned.

        Raises:
            AttributeError: For any non-internal (child field) name, since
                autosave is off; the message points to ``update_fields`` /
                ``set_field``.
        """
        if name.startswith("_") or name in {"history", "images"}:
            object.__setattr__(self, name, value)
            return
        raise AttributeError(
            _autosave_disabled_message(
                owner_name=self.__class__.__name__,
                field_name=name,
                explicit_hint=f"update_fields({name}=...) or set_field({name!r}, ...)",
            )
        )

    @property
    def parent_type(self) -> str:
        """Entity type name of the parent document."""
        return cast(str, self._runtime.parent_type)

    @property
    def parent_id(self) -> str:
        """Document identifier of the parent document."""
        return cast(str, self._runtime.parent_id)

    @property
    def child_type(self) -> str:
        """Entity type name of this child document."""
        return cast(str, self._runtime.child_type)

    @property
    def child_id(self) -> str:
        """Document identifier of this child document."""
        return cast(str, self._runtime.child_id)

    @property
    def fields(self) -> dict[str, object]:
        """Mapping of this child document's field names to their values."""
        return _field_values(self._runtime.snapshot)

    @property
    def raw(self) -> PlainDocument:
        """The underlying generated ``Document`` snapshot for the child."""
        return cast(PlainDocument, self._runtime.snapshot)

    def fetch_entity_type_mode(self) -> str | None:
        """Return the storage mode of the child's entity type.

        Sends a request when nothing is cached.

        Returns:
            ``"MANAGED"`` or ``"SOURCE"``, from the cache when the entity type
            was loaded before and from one GET otherwise. ``None`` when the
            entity type cannot be found.

        Raises:
            DocumentOperationError: If the entity-type read fails; an unknown type returns ``None``.
        """
        # An attribute read that sent a blocking GET when nothing was cached
        # was the only way to ask; this explicit call replaced it.
        if self._runtime.entity_type_mode is not None:
            return cast(str, self._runtime.entity_type_mode)
        entity_type = self._runtime.entity_type()
        type_code = getattr(entity_type, "type_", UNSET) if entity_type is not None else UNSET
        return None if type_code is UNSET else cast(str, type_code)

    async def fetch_entity_type_mode_async(self) -> str | None:
        """Asynchronously return the storage mode of the child's entity type.

        See :meth:`fetch_entity_type_mode`.

        Returns:
            ``"MANAGED"`` or ``"SOURCE"``, from the cache when the entity type
            was loaded before and from one GET otherwise. ``None`` when the
            entity type cannot be found.

        Raises:
            DocumentOperationError: If the entity-type read fails; an unknown type returns ``None``.
        """
        # See fetch_entity_type_mode.
        if self._runtime.entity_type_mode is not None:
            return cast(str, self._runtime.entity_type_mode)
        entity_type = await self._runtime.entity_type_async()
        type_code = getattr(entity_type, "type_", UNSET) if entity_type is not None else UNSET
        return None if type_code is UNSET else cast(str, type_code)

    def refresh(self) -> ChildDocument:
        """Refresh the child-document snapshot from the service.

        Raises:
            DocumentNotFoundError: If the parent document no longer exists.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        self._runtime.refresh()
        return self

    async def refresh_async(self) -> ChildDocument:
        """Asynchronously refresh the child-document snapshot.

        Returns:
            This child document, holding the refreshed snapshot.

        Raises:
            DocumentNotFoundError: If the parent document no longer exists.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        await self._runtime.refresh_async()
        return self

    def get_field(self, name: str, default: object | None = None) -> object | None:
        """Return one child field value, or ``default`` when the child has no such field.

        Args:
            name: VI field name.
            default: Value to return when the field is absent.

        Returns:
            The field value from the current snapshot, or ``default``.
        """
        return self.fields.get(name, default)

    def require_field(self, name: str) -> object:
        """Return one child field value or raise when it is absent.

        Args:
            name: Field name.

        Returns:
            The field's value.

        Raises:
            KeyError: If the child document has no field of that name.
        """
        if name not in self.fields:
            raise KeyError(name)
        return self.fields[name]

    def delete(self) -> None:
        """Delete the child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If the child or parent entity type is a SOURCE type or the Data
                Hub refuses the write.
        """
        self._runtime.delete()

    async def delete_async(self) -> None:
        """Asynchronously delete the child document.

        Same lock window and precondition as :meth:`delete`.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If the child or parent entity type is a SOURCE type or the Data
                Hub refuses the write.
        """
        await self._runtime.delete_async()

    def update(self, mapping: Mapping[str, Any]) -> ChildDocument:
        """Update child-document field values from a mapping.

        Args:
            mapping: Child field names mapped to replacement values.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        self._runtime.update_field_values(mapping)
        return self

    async def update_async(self, mapping: Mapping[str, Any]) -> ChildDocument:
        """Asynchronously update child-document field values from a mapping.

        Args:
            mapping: Child field names mapped to replacement values.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        await self._runtime.update_field_values_async(mapping)
        return self

    def update_fields(self, **changes: Any) -> ChildDocument:
        """Update child-document field values from keyword arguments.

        Args:
            **changes: Child field names mapped to replacement values.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        return self.update(changes)

    async def update_fields_async(self, **changes: Any) -> ChildDocument:
        """Asynchronously update child-document field values from kwargs.

        Args:
            **changes: Child field names mapped to replacement values.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        return await self.update_async(changes)

    def set_field(self, name: str, value: Any) -> ChildDocument:
        """Update one child-document field explicitly.

        Args:
            name: Field name to update.
            value: Replacement value.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        self._runtime.set_field_value(name, value)
        return self

    async def set_field_async(self, name: str, value: Any) -> ChildDocument:
        """Asynchronously update one child-document field explicitly.

        Args:
            name: Field name to update.
            value: Replacement value.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        await self._runtime.set_field_value_async(name, value)
        return self

    def clear_fields(self, *names: str) -> ChildDocument:
        """Clear one or more child-document fields explicitly.

        Args:
            *names: Child field names to set to null. No names sends no request.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        if not names:
            return self
        self._runtime.update_field_values({name: None for name in names})
        return self

    async def clear_fields_async(self, *names: str) -> ChildDocument:
        """Asynchronously clear one or more child-document fields explicitly.

        Args:
            *names: Child field names to set to null. No names sends no request.

        Returns:
            The updated child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child no longer exists.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the child or parent
                entity type is a SOURCE type, or the Data Hub refuses the write.
        """
        # `clear_fields` had no twin, so an async caller that cleared a
        # child field ran the parent's locked write on the event loop thread.
        if not names:
            return self
        await self._runtime.update_field_values_async({name: None for name in names})
        return self

    def raw_dict(self) -> JsonObject:
        """Return the generated child-document payload as a deep-copied dictionary."""
        return cast(JsonObject, _clone_data(self.raw.to_dict()))

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable snapshot of the child-document wrapper."""
        return {
            "parent_type": self.parent_type,
            "parent_id": self.parent_id,
            "child_type": self.child_type,
            "child_id": self.child_id,
            "fields": cast(Any, _clone_data(self.fields)),
        }


class ChildDocumentCollection:
    """Manager for one child-relationship type under a parent document.

    Args:
        runtime: Parent document runtime used for child operations.
        child_type_name: VI child entity type name represented by the collection.
    """

    def __init__(self, runtime: DocumentRuntime, *, child_type_name: str) -> None:
        """Bind the collection to a parent runtime and a child type.

        Args:
            runtime: Parent document runtime used for child operations.
            child_type_name: VI child entity type name this collection manages.
        """
        self._runtime = runtime
        self._child_type_name = child_type_name

    def __repr__(self) -> str:
        """Return a representation naming the parent, child type, and entry points."""
        return (
            "ChildDocumentCollection("
            f"parent_type={self._runtime.document_type!r}, "
            f"parent_id={self._runtime.document_id!r}, "
            f"child_type={self._child_type_name!r}, "
            "call .list(), .get(...), or .create(...))"
        )

    def list(self, *, start: int = 0, limit: int = 40) -> builtins.list[ChildDocument]:
        """List child documents of this relationship type.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of child documents to return.

        Returns:
            Bound child-document wrappers.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        return self._list_page(start=start, limit=limit).items

    async def list_async(self, *, start: int = 0, limit: int = 40) -> builtins.list[ChildDocument]:
        """Asynchronously list child documents of this relationship type.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of child documents to return.

        Returns:
            Bound child-document wrappers.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        return (await self._list_page_async(start=start, limit=limit)).items

    def _list_page(self, *, start: int = 0, limit: int = 40) -> Page[ChildDocument]:
        """Fetch one page of child documents, keeping the Data Hub's count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of child documents to return.

        Returns:
            One page of bound child-document wrappers with the server's total.
        """
        # `get()` walks this listing to find a child by id. Returning a
        # bare list threw the Data Hub's own count away, so a page the server
        # clamped short ended that walk and an existing child read as missing --
        # the same failure already fixed for the unpaginated read.
        result = ensure_datahub_success(
            self._runtime.datahub_api.get_related_documents(
                entity_type_name=self._runtime.document_type,
                document_id=self._runtime.document_id,
                relationship_type_name=self._child_type_name,
                start=start,
                limit=limit,
            )
        )
        if result is None:
            return Page(items=[])
        items = getattr(result, "items", UNSET)
        if items is UNSET:
            return Page(items=[])
        raw = cast(list[PlainDocument], items)
        return Page(
            items=[
                self._bind_child(document)
                for document in raw
                if getattr(document, "id", UNSET) is not UNSET
            ],
            total=server_count(result),
            consumed=len(raw),
        )

    async def _list_page_async(self, *, start: int = 0, limit: int = 40) -> Page[ChildDocument]:
        """Asynchronously fetch one page of child documents, keeping the Data Hub's count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of child documents to return.

        Returns:
            One page of bound child-document wrappers with the server's total.
        """
        # See the sync twin.
        result = ensure_datahub_success(
            await self._runtime.datahub_api.get_related_documents_async(
                entity_type_name=self._runtime.document_type,
                document_id=self._runtime.document_id,
                relationship_type_name=self._child_type_name,
                start=start,
                limit=limit,
            )
        )
        if result is None:
            return Page(items=[])
        items = getattr(result, "items", UNSET)
        if items is UNSET:
            return Page(items=[])
        raw = cast(list[PlainDocument], items)
        return Page(
            items=[
                self._bind_child(document)
                for document in raw
                if getattr(document, "id", UNSET) is not UNSET
            ],
            total=server_count(result),
            consumed=len(raw),
        )

    def _bind_child(self, document: PlainDocument) -> ChildDocument:
        """Bind one raw child payload into a child-document wrapper.

        Args:
            document: Raw child payload from a related-documents page.

        Returns:
            The bound child document.
        """
        return self._child_handle(cast(str, document.id), document)

    def _bind_created_child(self, created_payload: dict[str, Any]) -> ChildDocument:
        """Bind the child a create added, from the parent write's answer.

        Args:
            created_payload: The new child's payload, from ``_match_created_child``.

        Returns:
            The bound child document.

        Raises:
            MalformedResponseError: When the payload does not identify the child.
        """
        child_id = _created_child_id(created_payload, child_type_name=self._child_type_name)
        return self._child_handle(child_id, PlainDocument.from_dict(created_payload))

    def _child_handle(self, child_id: str, snapshot: PlainDocument) -> ChildDocument:
        """Build a child handle under this collection's parent.

        Args:
            child_id: Child document identifier.
            snapshot: The child's payload.

        Returns:
            The bound child document.
        """
        return ChildDocument(
            ChildDocumentRuntime(
                datahub_api=self._runtime.datahub_api,
                files_api=self._runtime.files_api,
                folders_api=self._runtime.folders_api,
                sand_api=self._runtime.sand_api,
                parent_type=self._runtime.document_type,
                parent_id=self._runtime.document_id,
                child_type=self._child_type_name,
                child_id=child_id,
                snapshot=snapshot,
                parent_entity_type_mode=self._runtime.entity_type_mode,
                upload_folder_path=self._runtime.upload_folder_path,
                upload_folder_uri=self._runtime.upload_folder_uri,
                upload_folder_uri_cache=self._runtime.upload_folder_uri_cache,
            )
        )

    def _list_every(
        self, *, batch_size: int, max_items: int | None
    ) -> builtins.list[ChildDocument]:
        def fetch_page(start: int, limit: int) -> Page[ChildDocument]:
            return self._list_page(start=start, limit=limit)

        return [
            child
            for child in paginate(
                fetch_page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda child: child.child_id,
                label=f"Child document ({self._child_type_name}) listing",
            )
        ]

    async def _list_every_async(
        self, *, batch_size: int, max_items: int | None
    ) -> builtins.list[ChildDocument]:
        async def fetch_page(start: int, limit: int) -> Page[ChildDocument]:
            return await self._list_page_async(start=start, limit=limit)

        return [
            child
            async for child in paginate_async(
                fetch_page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda child: child.child_id,
                label=f"Child document ({self._child_type_name}) listing",
            )
        ]

    def get(self, *, child_id: str) -> ChildDocument | None:
        """Fetch one child document by child id.

        Args:
            child_id: Child document identifier.

        Returns:
            The bound child document, or ``None`` when it does not exist.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If the Data Hub refuses the read.
        """

        # Page through every child, not just the first page. A single
        # unpaginated list() (limit=40) reported the 41st+ child as missing,
        # so get()/delete() failed for an existing child on a large relationship.
        def fetch_page(start: int, limit: int) -> Page[ChildDocument]:
            return self._list_page(start=start, limit=limit)

        for child in paginate(
            fetch_page,
            page_size=40,
            id_of=lambda child: child.child_id,
            label=f"Child document ({self._child_type_name}) listing",
        ):
            if child.child_id == child_id:
                return child
        return None

    async def get_async(self, *, child_id: str) -> ChildDocument | None:
        """Asynchronously fetch one child document by child id.

        Args:
            child_id: Child document identifier.

        Returns:
            The bound child document, or ``None`` when it does not exist.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If the Data Hub refuses the read.
        """

        # See the sync twin.
        async def fetch_page(start: int, limit: int) -> Page[ChildDocument]:
            return await self._list_page_async(start=start, limit=limit)

        async for child in paginate_async(
            fetch_page,
            page_size=40,
            id_of=lambda child: child.child_id,
            label=f"Child document ({self._child_type_name}) listing",
        ):
            if child.child_id == child_id:
                return child
        return None

    def _serialized_child_fields(
        self, values: Mapping[str, Any], *, child_entity_type: EntityType | None
    ) -> dict[str, Any]:
        # Create serialized with whatever metadata it had and sent an
        # unknown or read-only field on to the server, while update refused the
        # same values before any request; with no readable child type it sent
        # the values uncoerced. Both now go through the validated serializer.
        # The id fields the payload strips or fills in below stay out of the
        # check, because the server owns them.
        child_id_field = f"{self._child_type_name}_id"
        parent_id_field = f"{self._runtime.document_type}_id"
        pending = {
            name: value
            for name, value in values.items()
            if name not in {child_id_field, parent_id_field}
        }
        serialized = _validated_serialized_field_values(
            pending,
            entity_type=child_entity_type,
            entity_name=self._child_type_name,
        )
        if parent_id_field in values:
            serialized[parent_id_field] = values[parent_id_field]
        return serialized

    def _child_payload(
        self,
        *,
        child_entity_type: EntityType | None,
        field_values: dict[str, Any] | None,
        extra: Mapping[str, Any],
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"objectTypeName": self._child_type_name}
        if field_values is not None:
            payload["fieldValues"] = self._serialized_child_fields(
                field_values, child_entity_type=child_entity_type
            )
        for key, value in extra.items():
            if key == "fieldValues" and isinstance(value, dict):
                payload["fieldValues"] = self._serialized_child_fields(
                    value, child_entity_type=child_entity_type
                )
            else:
                payload[key] = value
        payload.setdefault("fieldValues", {})
        child_fields = cast(dict[str, Any], payload["fieldValues"])
        parent_id_field = f"{self._runtime.document_type}_id"
        payload.pop("id", None)
        parent_id_value = self._runtime.field_value(parent_id_field)
        if isinstance(parent_id_value, str) and parent_id_value:
            child_fields.setdefault(parent_id_field, parent_id_value)
        child_type_id = getattr(child_entity_type, "id", UNSET)
        if child_type_id is not UNSET:
            payload.setdefault("objectTypeId", cast(int, child_type_id))
        child_type_version = getattr(child_entity_type, "version", UNSET)
        if child_type_version is not UNSET:
            payload.setdefault("objectTypeVersion", cast(int, child_type_version))
        return payload

    def _normalize_child_image_input(
        self,
        image: ChildImageCreateInput | Mapping[str, Any],
        *,
        index: int,
    ) -> ChildImageCreateInput:
        if isinstance(image, ChildImageCreateInput):
            return image
        if not isinstance(image, Mapping):
            raise DocumentRuntimeError(
                "Child image inputs must be ChildImageCreateInput or mapping values"
            )
        if "file" not in image:
            raise DocumentRuntimeError(
                f"Child image input at index {index} must include a 'file' value"
            )
        return ChildImageCreateInput(
            file=cast(Any, image["file"]),
            name=cast(str | None, image.get("name")),
            content_type=cast(str | None, image.get("content_type", image.get("contentType"))),
            category=cast(str | None, image.get("category")),
            description=cast(str | None, image.get("description")),
            display_order=cast(
                int | None,
                image.get("display_order", image.get("displayOrder")),
            ),
        )

    def _create_with_images(
        self,
        *,
        payload: dict[str, Any],
        images: Sequence[ChildImageCreateInput | Mapping[str, Any]],
    ) -> ChildDocument:
        # The sibling list the created child is matched against is
        # read under the lock (see ``_apply_patch_operations_locked``), as the
        # plain create does; the pre-lock snapshot only seeds the request.
        existing_children: list[Any] = []
        normalized_images = [
            self._normalize_child_image_input(image, index=index)
            for index, image in enumerate(images)
        ]
        staged_file_ids: list[str] = []
        file_operations: list[dict[str, Any]] = []
        patch_succeeded = False
        try:
            for image in normalized_images:
                sent_bytes, upload_metadata, file_name, mime_type = (
                    self._runtime._upload_file_resource(
                        file=image.file,
                        name=image.name,
                        content_type=image.content_type,
                    )
                )
                file_id = cast(str, upload_metadata.id)
                staged_file_ids.append(file_id)
                size = getattr(upload_metadata, "size", UNSET)
                content_type = getattr(upload_metadata, "content_type", UNSET)
                body: dict[str, Any] = {
                    "id": file_id,
                    "location": f"/files/files/{file_id}/content",
                    "name": file_name,
                    "type": (
                        cast(str, content_type)
                        if isinstance(content_type, str) and content_type
                        else mime_type
                    ),
                    "size": size if isinstance(size, int) else sent_bytes,
                }
                if image.category is not None:
                    body["category"] = image.category
                if image.description is not None:
                    body["description"] = image.description
                if image.display_order is not None:
                    body["displayOrder"] = image.display_order
                file_operations.append({"method": "CREATE", "body": body})

            payload["fileOperations"] = file_operations
            payload["isNew"] = True

            def build(locked_parent: EnrichedDocument) -> list[JsonPatchAddOperation]:
                existing_children.extend(
                    _field_values(locked_parent).get(self._child_type_name, [])
                )
                operations = [
                    JsonPatchAddOperation(
                        op="add",
                        path=f"/fieldValues/{self._child_type_name}/-",
                        value=payload,
                    )
                ]
                if getattr(locked_parent, "sheets", UNSET) is UNSET:
                    operations.append(JsonPatchAddOperation(op="add", path="/sheets", value=[]))
                return operations

            updated_parent = self._runtime._apply_patch_operations_locked(
                operation="Child create", build=build
            )
            patch_succeeded = True
        finally:
            if not patch_succeeded:
                # A failed cleanup was swallowed silently and the uploaded
                # file was orphaned with no trace. The helper logs it with the id.
                for file_id in staged_file_ids:
                    self._runtime._cleanup_detached_upload(file_id=file_id)
        updated_children = list(_field_values(updated_parent).get(self._child_type_name, []))
        created_payload = _match_created_child(
            existing=existing_children,
            updated=updated_children,
        )
        return self._bind_created_child(created_payload)

    async def _create_with_images_async(
        self,
        *,
        payload: dict[str, Any],
        images: Sequence[ChildImageCreateInput | Mapping[str, Any]],
    ) -> ChildDocument:
        # See the sync twin.
        existing_children: list[Any] = []
        normalized_images = [
            self._normalize_child_image_input(image, index=index)
            for index, image in enumerate(images)
        ]
        staged_file_ids: list[str] = []
        file_operations: list[dict[str, Any]] = []
        patch_succeeded = False
        try:
            for image in normalized_images:
                (
                    sent_bytes,
                    upload_metadata,
                    file_name,
                    mime_type,
                ) = await self._runtime._upload_file_resource_async(
                    file=image.file,
                    name=image.name,
                    content_type=image.content_type,
                )
                file_id = cast(str, upload_metadata.id)
                staged_file_ids.append(file_id)
                size = getattr(upload_metadata, "size", UNSET)
                content_type = getattr(upload_metadata, "content_type", UNSET)
                body: dict[str, Any] = {
                    "id": file_id,
                    "location": f"/files/files/{file_id}/content",
                    "name": file_name,
                    "type": (
                        cast(str, content_type)
                        if isinstance(content_type, str) and content_type
                        else mime_type
                    ),
                    "size": size if isinstance(size, int) else sent_bytes,
                }
                if image.category is not None:
                    body["category"] = image.category
                if image.description is not None:
                    body["description"] = image.description
                if image.display_order is not None:
                    body["displayOrder"] = image.display_order
                file_operations.append({"method": "CREATE", "body": body})

            payload["fileOperations"] = file_operations
            payload["isNew"] = True

            def build(locked_parent: EnrichedDocument) -> list[JsonPatchAddOperation]:
                existing_children.extend(
                    _field_values(locked_parent).get(self._child_type_name, [])
                )
                operations = [
                    JsonPatchAddOperation(
                        op="add",
                        path=f"/fieldValues/{self._child_type_name}/-",
                        value=payload,
                    )
                ]
                if getattr(locked_parent, "sheets", UNSET) is UNSET:
                    operations.append(JsonPatchAddOperation(op="add", path="/sheets", value=[]))
                return operations

            updated_parent = await self._runtime._apply_patch_operations_locked_async(
                operation="Child create", build=build
            )
            patch_succeeded = True
        finally:
            if not patch_succeeded:
                # See the sync twin.
                for file_id in staged_file_ids:
                    await self._runtime._cleanup_detached_upload_async(file_id=file_id)
        updated_children = list(_field_values(updated_parent).get(self._child_type_name, []))
        created_payload = _match_created_child(
            existing=existing_children,
            updated=updated_children,
        )
        return self._bind_created_child(created_payload)

    def create(
        self,
        *,
        field_values: dict[str, Any] | None = None,
        images: Sequence[ChildImageCreateInput | Mapping[str, Any]] | None = None,
        **extra: Any,
    ) -> ChildDocument:
        """Create a new child document under the current parent document.

        Args:
            field_values: Initial child field values keyed by VI field name.
            images: Optional image attachments to create with the child in one operation.
            **extra: Additional raw child payload properties forwarded to Data Hub.

        Returns:
            The created bound child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child entity type does not exist.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If the child or parent entity type is a SOURCE type, a field is
                unknown or not writable, a value does not fit its field, or the Data Hub refuses
                the write.
            MalformedResponseError: If the parent write succeeded but its answer does not
                identify the new child (a missing, null or empty id, or several new children
                because another writer added one). The child was probably created; refetch
                the parent's children before creating it again.
        """
        # The SOURCE-type check and the payload build each fetched the
        # child type, and the parent was read once more than the write used:
        # the locked write below reads it again under the lock, and that read
        # already raises when the parent is gone. The payload build validates
        # against this one read, as update does, and the image path reads the
        # parent under the lock too.
        child_entity_type = _mutable_entity_type(
            self._runtime.datahub_api,
            entity_type_name=self._child_type_name,
            operation="create",
            missing_is_none=False,
        )
        self._runtime.assert_mutable("update")
        payload = self._child_payload(
            child_entity_type=child_entity_type,
            field_values=field_values,
            extra=extra,
        )
        if images:
            parent_snapshot = ensure_datahub_success(
                self._runtime.datahub_api.get_document(
                    entity_type_name=self._runtime.document_type,
                    document_id=self._runtime.document_id,
                    depth="1",
                    include_display_label=True,
                )
            )
            if parent_snapshot is None:
                raise DocumentNotFoundError(
                    "Parent document "
                    f"{self._runtime.document_type}/{self._runtime.document_id} was not found",
                    status_code=404,
                )
            return self._create_with_images(
                payload=payload,
                images=images,
            )
        # Read the parent under its lock and write it back with a
        # precondition from that same read. The create used to read before the
        # lock and PUT with no precondition at all, so a sibling added in
        # between was silently dropped and could be mistaken for this one.
        locked_siblings: list[Any] = []

        def mutate(children: list[Any]) -> list[Any]:
            locked_siblings.extend(children)
            return [*children, payload]

        updated_parent, _ = _rewrite_children_locked(
            datahub_api=self._runtime.datahub_api,
            parent_type=self._runtime.document_type,
            parent_id=self._runtime.document_id,
            child_type=self._child_type_name,
            mutate=mutate,
        )
        updated_children = list(_field_values(updated_parent).get(self._child_type_name, []))
        created_payload = _match_created_child(
            existing=locked_siblings,
            updated=updated_children,
        )
        return self._bind_created_child(created_payload)

    async def create_async(
        self,
        *,
        field_values: dict[str, Any] | None = None,
        images: Sequence[ChildImageCreateInput | Mapping[str, Any]] | None = None,
        **extra: Any,
    ) -> ChildDocument:
        """Asynchronously create a new child document under the current parent document.

        Args:
            field_values: Initial child field values keyed by VI field name.
            images: Optional image attachments to create with the child in one operation.
            **extra: Additional raw child payload properties forwarded to Data Hub.

        Returns:
            The created bound child document.

        Raises:
            DocumentNotFoundError: If the parent document or the child entity type does not exist.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If the child or parent entity type is a SOURCE type, a field is
                unknown or not writable, a value does not fit its field, or the Data Hub refuses
                the write.
            MalformedResponseError: If the parent write succeeded but its answer does not
                identify the new child (a missing, null or empty id, or several new children
                because another writer added one). The child was probably created; refetch
                the parent's children before creating it again.
        """
        # See the sync twin.
        child_entity_type = await _mutable_entity_type_async(
            self._runtime.datahub_api,
            entity_type_name=self._child_type_name,
            operation="create",
            missing_is_none=False,
        )
        await self._runtime.assert_mutable_async("update")
        payload = self._child_payload(
            child_entity_type=child_entity_type,
            field_values=field_values,
            extra=extra,
        )
        if images:
            parent_snapshot = ensure_datahub_success(
                await self._runtime.datahub_api.get_document_async(
                    entity_type_name=self._runtime.document_type,
                    document_id=self._runtime.document_id,
                    depth="1",
                    include_display_label=True,
                )
            )
            if parent_snapshot is None:
                raise DocumentNotFoundError(
                    "Parent document "
                    f"{self._runtime.document_type}/{self._runtime.document_id} was not found",
                    status_code=404,
                )
            return await self._create_with_images_async(
                payload=payload,
                images=images,
            )
        # See the sync twin.
        locked_siblings: list[Any] = []

        def mutate(children: list[Any]) -> list[Any]:
            locked_siblings.extend(children)
            return [*children, payload]

        updated_parent, _ = await _rewrite_children_locked_async(
            datahub_api=self._runtime.datahub_api,
            parent_type=self._runtime.document_type,
            parent_id=self._runtime.document_id,
            child_type=self._child_type_name,
            mutate=mutate,
        )
        updated_children = list(_field_values(updated_parent).get(self._child_type_name, []))
        created_payload = _match_created_child(
            existing=locked_siblings,
            updated=updated_children,
        )
        return self._bind_created_child(created_payload)

    def delete(self, *, child_id: str) -> None:
        """Delete one child document by child id.

        Args:
            child_id: Child document identifier.

        Raises:
            DocumentNotFoundError: If the parent document or the child does not exist.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If the child or parent entity type is a SOURCE type or the Data
                Hub refuses the write.
        """
        child = self.get(child_id=child_id)
        if child is None:
            raise DocumentRuntimeError(
                f"Child document {self._child_type_name}/{child_id} was not found"
            )
        child.delete()

    async def delete_async(self, *, child_id: str) -> None:
        """Asynchronously delete one child document by child id.

        Args:
            child_id: Child document identifier.

        Raises:
            DocumentNotFoundError: If the parent document or the child does not exist.
            DocumentConflictError: If the parent is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If the child or parent entity type is a SOURCE type or the Data
                Hub refuses the write.
        """
        child = await self.get_async(child_id=child_id)
        if child is None:
            raise DocumentRuntimeError(
                f"Child document {self._child_type_name}/{child_id} was not found"
            )
        await child.delete_async()


class ChildrenManager:
    """Discovery and lookup helper for child-document relationships.

    Args:
        runtime: Parent document runtime used for child discovery.
    """

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the children manager to a parent document runtime.

        Args:
            runtime: Parent document runtime used for child discovery.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "ChildrenManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .types(), .list_all(), or .of(...))"
        )

    def types(self) -> builtins.list[str]:
        """List child entity types defined for the current parent entity type.

        Raises:
            DocumentOperationError: If the entity-type listing fails.
        """
        result = ensure_datahub_success(
            self._runtime.datahub_api.get_all_stored_objects(exclude_unauthorized=False)
        )
        if result is None:
            return []
        child_types: set[str] = set()
        for entity_type in cast(list[EntityType], result):
            name = getattr(entity_type, "name", UNSET)
            parent_name = getattr(entity_type, "parent_name", UNSET)
            if name is UNSET or parent_name is UNSET:
                continue
            if parent_name == self._runtime.document_type:
                child_types.add(cast(str, name))
        return sorted(child_types)

    async def types_async(self) -> builtins.list[str]:
        """Asynchronously list child entity types defined for the current parent entity type.

        Returns:
            The child entity type names, sorted.

        Raises:
            DocumentOperationError: If the entity-type listing fails.
        """
        result = ensure_datahub_success(
            await self._runtime.datahub_api.get_all_stored_objects_async(exclude_unauthorized=False)
        )
        if result is None:
            return []
        child_types: set[str] = set()
        for entity_type in cast(list[EntityType], result):
            name = getattr(entity_type, "name", UNSET)
            parent_name = getattr(entity_type, "parent_name", UNSET)
            if name is UNSET or parent_name is UNSET:
                continue
            if parent_name == self._runtime.document_type:
                child_types.add(cast(str, name))
        return sorted(child_types)

    def list_all(
        self,
        *,
        batch_size: int = 40,
        max_items: int | None = None,
    ) -> dict[str, builtins.list[ChildDocument]]:
        """List every child document of every known child type, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of children returned per
                child type.

        Returns:
            Mapping of child type name to every bound child document of that type.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a read.
        """
        if batch_size <= 0:
            raise DocumentOperationError("batch_size must be greater than 0")
        # This returned one page of 40 per child type, and nothing said
        # the listing was partial, unlike every other `_all` method.
        return {
            child_type: self.of(child_type)._list_every(batch_size=batch_size, max_items=max_items)
            for child_type in self.types()
        }

    async def list_all_async(
        self,
        *,
        batch_size: int = 40,
        max_items: int | None = None,
    ) -> dict[str, builtins.list[ChildDocument]]:
        """Asynchronously list every child document of every known child type.

        Pages each child type until it is exhausted, one type after another.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of children returned per
                child type.

        Returns:
            Mapping of child type name to every bound child document of that type.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a read.
        """
        if batch_size <= 0:
            raise DocumentOperationError("batch_size must be greater than 0")
        # See the sync twin.
        return {
            child_type: await self.of(child_type)._list_every_async(
                batch_size=batch_size, max_items=max_items
            )
            for child_type in await self.types_async()
        }

    def of(self, child_type_name: str) -> ChildDocumentCollection:
        """Return a collection helper for one child entity type name.

        Args:
            child_type_name: Child entity type name.

        Returns:
            A child-document collection helper.
        """
        return ChildDocumentCollection(self._runtime, child_type_name=child_type_name)

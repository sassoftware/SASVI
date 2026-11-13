# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The bound ``Document`` handle and the ``DocumentCollection`` that binds it.

A :class:`Document` carries a live snapshot plus the per-resource managers from
:mod:`sasvi.documents._managers`. Field values are read through ``fields`` or
``get_field()``, never as attributes, and mutations go through explicit,
autosave-off methods.
:class:`DocumentCollection` fetches, lists and creates documents and binds each
one to a handle.

The two classes reference each other. The collection binds ``Document``
handles, and a handle reaches its workspace nodes and workflow tasks through
the collection that bound it, or through one it builds when it was bound
without one. They share this module so that the reference is not an import
cycle. Child documents, the create rules and the read request builders live in
their own modules.
"""

from __future__ import annotations

import builtins
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, TypeVar, cast, overload

from .._document_runtime import (
    DocumentRuntime,
    DocumentRuntimeError,
    _document_label,
    _field_values,
    ensure_datahub_success,
)
from .._filters import filter_and
from .._generated.datahub.models.enriched_document import EnrichedDocument
from .._generated.datahub.types import UNSET
from .._service_utils import Page, collection_items, paginate, paginate_async, server_count
from .._typing import JsonObject
from ..api import DatahubAPI, FilesAPI, FoldersAPI, SandAPI, WorkflowsAPI
from ..entities.base import BaseVIEntity
from ..errors import DocumentOperationError
from ..handles import RawBackedHandle, raw_get

# sasvi.workflows no longer imports sasvi.documents, so this is a plain import.
# It was deferred into two methods to hold the cycle apart.
from ..workflows.service import WorkflowTasksService
from ._bulk import (
    BulkLinkOperationResult,
    BulkOperationResult,
    JobHandle,
    bulk_upsert_documents,
    bulk_upsert_documents_async,
    bulk_upsert_links,
    bulk_upsert_links_async,
    submit_async_job,
    submit_async_job_async,
)
from ._children import ChildrenManager
from ._create import create_document, create_document_async
from ._managers import (
    AttachmentsManager,
    CommentsManager,
    ConditionsManager,
    HistoryManager,
    ImagesManager,
    RelationshipsManager,
)
from ._payloads import _clone_data
from ._reads import (
    _ENRICHED_DOCUMENT_ACCEPT_ITEM,
    _GET_MANY_CHUNK,
    _chunked,
    _collect_by_id,
    _distinct_document_ids,
    _document_filter,
    _document_filter_request,
    _document_id_request,
    _id_lookup_page,
    _raw_id,
)
from ._relationships import DocumentRelationshipsService
from .helpers import (
    _autosave_disabled_message,
    _document_repr_fields,
    _unknown_attribute_error,
    _workflow_filter_eq,
)
from .insights import InsightsManager
from .workspaces import WorkspacesManager

if TYPE_CHECKING:
    from .._document_runtime_core import JsonPatchOperation
    from .._protocols import EntityEventMetadataProtocol
    from ..admin.service import EntityEventItem
    from ..workflows import WorkflowTask

DocT = TypeVar("DocT", bound="Document")

_DOCUMENT_INTERNALS = {
    "_runtime",
    "comments",
    "attachments",
    "images",
    "insights",
    "workspaces",
    "relationships",
    "conditions",
    "history",
    "children",
}


def _node_document_lookup(
    runtime: DocumentRuntime, documents: DocumentCollection | None
) -> Callable[[str, str], Document | None]:
    """Return what resolves a workspace node to its bound document.

    Args:
        runtime: Runtime of the document that owns the workspace.
        documents: The collection that bound that document, when there is one.

    Returns:
        A lookup through ``documents``. For a document bound without a
        collection, a lookup through one built from the runtime's namespaces.
    """

    def lookup(entity_type_name: str, document_id: str) -> Document | None:
        collection = documents
        if collection is None:
            collection = DocumentCollection(
                datahub_api=runtime.datahub_api,
                files_api=runtime.files_api,
                folders_api=runtime.folders_api,
                sand_api=runtime.sand_api,
                upload_folder_path=cast(
                    str, getattr(runtime, "upload_folder_path", "/visual-investigator")
                ),
                upload_folder_uri=cast("str | None", getattr(runtime, "upload_folder_uri", None)),
            )
        return collection.get(entity_type_name=entity_type_name, document_id=document_id)

    return lookup


class Document(RawBackedHandle):
    """Bound Data Hub document with convenience managers for related resources.

    Args:
        runtime: Internal runtime that owns the document snapshot and mutation logic.
    """

    comments: CommentsManager
    attachments: AttachmentsManager
    images: ImagesManager
    insights: InsightsManager
    workspaces: WorkspacesManager
    relationships: RelationshipsManager
    conditions: ConditionsManager
    history: HistoryManager
    children: ChildrenManager
    _runtime: DocumentRuntime
    _raw_attr = "_runtime"

    def __init__(
        self,
        runtime: DocumentRuntime,
        *,
        workflows_api: WorkflowsAPI | None = None,
        documents: DocumentCollection | None = None,
        current_username: str | None = None,
    ) -> None:
        """Bind a document snapshot and attach its related-resource managers.

        Args:
            runtime: Runtime that owns the document snapshot and mutation logic.
            workflows_api: Optional generated Workflows namespace for workflow
                task operations.
            documents: Optional owning :class:`DocumentCollection`, used for
                operations that need sibling-document access.
            current_username: Optional username of the calling user, used for
                checkout and ownership checks.
        """
        object.__setattr__(self, "_runtime", runtime)
        object.__setattr__(self, "_workflows_api", workflows_api)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_current_username", current_username)
        object.__setattr__(self, "comments", CommentsManager(runtime))
        object.__setattr__(self, "attachments", AttachmentsManager(runtime))
        object.__setattr__(self, "images", ImagesManager(runtime))
        object.__setattr__(self, "insights", InsightsManager(runtime))
        object.__setattr__(
            self,
            "workspaces",
            WorkspacesManager(runtime, document_lookup=_node_document_lookup(runtime, documents)),
        )
        object.__setattr__(self, "relationships", RelationshipsManager(runtime))
        object.__setattr__(self, "conditions", ConditionsManager(runtime))
        object.__setattr__(self, "history", HistoryManager(runtime))
        object.__setattr__(self, "children", ChildrenManager(runtime))

    def __repr__(self) -> str:
        """Return a representation with the document's key fields."""
        return f"{self.__class__.__name__}({_document_repr_fields(self)})"

    def __eq__(self, other: object) -> bool:
        """Compare two handles by document type and id, whatever snapshot each holds."""
        # Equality was identity, so two handles for one document (`get`
        # twice, or `get` and `get_many`) were unequal and both landed in a set.
        if not isinstance(other, Document):
            return NotImplemented
        return (self.document_type, self.document_id) == (other.document_type, other.document_id)

    def __hash__(self) -> int:
        """Hash the handle by document type and id."""
        return hash((self.document_type, self.document_id))

    if not TYPE_CHECKING:
        # Hidden from type checkers: a visible ``__getattr__`` makes every unknown
        # attribute, typos included, type as ``Any``. Field values are not
        # attributes; this only makes the error say where they are.

        def __getattr__(self, name: str) -> Any:
            """Raise for an attribute the document does not have, pointing to ``fields``.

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
            AttributeError: For any non-internal (document field) name, since
                autosave is off; the message points to ``update_fields`` /
                ``set_field``.
        """
        if name.startswith("_") or name in _DOCUMENT_INTERNALS:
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
    def document_type(self) -> str:
        """VI entity type name (e.g. ``"alerts"``, ``"persons"``)."""
        runtime = cast(DocumentRuntime, object.__getattribute__(self, "_runtime"))
        return cast(str, runtime.document_type)

    @property
    def document_id(self) -> str:
        """VI document identifier within the entity type."""
        runtime = cast(DocumentRuntime, object.__getattribute__(self, "_runtime"))
        return cast(str, runtime.document_id)

    @property
    def fields(self) -> dict[str, object]:
        """Mapping of this document's field names to their current values."""
        return _field_values(self._runtime.snapshot)

    @property
    def raw(self) -> EnrichedDocument:
        """The underlying generated ``EnrichedDocument`` snapshot."""
        runtime = cast(DocumentRuntime, object.__getattribute__(self, "_runtime"))
        return cast(EnrichedDocument, runtime.snapshot)

    @property
    def label(self) -> str | None:
        """Human-readable display label for the document, if resolvable."""
        return _document_label(self._runtime.snapshot)

    def fetch_entity_type_mode(self) -> str | None:
        """Return the storage mode of the document's entity type.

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
        return cast("str | None", self._runtime.fetch_entity_type_mode())

    async def fetch_entity_type_mode_async(self) -> str | None:
        """Asynchronously return the storage mode of the document's entity type.

        See :meth:`fetch_entity_type_mode`.

        Returns:
            ``"MANAGED"`` or ``"SOURCE"``, from the cache when the entity type
            was loaded before and from one GET otherwise. ``None`` when the
            entity type cannot be found.

        Raises:
            DocumentOperationError: If the entity-type read fails; an unknown type returns ``None``.
        """
        # See fetch_entity_type_mode.
        return cast("str | None", await self._runtime.fetch_entity_type_mode_async())

    def _entity_event_metadata(self) -> EntityEventMetadataProtocol:
        # This imported sasvi.admin inside the function to build the record
        # itself, the edge that kept sasvi.documents and sasvi.admin in one import
        # cycle. The client injects the provider into its collection.
        provider = cast(
            "EntityEventMetadataProtocol | None",
            getattr(getattr(self, "_documents", None), "_entity_event_metadata", None),
        )
        if provider is None:
            raise DocumentRuntimeError(
                "Document event item lookup requires entity metadata support"
            )
        return provider

    def location_items(self) -> builtins.list[EntityEventItem]:
        """Return configured location event items for this document's type.

        Returns:
            The location event items, empty when the entity type is unknown or
            has none.

        Raises:
            DocumentOperationError: When the document's collection was built
                without ``entity_event_metadata``. ``SVIClient`` supplies it.
        """
        provider = self._entity_event_metadata()
        entity_type = self._runtime.entity_type()
        if entity_type is None:
            return []
        return provider.location_items(entity_type)

    async def location_items_async(self) -> builtins.list[EntityEventItem]:
        """Asynchronously return configured location event items for this document's type.

        Returns:
            The location event items, empty when the entity type is unknown or
            has none.

        Raises:
            DocumentOperationError: When the document's collection was built
                without ``entity_event_metadata``. ``SVIClient`` supplies it.
        """
        provider = self._entity_event_metadata()
        entity_type = await self._runtime.entity_type_async()
        if entity_type is None:
            return []
        return await provider.location_items_async(entity_type)

    def time_items(self) -> builtins.list[EntityEventItem]:
        """Return configured time event items for this document's type.

        Returns:
            The time event items, empty when the entity type is unknown or has
            none.

        Raises:
            DocumentOperationError: When the document's collection was built
                without ``entity_event_metadata``. ``SVIClient`` supplies it.
        """
        provider = self._entity_event_metadata()
        entity_type = self._runtime.entity_type()
        if entity_type is None:
            return []
        return provider.time_items(entity_type)

    async def time_items_async(self) -> builtins.list[EntityEventItem]:
        """Asynchronously return configured time event items for this document's type.

        Returns:
            The time event items, empty when the entity type is unknown or has
            none.

        Raises:
            DocumentOperationError: When the document's collection was built
                without ``entity_event_metadata``. ``SVIClient`` supplies it.
        """
        provider = self._entity_event_metadata()
        entity_type = await self._runtime.entity_type_async()
        if entity_type is None:
            return []
        return await provider.time_items_async(entity_type)

    def time_location_items(self) -> builtins.list[EntityEventItem]:
        """Return configured time-location event items for this document's type.

        Returns:
            The time-location event items, empty when the entity type is
            unknown or has none.

        Raises:
            DocumentOperationError: When the document's collection was built
                without ``entity_event_metadata``. ``SVIClient`` supplies it.
        """
        provider = self._entity_event_metadata()
        entity_type = self._runtime.entity_type()
        if entity_type is None:
            return []
        return provider.time_location_items(entity_type)

    async def time_location_items_async(self) -> builtins.list[EntityEventItem]:
        """Asynchronously return configured time-location event items for this document's type.

        Returns:
            The time-location event items, empty when the entity type is
            unknown or has none.

        Raises:
            DocumentOperationError: When the document's collection was built
                without ``entity_event_metadata``. ``SVIClient`` supplies it.
        """
        provider = self._entity_event_metadata()
        entity_type = await self._runtime.entity_type_async()
        if entity_type is None:
            return []
        return await provider.time_location_items_async(entity_type)

    def checkout_state(self) -> JsonObject:
        """Fetch the current-user checkout state for this document.

        :meth:`to_dict` does not carry these fields, so serializing a document
        stays local and asking the service about the lock is an explicit call.

        Returns:
            ``is_checked_out_by_me`` and ``checkout_status`` for this document.

        Raises:
            DocumentOperationError: If the lock query fails for a reason other than a missing lock,
                which reads as not checked out.
        """
        # ``to_dict`` fetched these lock fields, so serializing a document sent requests.
        result = ensure_datahub_success(
            self._runtime.datahub_api.get_is_document_locked(
                type_=self.document_type,
                id=self.document_id,
            ),
            missing_is_none=True,
        )
        checked_out = bool(result)
        return {
            "is_checked_out_by_me": checked_out,
            "checkout_status": ("checked_out_by_me" if checked_out else "not_checked_out_by_me"),
        }

    async def checkout_state_async(self) -> JsonObject:
        """Asynchronously fetch the current-user checkout state.

        Returns:
            ``is_checked_out_by_me`` and ``checkout_status`` for this document.

        Raises:
            DocumentOperationError: If the lock query fails for a reason other than a missing lock,
                which reads as not checked out.
        """
        result = ensure_datahub_success(
            await self._runtime.datahub_api.get_is_document_locked_async(
                type_=self.document_type,
                id=self.document_id,
            ),
            missing_is_none=True,
        )
        checked_out = bool(result)
        return {
            "is_checked_out_by_me": checked_out,
            "checkout_status": ("checked_out_by_me" if checked_out else "not_checked_out_by_me"),
        }

    def release_lock(self, *, force: bool = False) -> bool:
        """Release a lock that an interrupted write left on this document.

        A killed process, a second Ctrl-C, or an event loop torn down straight
        after a cancellation can leave the document locked. Without ``force``
        the service is first asked whether the calling user holds the lock, and
        nothing is released when it says no. With ``force`` the release is sent
        without that check.

        Args:
            force: Send the release without checking the lock first.

        Returns:
            ``True`` when a release was sent and accepted, ``False`` when the
            calling user holds no lock: the check said so and nothing was
            sent, or the release itself answered 404.

        Raises:
            SVIError: When the service refuses the release or the request fails.
        """
        # An interrupted write left the document locked and no call cleared it.
        return bool(self._runtime.release_lock(force=force))

    async def release_lock_async(self, *, force: bool = False) -> bool:
        """Asynchronously release a lock that an interrupted write left behind.

        See :meth:`release_lock`.

        Args:
            force: Send the release without checking the lock first.

        Returns:
            ``True`` when a release was sent and accepted, ``False`` when the
            calling user holds no lock: the check said so and nothing was
            sent, or the release itself answered 404.

        Raises:
            SVIError: When the service refuses the release or the request fails.
        """
        # See release_lock.
        return bool(await self._runtime.release_lock_async(force=force))

    def refresh(self) -> Document:
        """Refresh the document snapshot from the service.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        self._runtime.refresh()
        return self

    async def refresh_async(self) -> Document:
        """Asynchronously refresh the document snapshot from the service.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        await self._runtime.refresh_async()
        return self

    def get_field(self, name: str, default: object | None = None) -> object | None:
        """Return one field value, or ``default`` when the document has no such field.

        Args:
            name: VI field name.
            default: Value to return when the field is absent.

        Returns:
            The field value from the current snapshot, or ``default``.
        """
        return self.fields.get(name, default)

    def require_field(self, name: str) -> object:
        """Return one field value or raise when it is absent.

        Args:
            name: Field name.

        Returns:
            The field's value.

        Raises:
            KeyError: If the document has no field of that name.
        """
        if name not in self.fields:
            raise KeyError(name)
        return self.fields[name]

    def delete(self) -> None:
        """Delete the document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user.
            DocumentOperationError: If the entity type is a SOURCE type or the Data Hub refuses the
                delete.
        """
        self._runtime.delete()

    async def delete_async(self) -> None:
        """Asynchronously delete the document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user.
            DocumentOperationError: If the entity type is a SOURCE type or the Data Hub refuses the
                delete.
        """
        await self._runtime.delete_async()

    def current_tasks(
        self,
        *,
        include_only_workable_tasks: bool = False,
    ) -> builtins.list[WorkflowTask]:
        """List every workflow task whose target is the current document.

        Pages through the service until it is exhausted, so a document with
        more tasks than fit on one page is listed in full.

        Args:
            include_only_workable_tasks: Whether to omit non-workable tasks.

        Returns:
            Bound workflow task wrappers for this document.

        Raises:
            DocumentOperationError: If the document was bound without workflows
                support.
            WorkflowOperationError: If the workflow service refuses the task
                query.
            IncompleteListingError: When the listing stops advancing or hits
                the page cap before the service is exhausted.
        """
        workflows_api = cast(WorkflowsAPI | None, getattr(self, "_workflows_api", None))
        if workflows_api is None:
            raise DocumentRuntimeError("Document workflow task lookup requires workflows support")
        service = WorkflowTasksService(
            workflows_api=workflows_api,
            documents=cast(DocumentCollection | None, getattr(self, "_documents", None)),
            current_username=cast(str | None, getattr(self, "_current_username", None)),
        )
        # This read one default page of 20 and returned it as the
        # document's tasks, with nothing saying more existed.
        return service.list_all(
            include_only_workable_tasks=include_only_workable_tasks,
            filter=cast(
                str,
                filter_and(
                    _workflow_filter_eq("entityName", self.document_type),
                    _workflow_filter_eq("entityInstanceId", self.document_id),
                ),
            ),
        )

    async def current_tasks_async(
        self,
        *,
        include_only_workable_tasks: bool = False,
    ) -> builtins.list[WorkflowTask]:
        """Asynchronously list every workflow task whose target is the current document.

        See :meth:`current_tasks`: the listing pages until the service is
        exhausted.

        Args:
            include_only_workable_tasks: Whether to omit non-workable tasks.

        Returns:
            Bound workflow task wrappers for this document.

        Raises:
            DocumentOperationError: If the document was bound without workflows
                support.
            WorkflowOperationError: If the workflow service refuses the task
                query.
            IncompleteListingError: When the listing stops advancing or hits
                the page cap before the service is exhausted.
        """
        # A document from ``get_async`` or async hydration could only
        # list its tasks with the sync method, which blocked the event loop.
        workflows_api = cast(WorkflowsAPI | None, getattr(self, "_workflows_api", None))
        if workflows_api is None:
            raise DocumentRuntimeError("Document workflow task lookup requires workflows support")
        service = WorkflowTasksService(
            workflows_api=workflows_api,
            documents=cast(DocumentCollection | None, getattr(self, "_documents", None)),
            current_username=cast(str | None, getattr(self, "_current_username", None)),
        )
        # See the sync twin.
        return await service.list_all_async(
            include_only_workable_tasks=include_only_workable_tasks,
            filter=cast(
                str,
                filter_and(
                    _workflow_filter_eq("entityName", self.document_type),
                    _workflow_filter_eq("entityInstanceId", self.document_id),
                ),
            ),
        )

    def update(self, mapping: Mapping[str, Any]) -> Document:
        """Update document fields from a mapping.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        self._runtime.update_field_values(mapping)
        return self

    async def update_async(self, mapping: Mapping[str, Any]) -> Document:
        """Asynchronously update document fields from a mapping.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        await self._runtime.update_field_values_async(mapping)
        return self

    def prepare_update(self, mapping: Mapping[str, Any]) -> Sequence[JsonPatchOperation]:
        """Validate a field update and build its patch, without writing anything.

        Use it with :meth:`apply_update` when a step that cannot be undone sits
        between the validation and the write. ``update`` is the two in one call.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The patch operations for :meth:`apply_update`. Empty when
            ``mapping`` is empty.

        Raises:
            DocumentRuntimeError: When the entity type is SOURCE, a field is
                unknown or not writable, or the metadata cannot be resolved.
        """
        # WorkflowTask.complete reached through ``_runtime`` for this, so
        # only a real Document could be validated before the completion PUT and
        # sasvi.workflows had to import the class to tell.
        return cast("Sequence[JsonPatchOperation]", self._runtime.prepare_field_update(mapping))

    async def prepare_update_async(
        self, mapping: Mapping[str, Any]
    ) -> Sequence[JsonPatchOperation]:
        """Asynchronously validate a field update and build its patch.

        Args:
            mapping: Field names mapped to replacement values.

        Returns:
            The patch operations for :meth:`apply_update_async`. Empty when
            ``mapping`` is empty.

        Raises:
            DocumentRuntimeError: When the entity type is SOURCE, a field is
                unknown or not writable, or the metadata cannot be resolved.
        """
        return cast(
            "Sequence[JsonPatchOperation]",
            await self._runtime.prepare_field_update_async(mapping),
        )

    def apply_update(self, operations: Sequence[JsonPatchOperation]) -> Document:
        """Write the patch built by :meth:`prepare_update`.

        Args:
            operations: Patch operations from :meth:`prepare_update`.

        Returns:
            The updated bound document.

        Raises:
            DocumentOperationError: When the Data Hub rejects the write.
        """
        self._runtime.apply_field_update(operations)
        return self

    async def apply_update_async(self, operations: Sequence[JsonPatchOperation]) -> Document:
        """Asynchronously write the patch built by :meth:`prepare_update_async`.

        Args:
            operations: Patch operations from :meth:`prepare_update_async`.

        Returns:
            The updated bound document.

        Raises:
            DocumentOperationError: When the Data Hub rejects the write.
        """
        await self._runtime.apply_field_update_async(operations)
        return self

    def update_fields(self, **changes: Any) -> Document:
        """Update document fields from keyword arguments.

        Args:
            **changes: Field names mapped to replacement values.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        return self.update(changes)

    async def update_fields_async(self, **changes: Any) -> Document:
        """Asynchronously update document fields from keyword arguments.

        Args:
            **changes: Field names mapped to replacement values.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        return await self.update_async(changes)

    def set_field(self, name: str, value: Any) -> Document:
        """Update one document field explicitly.

        Args:
            name: Field name to update.
            value: Replacement value.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        self._runtime.set_field_value(name, value)
        return self

    async def set_field_async(self, name: str, value: Any) -> Document:
        """Asynchronously update one document field explicitly.

        Args:
            name: Field name to update.
            value: Replacement value.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        await self._runtime.set_field_value_async(name, value)
        return self

    def clear_fields(self, *names: str) -> Document:
        """Clear one or more document fields explicitly.

        Args:
            *names: Field names to set to null. No names sends no request.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        if not names:
            return self
        self._runtime.update_field_values({name: None for name in names})
        return self

    async def clear_fields_async(self, *names: str) -> Document:
        """Asynchronously clear one or more document fields explicitly.

        Args:
            *names: Field names to set to null. No names sends no request.

        Returns:
            The updated bound document.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
            DocumentConflictError: If the document is locked by another user or changed since it was
                read (412).
            DocumentOperationError: If a field is unknown or not writable, the entity type is a
                SOURCE type, or the Data Hub refuses the write.
        """
        # `clear_fields` had no twin, so an async caller that cleared a
        # field ran a locked write on the event loop thread.
        if not names:
            return self
        await self._runtime.update_field_values_async({name: None for name in names})
        return self

    def raw_dict(self) -> JsonObject:
        """Return the generated document payload as a deep-copied dictionary."""
        return cast(JsonObject, _clone_data(self.raw.to_dict()))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the state already loaded.

        It issues no requests. ``entity_type_mode`` and ``is_external`` are
        ``None`` when the entity type has not been loaded yet, rather than a
        fabricated value; call :meth:`checkout_state` for live lock status.

        Returns:
            The loaded document state. Network-backed fields that have not been
            loaded are ``None``.
        """
        # This used to read the lock state and the entity-type
        # metadata, so serializing a document issued up to two blocking HTTP GETs. The
        # CLI's generic JSON conversion calls ``to_dict()`` on anything that has it and
        # recurses into lists, which turned rendering N documents into up to 2N requests
        # from a ``json.dumps`` call site, and made serializing depend on connectivity,
        # extra authorization and client lifetime.
        # Read the cache directly. ``fetch_entity_type_mode`` fetches on a miss,
        # which is exactly what this method must not do.
        mode = self._runtime.entity_type_mode
        return {
            "document_type": self.document_type,
            "document_id": self.document_id,
            "label": self.label,
            "fields": cast(Any, _clone_data(self.fields)),
            "entity_type_mode": mode,
            "is_external": None if mode is None else mode == "SOURCE",
        }


class DocumentCollection:
    """Service for fetching, listing, and creating bound documents.

    Args:
        datahub_api: Generated Data Hub namespace used for API calls.
    """

    relationships: DocumentRelationshipsService

    def __init__(
        self,
        *,
        datahub_api: DatahubAPI,
        files_api: FilesAPI | None = None,
        folders_api: FoldersAPI | None = None,
        sand_api: SandAPI | None = None,
        workflows_api: WorkflowsAPI | None = None,
        current_username: str | None = None,
        upload_folder_path: str = "/visual-investigator",
        upload_folder_uri: str | None = None,
        entity_event_metadata: EntityEventMetadataProtocol | None = None,
    ) -> None:
        """Configure the document service with its backing API namespaces.

        Args:
            datahub_api: Generated Data Hub namespace used for API calls.
            files_api: Optional generated Files namespace for attachments.
            folders_api: Optional generated Folders namespace for managed
                upload folders.
            sand_api: Optional generated SAND namespace for entity-type
                metadata lookups.
            workflows_api: Optional generated Workflows namespace for workflow
                task operations.
            current_username: Optional username of the calling user, used for
                checkout and ownership checks.
            upload_folder_path: Default managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.
            entity_event_metadata: Optional reader of an entity type's event
                items, for ``Document.location_items()`` and its siblings.
                ``SVIClient`` supplies the one from ``sasvi.admin``.
        """
        self._datahub_api = datahub_api
        self._entity_event_metadata = entity_event_metadata
        self._files_api = files_api
        self._folders_api = folders_api
        self._sand_api = sand_api
        self._workflows_api = workflows_api
        self._current_username = current_username
        self._upload_folder_path = upload_folder_path
        self._upload_folder_uri = upload_folder_uri
        self._upload_folder_uri_cache: dict[tuple[str | None, str | None], str] = {}
        self.relationships = DocumentRelationshipsService(datahub_api=datahub_api)

    def get(self, *, entity_type_name: str, document_id: str) -> Document | None:
        """Fetch a document by type and id.

        Args:
            entity_type_name: Visual Investigator entity type name.
            document_id: Data Hub document identifier.

        Returns:
            A bound document, or `None` when it does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read, or returns
                a payload without an id and no id is available to bind.
        """
        snapshot = ensure_datahub_success(
            self._datahub_api.get_document(
                entity_type_name=entity_type_name,
                document_id=document_id,
                include_display_label=True,
            ),
            missing_is_none=True,
        )
        if snapshot is None:
            return None
        return self._bind_document(
            entity_type_name, cast(EnrichedDocument, snapshot), fallback_id=document_id
        )

    async def get_async(self, *, entity_type_name: str, document_id: str) -> Document | None:
        """Asynchronously fetch a document by type and id.

        Args:
            entity_type_name: Visual Investigator entity type name.
            document_id: Data Hub document identifier.

        Returns:
            A bound document, or `None` when it does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read, or returns
                a payload without an id and no id is available to bind.
        """
        snapshot = ensure_datahub_success(
            await self._datahub_api.get_document_async(
                entity_type_name=entity_type_name,
                document_id=document_id,
                include_display_label=True,
            ),
            missing_is_none=True,
        )
        if snapshot is None:
            return None
        return self._bind_document(
            entity_type_name, cast(EnrichedDocument, snapshot), fallback_id=document_id
        )

    def _runtime_for(
        self, entity_type_name: str, document_id: str, snapshot: EnrichedDocument
    ) -> DocumentRuntime:
        # Five hand-copied ``DocumentRuntime(...)`` builders, four of them
        # in the alerts layer, drifted apart, and an alert built by one
        # of the copies could not list its tasks. Every handle gets its runtime
        # here, so the collection's private state is read in one place.
        return DocumentRuntime(
            datahub_api=self._datahub_api,
            files_api=self._files_api,
            folders_api=self._folders_api,
            sand_api=self._sand_api,
            document_type=entity_type_name,
            document_id=document_id,
            snapshot=snapshot,
            upload_folder_path=self._upload_folder_path,
            upload_folder_uri=self._upload_folder_uri,
            upload_folder_uri_cache=self._upload_folder_uri_cache,
        )

    @overload
    def _bind_document(
        self,
        entity_type_name: str,
        snapshot: EnrichedDocument,
        *,
        fallback_id: str | None = None,
        factory: None = None,
    ) -> Document: ...

    @overload
    def _bind_document(
        self,
        entity_type_name: str,
        snapshot: EnrichedDocument,
        *,
        fallback_id: str | None = None,
        factory: Callable[..., DocT],
    ) -> DocT: ...

    def _bind_document(
        self,
        entity_type_name: str,
        snapshot: EnrichedDocument,
        *,
        fallback_id: str | None = None,
        factory: Callable[..., Document] | None = None,
    ) -> Document:
        # str() of a missing id binds the literal "None" (or the UNSET
        # repr), so every later call on the handle addresses a document that
        # does not exist. Prefer the payload id, fall back to the id the caller
        # asked for, and refuse to bind when neither is known.
        payload_id = raw_get(snapshot, "id")
        if payload_id is not None and payload_id is not UNSET and payload_id != "":
            document_id = str(payload_id)
        elif fallback_id:
            document_id = fallback_id
        else:
            raise DocumentOperationError(
                f"Data Hub returned a {entity_type_name!r} document without an id; "
                "cannot bind it to a document handle"
            )
        # A subclass handle (``Alert``) is built through ``factory`` so it
        # gets the same workflows namespace and username a ``Document`` gets.
        return (factory or Document)(
            self._runtime_for(entity_type_name, document_id, snapshot),
            workflows_api=self._workflows_api,
            documents=self,
            current_username=self._current_username,
        )

    def _bind_documents(
        self, entity_type_name: str, snapshots: Iterable[EnrichedDocument]
    ) -> builtins.list[Document]:
        return [
            self._bind_document(entity_type_name, snapshot)
            for snapshot in snapshots
            if getattr(snapshot, "id", UNSET) is not UNSET
        ]

    def list(
        self,
        *,
        entity_type_name: str,
        start: int = 0,
        limit: int = 40,
        depth: str = "0",
        filter_: str | None = None,
        where: Mapping[str, str | int | float | bool] | None = None,
        sort_by: str | None = None,
    ) -> builtins.list[Document]:
        """List documents for an entity type, optionally filtered and sorted.

        Without ``filter_``, ``where``, or ``sort_by`` this is the plain
        collection read. With any of them the Data Hub's filtered read is used,
        which accepts a reduced filter grammar: only ``eq``, ``and``, and
        ``or`` over entity **field names** (not column names) of type STRING,
        INTEGER, SMALLINT, LONG, NUMERIC, BOOLEAN, or REFERENCE_DATA (compare
        against the item's ``code``). Child-document fields cannot be filtered.

        Args:
            entity_type_name: Visual Investigator entity type name.
            start: Zero-based offset into the collection.
            limit: Maximum number of documents to return.
            depth: Data Hub depth parameter (``"0"`` no children, ``"1"`` with).
            filter_: Raw filter expression in the grammar above, ANDed with
                ``where`` when both are given.
            where: Field-name → value equality constraints, ANDed together.
            sort_by: ``"<field>:ascending"`` or ``"<field>:descending"``.

        Returns:
            Bound documents for the requested page.

        Raises:
            ValidationError: If a ``where`` key is not a valid field name or a
                value is not a supported scalar.
            DocumentOperationError: If the Data Hub rejects the read.
        """
        combined = _document_filter(filter_, where)
        if combined is None and sort_by is None:
            result = ensure_datahub_success(
                self._datahub_api.get_documents(
                    entity_type_name=entity_type_name,
                    start=start,
                    limit=limit,
                    depth=depth,
                    include_display_label=True,
                )
            )
            return self._bind_documents(
                entity_type_name, cast(list[EnrichedDocument], result or [])
            )
        collection = ensure_datahub_success(
            self._datahub_api.get_filtered_document_collection(
                entity_type_name=entity_type_name,
                body=_document_filter_request(
                    combined, start=start, limit=limit, depth=depth, sort_by=sort_by
                ),
                accept_item=_ENRICHED_DOCUMENT_ACCEPT_ITEM,
            )
        )
        return self._bind_documents(
            entity_type_name, cast(list[EnrichedDocument], collection_items(collection))
        )

    def _list_page(
        self,
        *,
        entity_type_name: str,
        start: int,
        limit: int,
        depth: str,
        filter_: str | None,
        where: Mapping[str, str | int | float | bool] | None,
        sort_by: str | None,
    ) -> Page[Document]:
        """Read one page, keeping the server's own count when it sends one.

        The filtered read answers with a SAS collection carrying `count`.
        Dropping it left the walk guessing from the page size, so a server that
        returned fewer rows than asked ended the listing early.
        """
        combined = _document_filter(filter_, where)
        if combined is None and sort_by is None:
            # The plain collection read answers with a bare array: no count, so
            # the documented short-page rule is all there is.
            rows = self.list(
                entity_type_name=entity_type_name,
                start=start,
                limit=limit,
                depth=depth,
            )
            return Page(items=rows)
        result = ensure_datahub_success(
            self._datahub_api.get_filtered_document_collection(
                entity_type_name=entity_type_name,
                body=_document_filter_request(
                    combined, start=start, limit=limit, depth=depth, sort_by=sort_by
                ),
                accept_item=_ENRICHED_DOCUMENT_ACCEPT_ITEM,
            )
        )
        raw_items = cast(list[EnrichedDocument], collection_items(result))
        return Page(
            items=self._bind_documents(entity_type_name, raw_items),
            total=server_count(result),
            consumed=len(raw_items),
        )

    async def _list_page_async(
        self,
        *,
        entity_type_name: str,
        start: int,
        limit: int,
        depth: str,
        filter_: str | None,
        where: Mapping[str, str | int | float | bool] | None,
        sort_by: str | None,
    ) -> Page[Document]:
        """Async twin of :meth:`_list_page`."""
        combined = _document_filter(filter_, where)
        if combined is None and sort_by is None:
            rows = await self.list_async(
                entity_type_name=entity_type_name,
                start=start,
                limit=limit,
                depth=depth,
            )
            return Page(items=rows)
        result = ensure_datahub_success(
            await self._datahub_api.get_filtered_document_collection_async(
                entity_type_name=entity_type_name,
                body=_document_filter_request(
                    combined, start=start, limit=limit, depth=depth, sort_by=sort_by
                ),
                accept_item=_ENRICHED_DOCUMENT_ACCEPT_ITEM,
            )
        )
        raw_items = cast(list[EnrichedDocument], collection_items(result))
        return Page(
            items=self._bind_documents(entity_type_name, raw_items),
            total=server_count(result),
            consumed=len(raw_items),
        )

    async def list_async(
        self,
        *,
        entity_type_name: str,
        start: int = 0,
        limit: int = 40,
        depth: str = "0",
        filter_: str | None = None,
        where: Mapping[str, str | int | float | bool] | None = None,
        sort_by: str | None = None,
    ) -> builtins.list[Document]:
        """Asynchronously list documents for an entity type, optionally filtered.

        See :meth:`list` for the filter grammar and its limits.

        Args:
            entity_type_name: Visual Investigator entity type name.
            start: Zero-based offset into the collection.
            limit: Maximum number of documents to return.
            depth: Data Hub depth parameter (``"0"`` no children, ``"1"`` with).
            filter_: Raw filter expression, ANDed with ``where`` when both are given.
            where: Field-name → value equality constraints, ANDed together.
            sort_by: ``"<field>:ascending"`` or ``"<field>:descending"``.

        Returns:
            Bound documents for the requested page.

        Raises:
            ValidationError: If a ``where`` key is not a valid field name or a
                value is not a supported scalar.
            DocumentOperationError: If the Data Hub rejects the read.
        """
        combined = _document_filter(filter_, where)
        if combined is None and sort_by is None:
            result = ensure_datahub_success(
                await self._datahub_api.get_documents_async(
                    entity_type_name=entity_type_name,
                    start=start,
                    limit=limit,
                    depth=depth,
                    include_display_label=True,
                )
            )
            return self._bind_documents(
                entity_type_name, cast(list[EnrichedDocument], result or [])
            )
        collection = ensure_datahub_success(
            await self._datahub_api.get_filtered_document_collection_async(
                entity_type_name=entity_type_name,
                body=_document_filter_request(
                    combined, start=start, limit=limit, depth=depth, sort_by=sort_by
                ),
                accept_item=_ENRICHED_DOCUMENT_ACCEPT_ITEM,
            )
        )
        return self._bind_documents(
            entity_type_name, cast(list[EnrichedDocument], collection_items(collection))
        )

    def list_all(
        self,
        *,
        entity_type_name: str,
        batch_size: int = 40,
        max_items: int | None = None,
        depth: str = "0",
        filter_: str | None = None,
        where: Mapping[str, str | int | float | bool] | None = None,
        sort_by: str | None = None,
    ) -> builtins.list[Document]:
        """List every document of an entity type, paging until exhausted.

        Args:
            entity_type_name: Visual Investigator entity type name.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of documents returned.
            depth: Data Hub depth parameter (``"0"`` no children, ``"1"`` with).
            filter_: Raw filter expression; see :meth:`list` for the grammar.
            where: Field-name → value equality constraints, ANDed together.
            sort_by: ``"<field>:ascending"`` or ``"<field>:descending"``.

        Returns:
            Every matching bound document.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a page.
            ValidationError: If a ``where`` key or value is not valid.
        """
        if batch_size <= 0:
            raise DocumentOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    entity_type_name=entity_type_name,
                    start=start,
                    limit=limit,
                    depth=depth,
                    filter_=filter_,
                    where=where,
                    sort_by=sort_by,
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda document: document.document_id,
                label=f"{entity_type_name} documents",
            )
        )

    async def list_all_async(
        self,
        *,
        entity_type_name: str,
        batch_size: int = 40,
        max_items: int | None = None,
        depth: str = "0",
        filter_: str | None = None,
        where: Mapping[str, str | int | float | bool] | None = None,
        sort_by: str | None = None,
    ) -> builtins.list[Document]:
        """Asynchronously list every document of an entity type.

        Args:
            entity_type_name: Visual Investigator entity type name.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of documents returned.
            depth: Data Hub depth parameter (``"0"`` no children, ``"1"`` with).
            filter_: Raw filter expression; see :meth:`list` for the grammar.
            where: Field-name → value equality constraints, ANDed together.
            sort_by: ``"<field>:ascending"`` or ``"<field>:descending"``.

        Returns:
            Every matching bound document.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a page.
            ValidationError: If a ``where`` key or value is not valid.
        """
        if batch_size <= 0:
            raise DocumentOperationError("batch_size must be greater than 0")

        async def _page(start: int, limit: int) -> Page[Document]:
            return await self._list_page_async(
                entity_type_name=entity_type_name,
                start=start,
                limit=limit,
                depth=depth,
                filter_=filter_,
                where=where,
                sort_by=sort_by,
            )

        return [
            document
            async for document in paginate_async(
                _page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda document: document.document_id,
                label=f"{entity_type_name} documents",
            )
        ]

    def get_many(
        self,
        *,
        entity_type_name: str,
        document_ids: Sequence[str],
        depth: str = "0",
    ) -> builtins.list[Document]:
        """Fetch several documents of one entity type by id in a few requests.

        Ids are de-duplicated (first occurrence wins), requested in chunks of
        100, and the result is returned in the input order. Ids the server does
        not know are omitted, so compare ``len(result)`` with the number of
        distinct ids you asked for when every document must exist.

        Args:
            entity_type_name: Visual Investigator entity type name.
            document_ids: Document identifiers to fetch.
            depth: Data Hub depth parameter (``"0"`` no children, ``"1"`` with).

        Returns:
            Bound documents in input order; empty when ``document_ids`` is empty.

        Raises:
            DocumentOperationError: If an id is not a non-empty string or the
                Data Hub rejects a chunk.
        """
        ordered = _distinct_document_ids(document_ids)
        found = self._snapshots_by_id(entity_type_name, ordered, depth=depth)
        return self._bind_documents(
            entity_type_name, [found[doc_id] for doc_id in ordered if doc_id in found]
        )

    def _snapshots_by_id(
        self,
        entity_type_name: str,
        ordered: Sequence[str],
        *,
        depth: str = "0",
    ) -> dict[str, EnrichedDocument]:
        """Read distinct documents by id in chunks; ids the server lacks are absent."""
        found: dict[str, EnrichedDocument] = {}
        for chunk in _chunked(ordered, _GET_MANY_CHUNK):
            # Each chunk was read with one request at start=0, so a server
            # that clamped the page returned part of the chunk and the rest read
            # as unknown ids. The chunk is paged while the server's count says
            # rows remain.

            def fetch_page(start: int, limit: int, chunk: list[str] = chunk) -> Page[object]:
                result = ensure_datahub_success(
                    self._datahub_api.get_filtered_document_collection(
                        entity_type_name=entity_type_name,
                        body=_document_id_request(chunk, depth=depth, start=start, limit=limit),
                        accept_item=_ENRICHED_DOCUMENT_ACCEPT_ITEM,
                    )
                )
                return _id_lookup_page(result)

            _collect_by_id(
                found,
                [
                    item
                    for item in paginate(
                        fetch_page,
                        page_size=len(chunk),
                        max_items=len(chunk),
                        id_of=_raw_id,
                        label=f"{entity_type_name} id lookup",
                    )
                ],
            )
        return found

    async def get_many_async(
        self,
        *,
        entity_type_name: str,
        document_ids: Sequence[str],
        depth: str = "0",
    ) -> builtins.list[Document]:
        """Asynchronously fetch several documents of one entity type by id.

        Chunks are requested one after another; see :meth:`get_many` for the
        ordering and missing-id contract.

        Args:
            entity_type_name: Visual Investigator entity type name.
            document_ids: Document identifiers to fetch.
            depth: Data Hub depth parameter (``"0"`` no children, ``"1"`` with).

        Returns:
            Bound documents in input order; empty when ``document_ids`` is empty.

        Raises:
            DocumentOperationError: If an id is not a non-empty string or the
                Data Hub rejects a chunk.
        """
        ordered = _distinct_document_ids(document_ids)
        found = await self._snapshots_by_id_async(entity_type_name, ordered, depth=depth)
        return self._bind_documents(
            entity_type_name, [found[doc_id] for doc_id in ordered if doc_id in found]
        )

    async def _snapshots_by_id_async(
        self,
        entity_type_name: str,
        ordered: Sequence[str],
        *,
        depth: str = "0",
    ) -> dict[str, EnrichedDocument]:
        """Async twin of :meth:`_snapshots_by_id`."""
        found: dict[str, EnrichedDocument] = {}
        for chunk in _chunked(ordered, _GET_MANY_CHUNK):
            # Each chunk was read with one request at start=0, so a server
            # that clamped the page returned part of the chunk and the rest read
            # as unknown ids. The chunk is paged while the server's count says
            # rows remain.

            async def fetch_page(start: int, limit: int, chunk: list[str] = chunk) -> Page[object]:
                result = ensure_datahub_success(
                    await self._datahub_api.get_filtered_document_collection_async(
                        entity_type_name=entity_type_name,
                        body=_document_id_request(chunk, depth=depth, start=start, limit=limit),
                        accept_item=_ENRICHED_DOCUMENT_ACCEPT_ITEM,
                    )
                )
                return _id_lookup_page(result)

            _collect_by_id(
                found,
                [
                    item
                    async for item in paginate_async(
                        fetch_page,
                        page_size=len(chunk),
                        max_items=len(chunk),
                        id_of=_raw_id,
                        label=f"{entity_type_name} id lookup",
                    )
                ],
            )
        return found

    def create(
        self,
        *,
        entity_type_name: str,
        field_values: dict[str, Any] | None = None,
        **extra: Any,
    ) -> Document:
        """Create a managed document.

        Args:
            entity_type_name: Visual Investigator entity type name.
            field_values: Initial field values keyed by VI field name.
            **extra: Additional raw payload properties forwarded to Data Hub.

        Returns:
            The created bound document.

        Raises:
            DocumentRuntimeError: If the entity type is not mutable or the create request fails.
            MalformedResponseError: If the server answered 201 with a body the SDK cannot
                read, or one that names no document id (missing, null or empty). The document
                was probably created; ``status_code`` carries the 201.
        """
        snapshot = create_document(
            self._datahub_api,
            entity_type_name=entity_type_name,
            field_values=field_values,
            extra=extra,
        )
        return self._bind_document(entity_type_name, snapshot)

    async def create_async(
        self,
        *,
        entity_type_name: str,
        field_values: dict[str, Any] | None = None,
        **extra: Any,
    ) -> Document:
        """Create a managed document without blocking the event loop.

        Args:
            entity_type_name: Visual Investigator entity type name.
            field_values: Initial field values keyed by VI field name.
            **extra: Additional raw payload properties forwarded to Data Hub.

        Returns:
            The created bound document.

        Raises:
            DocumentRuntimeError: If the entity type is not mutable or the create request fails.
            MalformedResponseError: If the server answered 201 with a body the SDK cannot
                read, or one that names no document id (missing, null or empty). The document
                was probably created; ``status_code`` carries the 201.
        """
        # ``create`` had no async form, so an async caller blocked its event
        # loop on the sync method or parsed the raw ``POST /documents`` answer by hand.
        # live-waiver: create_async -- same two requests as create, which the live suite sends
        snapshot = await create_document_async(
            self._datahub_api,
            entity_type_name=entity_type_name,
            field_values=field_values,
            extra=extra,
        )
        return self._bind_document(entity_type_name, snapshot)

    def bulk_upsert(
        self,
        documents: Iterable[Mapping[str, Any] | BaseVIEntity],
        *,
        masked: bool = False,
        chunk_size: int | None = None,
    ) -> builtins.list[BulkOperationResult]:
        """Bulk create/update documents via ``POST /documents/bulk``.

        A row without a top-level ``id`` is a **create**. A row with one is an
        **update**, and the server requires the document's existing audit
        fields (``created_at_dttm``, ``last_updated_at_dttm``, ``version``, and
        the primary key) in ``fieldValues``, so an update is a
        read-modify-write::

            document = client.documents.get(
                entity_type_name="person", document_id=doc_id
            )
            values = dict(document.fields)
            values["last_name"] = "Updated"
            client.documents.bulk_upsert(
                [{"objectTypeName": "person", "id": doc_id, "fieldValues": values}]
            )

        Sending only the changed fields fails that row with ``DH6916``; the
        primary key in ``fieldValues`` without a top-level ``id`` is read as an
        insert and fails with ``DH5118``.

        Args:
            documents: Items to upsert. Each may be a raw VI document payload
                (Mapping) or a :class:`BaseVIEntity` instance.
            masked: When True, sends the masked-document ``Content-Item-Type``
                header.
            chunk_size: When set (>0), split the input into sequential chunks
                of this many items, POST each separately, and aggregate all
                result rows (including failures) across chunks. When ``None``
                (default) the whole input is sent in a single request. Inputs
                are buffered one chunk at a time; ``max_response_bytes``
                bounds responses, not the request body.

        Returns:
            One result row per input item. Inspect ``.succeeded`` / ``.error``
            for partial failures; raise on errors with
            :func:`sasvi.documents.raise_on_errors`.

        Raises:
            BulkRequestError: If a request fails or answers with the wrong number of rows; the rows
                confirmed before it are attached as ``completed``.
            DocumentOperationError: If ``chunk_size`` is set and is not a positive integer.
        """
        return bulk_upsert_documents(
            self._datahub_api, documents, masked=masked, chunk_size=chunk_size
        )

    async def bulk_upsert_async(
        self,
        documents: Iterable[Mapping[str, Any] | BaseVIEntity],
        *,
        masked: bool = False,
        chunk_size: int | None = None,
    ) -> builtins.list[BulkOperationResult]:
        """Asynchronously bulk create/update documents via ``POST /documents/bulk``.

        Same chunking, row aggregation and failure semantics as
        :meth:`bulk_upsert`, with each chunk's request awaited.

        A row without a top-level ``id`` is a **create**. A row with one is an
        **update**, and the server requires the document's existing audit
        fields (``created_at_dttm``, ``last_updated_at_dttm``, ``version``, and
        the primary key) in ``fieldValues``, so an update is a
        read-modify-write::

            document = await client.documents.get_async(
                entity_type_name="person", document_id=doc_id
            )
            values = dict(document.fields)
            values["last_name"] = "Updated"
            await client.documents.bulk_upsert_async(
                [{"objectTypeName": "person", "id": doc_id, "fieldValues": values}]
            )

        Sending only the changed fields fails that row with ``DH6916``; the
        primary key in ``fieldValues`` without a top-level ``id`` is read as an
        insert and fails with ``DH5118``.

        Args:
            documents: Items to upsert. Each may be a raw VI document payload
                (Mapping) or a :class:`BaseVIEntity` instance.
            masked: When True, sends the masked-document ``Content-Item-Type``
                header.
            chunk_size: When set (>0), split the input into sequential chunks
                of this many items, POST each separately, and aggregate all
                result rows (including failures) across chunks. When ``None``
                (default) the whole input is sent in a single request. Inputs
                are buffered one chunk at a time; ``max_response_bytes``
                bounds responses, not the request body.

        Returns:
            One result row per input item. Inspect ``.succeeded`` / ``.error``
            for partial failures; raise on errors with
            :func:`sasvi.documents.raise_on_errors`.

        Raises:
            BulkRequestError: If a request fails or answers with the wrong number of rows; the rows
                confirmed before it are attached as ``completed``.
            DocumentOperationError: If ``chunk_size`` is set and is not a positive integer.
        """
        return await bulk_upsert_documents_async(
            self._datahub_api, documents, masked=masked, chunk_size=chunk_size
        )

    def bulk_upsert_links(
        self,
        links: Iterable[Mapping[str, Any]],
        *,
        chunk_size: int | None = None,
    ) -> builtins.list[BulkLinkOperationResult]:
        """Bulk create/update relationship links via ``POST /links/bulk``.

        The links are stored straight away but may not reach the search graph
        until the relationship types are reindexed, so search and the network
        view can show the records unlinked. Run
        ``svi.admin.indexing.start_for(...)`` on the loaded relationship types
        and their endpoint entities afterwards.

        Args:
            links: Relationship link payloads to upsert, in the Data Hub
                ``DocumentLink`` shape (``relationshipTypeName``,
                ``fromObjectTypeName``, ``fromObjectId``, ``toObjectTypeName``,
                ``toObjectId``, optional ``fieldValues``). An item with the link
                ``id`` updates that link. ``"@type": "DocumentLink"`` is added
                when absent.
            chunk_size: When set (>0), split the input into sequential chunks
                of this many items, POST each separately, and aggregate all
                result rows (including failures) across chunks. When ``None``
                (default) the whole input is sent in a single request. Inputs
                are buffered one chunk at a time; ``max_response_bytes``
                bounds responses, not the request body.

        Raises:
            BulkRequestError: If a request fails or answers with the wrong number of rows, or a
                create item lacks a required field; the rows confirmed before it are attached as
                ``completed``.
            DocumentOperationError: If ``chunk_size`` is set and is not a positive integer.
        """
        return bulk_upsert_links(self._datahub_api, links, chunk_size=chunk_size)

    async def bulk_upsert_links_async(
        self,
        links: Iterable[Mapping[str, Any]],
        *,
        chunk_size: int | None = None,
    ) -> builtins.list[BulkLinkOperationResult]:
        """Asynchronously bulk create/update relationship links via ``POST /links/bulk``.

        Same chunking, row aggregation and failure semantics as
        :meth:`bulk_upsert_links`, with each chunk's request awaited.

        The links are stored straight away but may not reach the search graph
        until the relationship types are reindexed, so search and the network
        view can show the records unlinked. Run
        ``svi.admin.indexing.start_for(...)`` on the loaded relationship types
        and their endpoint entities afterwards.

        Args:
            links: Relationship link payloads to upsert, in the Data Hub
                ``DocumentLink`` shape (``relationshipTypeName``,
                ``fromObjectTypeName``, ``fromObjectId``, ``toObjectTypeName``,
                ``toObjectId``, optional ``fieldValues``). An item with the link
                ``id`` updates that link. ``"@type": "DocumentLink"`` is added
                when absent.
            chunk_size: When set (>0), split the input into sequential chunks
                of this many items, POST each separately, and aggregate all
                result rows (including failures) across chunks. When ``None``
                (default) the whole input is sent in a single request. Inputs
                are buffered one chunk at a time; ``max_response_bytes``
                bounds responses, not the request body.

        Returns:
            One result row per input item. Inspect ``.succeeded`` / ``.error``
            for partial failures.

        Raises:
            BulkRequestError: If a request fails or answers with the wrong number of rows, or a
                create item lacks a required field; the rows confirmed before it are attached as
                ``completed``.
            DocumentOperationError: If ``chunk_size`` is set and is not a positive integer.
        """
        return await bulk_upsert_links_async(self._datahub_api, links, chunk_size=chunk_size)

    def submit_async_job(
        self,
        *,
        parameters: Mapping[str, Any],
        tasks: Sequence[Mapping[str, Any]] | None = None,
        name: str | None = None,
        description: str | None = None,
        tags: Sequence[str] | None = None,
        version: int = 1,
    ) -> JobHandle:
        """Submit a server-side async job via ``POST /admin/asyncJobs``.

        Status monitoring lives on a separate service and is not yet wrapped;
        the returned :class:`JobHandle` exposes the fields populated on
        submission.

        The ``parameters`` mapping names the job type, as in::

            {"type": "SEARCH_INDEX_LOADER"}

        A ``tasks`` entry is a raw ``task`` object, as the Data Hub definition
        documents it::

            {"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "<entity>"}}

        Args:
            parameters: The job parameters, naming the job type.
            tasks: Optional per-task payloads scoping the job. A job that names
                no task indexes everything.
            name: Optional human-readable name.
            description: Optional description.
            tags: Optional tags used for later lookup.
            version: Schema version sent on the job payload.

        Returns:
            A :class:`JobHandle` for the submitted job.

        Raises:
            DocumentOperationError: When the server rejects the submission or
                answers without a payload.
        """
        return submit_async_job(
            self._datahub_api,
            parameters=parameters,
            tasks=tasks,
            name=name,
            description=description,
            tags=tags,
            version=version,
        )

    async def submit_async_job_async(
        self,
        *,
        parameters: Mapping[str, Any],
        tasks: Sequence[Mapping[str, Any]] | None = None,
        name: str | None = None,
        description: str | None = None,
        tags: Sequence[str] | None = None,
        version: int = 1,
    ) -> JobHandle:
        """Asynchronously submit a server-side async job via ``POST /admin/asyncJobs``.

        Same payload and answer handling as :meth:`submit_async_job`.

        Status monitoring lives on a separate service and is not yet wrapped;
        the returned :class:`JobHandle` exposes the fields populated on
        submission.

        The ``parameters`` mapping names the job type, as in::

            {"type": "SEARCH_INDEX_LOADER"}

        A ``tasks`` entry is a raw ``task`` object, as the Data Hub definition
        documents it::

            {"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "<entity>"}}

        Args:
            parameters: The job parameters, naming the job type.
            tasks: Optional per-task payloads scoping the job. A job that names
                no task indexes everything.
            name: Optional human-readable name.
            description: Optional description.
            tags: Optional tags used for later lookup.
            version: Schema version sent on the job payload.

        Returns:
            A :class:`JobHandle` for the submitted job.

        Raises:
            DocumentOperationError: When the server rejects the submission or
                answers without a payload.
        """
        return await submit_async_job_async(
            self._datahub_api,
            parameters=parameters,
            tasks=tasks,
            name=name,
            description=description,
            tags=tags,
            version=version,
        )

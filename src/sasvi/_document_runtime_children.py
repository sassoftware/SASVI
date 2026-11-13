# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Mutable runtime backing bound child document handles.

Implements ``ChildDocumentRuntime``, the stateful object scoped to a child
document nested under a parent. The public ``ChildDocument`` handle delegates
its field, attachment, image, and history operations here.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, BinaryIO, cast
from uuid import UUID, uuid4

from ._document_runtime_base import AttachmentId
from ._document_runtime_files import (
    _FILE_PAGE_SIZE,
    _attachment_id_value,
    _file_content_location,
    _file_identity,
    _guess_content_type,
    _image_files,
    _infer_file_name,
    _is_image_content_type,
    _require_stored_category,
    _response_error_message,
    _upload_file_resource_managed,
    _upload_file_resource_managed_async,
)
from ._document_runtime_metadata import (
    DocumentRuntimeError,
    _build_field_values,
    _document_identifier,
    _field_values,
    _missing_error,
    _source_type_refusal,
    _validated_serialized_field_values,
)
from ._document_write import PutDocumentWrite, WriteRequest, locked_write, locked_write_async
from ._entity_metadata import EntityFieldInfo, entity_type_fields
from ._errors_build import malformed_success_error as _malformed_success_error
from ._generated.datahub import errors as _datahub_errors
from ._generated.datahub.models.child_version import ChildVersion
from ._generated.datahub.models.child_version_summary import ChildVersionSummary
from ._generated.datahub.models.child_version_summary_collection import (
    ChildVersionSummaryCollection,
)
from ._generated.datahub.models.document import Document as PlainDocument
from ._generated.datahub.models.document_field_values import DocumentFieldValues
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.entity_type import EntityType
from ._generated.datahub.models.field_value import FieldValue
from ._generated.datahub.models.file import File as AttachmentFile
from ._generated.datahub.models.historyinfo import Historyinfo
from ._generated.datahub.models.version_summary import VersionSummary
from ._generated.datahub.types import UNSET
from ._generated.files.models.file_resource import FileResource
from ._generated_reply import generated_reply, generated_reply_async
from ._service_utils import Page, collection_items, paginate, paginate_async, server_count
from .api import DatahubAPI, FilesAPI, FoldersAPI, SandAPI
from .api._namespace import _LazyOp
from .errors import (
    DocumentConflictError,
    DocumentNotFoundError,
    SVIError,
    ensure_datahub_success,
)

if TYPE_CHECKING:
    from ._generated.datahub.api.files import delete_file as _delete_file_op
    from ._generated.datahub.api.files import headers_for_file_association as _file_headers_op
else:
    # Imported on first use, so building a client loads none of them.
    _delete_file_op = _LazyOp("sasvi._generated.datahub.api.files.delete_file")
    _file_headers_op = _LazyOp("sasvi._generated.datahub.api.files.headers_for_file_association")

logger = logging.getLogger(__name__)

# Page size for the exhaustive version-summary walks. The generated
# default (limit=40) truncated the walk when no limit was sent.
_VERSION_PAGE_SIZE = 100
_CHILD_PAGE_SIZE = 40


def _version_identity(item: VersionSummary) -> object:
    return getattr(item, "version", None)


def _child_version_identity(item: ChildVersionSummary) -> object:
    return (getattr(item, "id", None), getattr(item, "version", None))


def _child_payload_dict(child: Any) -> dict[str, Any]:
    """Return one child entry as a plain dict, whatever shape it arrived in."""
    if hasattr(child, "to_dict"):
        return cast(dict[str, Any], child.to_dict())
    return dict(child)


def _sent_child_id(child: Any) -> str | None:
    """Return the id an embedded child entry carries, without defaulting it."""
    value = _child_payload_dict(child).get("id")
    return value if isinstance(value, str) and value else None


def _rewrite_children_locked(
    *,
    datahub_api: DatahubAPI,
    parent_type: str,
    parent_id: str,
    child_type: str,
    mutate: Callable[[list[Any]], Sequence[Mapping[str, Any]]],
) -> tuple[EnrichedDocument, list[Any]]:
    """Read, modify and write a parent's child list inside one lock window.

    Child writes send the whole parent document back, so the body and
    its precondition have to describe the same state. The parent used to be
    read *before* the lock while the ETag was read *after* it, which meant a
    write committed in between produced a precondition that could not fail:
    the stale body was offered to the server with a matching If-Match. Reading
    under the lock, after the ETag, makes the precondition never newer than the
    body, so such a write is refused whether the server checks the header or
    the body's ``version``.

    Args:
        datahub_api: Generated Data Hub API namespace.
        parent_type: Parent entity type name.
        parent_id: Parent document identifier.
        child_type: Child entity type name to rewrite.
        mutate: Callback taking the children read under the lock and returning
            the list to write.

    Returns:
        The updated parent document and the children as read under the lock.

    Raises:
        DocumentNotFoundError: If the parent document does not exist.
        DocumentConflictError: If the parent changed under the SDK's feet.
    """
    # The lock window itself is ``locked_write``. What stays here is what
    # is particular to children: the state is the whole parent read at depth 1,
    # and the request is that parent with one child list replaced.
    locked_children: list[Any] = []

    def read() -> EnrichedDocument:
        parent_snapshot = cast(
            EnrichedDocument | None,
            ensure_datahub_success(
                datahub_api.get_document(
                    entity_type_name=parent_type,
                    document_id=parent_id,
                    depth="1",
                    include_display_label=True,
                )
            ),
        )
        if parent_snapshot is None:
            raise DocumentNotFoundError(f"Parent document {parent_type}/{parent_id} was not found")
        return parent_snapshot

    def version_of(parent_snapshot: EnrichedDocument) -> int | None:
        # On an ETag-less tenant the logical version from
        # the same locked read is the precondition.
        version = _field_values(parent_snapshot).get("version")
        return version if isinstance(version, int) else None

    def build(parent_snapshot: EnrichedDocument, _if_match: str | None) -> WriteRequest:
        values = _field_values(parent_snapshot)
        locked_children.extend(values.get(child_type, []))
        values[child_type] = [_child_payload_dict(child) for child in mutate(locked_children)]
        parent_snapshot.field_values = _build_field_values(values)
        return PutDocumentWrite(parent_snapshot)

    result = locked_write(
        datahub_api,
        document_type=parent_type,
        document_id=parent_id,
        operation="Child persist",
        read=read,
        build=build,
        version_of=version_of,
    )
    if result.document is None:
        raise DocumentRuntimeError(f"Updating parent {parent_type}/{parent_id} returned no payload")
    return result.document, locked_children


async def _rewrite_children_locked_async(
    *,
    datahub_api: DatahubAPI,
    parent_type: str,
    parent_id: str,
    child_type: str,
    mutate: Callable[[list[Any]], Sequence[Mapping[str, Any]]],
) -> tuple[EnrichedDocument, list[Any]]:
    """Asynchronously read, modify and write a parent's child list inside one lock window.

    See :func:`_rewrite_children_locked`: the same lock, precondition and body
    rules, with every request awaited.

    Args:
        datahub_api: Generated Data Hub API namespace.
        parent_type: Parent entity type name.
        parent_id: Parent document identifier.
        child_type: Child entity type name to rewrite.
        mutate: Callback taking the children read under the lock and returning
            the list to write. It must not perform I/O.

    Returns:
        The updated parent document and the children as read under the lock.

    Raises:
        DocumentNotFoundError: If the parent document does not exist.
        DocumentConflictError: If the parent changed under the SDK's feet.
    """
    # See the sync twin.
    locked_children: list[Any] = []

    async def read() -> EnrichedDocument:
        parent_snapshot = cast(
            EnrichedDocument | None,
            ensure_datahub_success(
                await datahub_api.get_document_async(
                    entity_type_name=parent_type,
                    document_id=parent_id,
                    depth="1",
                    include_display_label=True,
                )
            ),
        )
        if parent_snapshot is None:
            raise DocumentNotFoundError(f"Parent document {parent_type}/{parent_id} was not found")
        return parent_snapshot

    def version_of(parent_snapshot: EnrichedDocument) -> int | None:
        # On an ETag-less tenant the logical version from
        # the same locked read is the precondition.
        version = _field_values(parent_snapshot).get("version")
        return version if isinstance(version, int) else None

    def build(parent_snapshot: EnrichedDocument, _if_match: str | None) -> WriteRequest:
        values = _field_values(parent_snapshot)
        locked_children.extend(values.get(child_type, []))
        values[child_type] = [_child_payload_dict(child) for child in mutate(locked_children)]
        parent_snapshot.field_values = _build_field_values(values)
        return PutDocumentWrite(parent_snapshot)

    result = await locked_write_async(
        datahub_api,
        document_type=parent_type,
        document_id=parent_id,
        operation="Child persist",
        read=read,
        build=build,
        version_of=version_of,
    )
    if result.document is None:
        raise DocumentRuntimeError(f"Updating parent {parent_type}/{parent_id} returned no payload")
    return result.document, locked_children


@dataclass(repr=False)
class ChildDocumentRuntime:
    """Mutable runtime backing a bound child document.

    Like :class:`DocumentRuntime` but scoped to a child document nested under a
    parent; the public ``ChildDocument`` handle delegates its field, attachment,
    and image operations here.
    """

    datahub_api: DatahubAPI
    parent_type: str
    parent_id: str
    child_type: str
    child_id: str
    snapshot: PlainDocument
    files_api: FilesAPI | None = None
    folders_api: FoldersAPI | None = None
    sand_api: SandAPI | None = None
    entity_type_mode: str | None = None
    parent_entity_type_mode: str | None = None
    upload_folder_path: str = "/visual-investigator"
    upload_folder_uri: str | None = None
    upload_folder_uri_cache: dict[tuple[str | None, str | None], str] = field(default_factory=dict)

    def __repr__(self) -> str:
        """Return a debug representation naming the parent and child ids."""
        return (
            f"ChildDocumentRuntime("
            f"parent={self.parent_type}/{self.parent_id}, "
            f"child={self.child_type}/{self.child_id})"
        )

    def refresh(self) -> PlainDocument:
        """Re-fetch the child document and update the cached snapshot.

        Returns:
            The refreshed child-document snapshot.

        Raises:
            DocumentRuntimeError: If the child document no longer exists under its
                parent.
        """
        refreshed = self._fetch_child(missing_is_none=False)
        if refreshed is None:
            raise DocumentRuntimeError(
                f"Child document {self.child_type}/{self.child_id} was not found on "
                f"{self.parent_type}/{self.parent_id}"
            )
        self.snapshot = refreshed
        return self.snapshot

    async def refresh_async(self) -> PlainDocument:
        """Asynchronously re-fetch the child document and update the cached snapshot.

        Returns:
            The refreshed child-document snapshot.

        Raises:
            DocumentRuntimeError: If the child document no longer exists under its
                parent.
        """
        refreshed = await self._fetch_child_async(missing_is_none=False)
        if refreshed is None:
            raise DocumentRuntimeError(
                f"Child document {self.child_type}/{self.child_id} was not found on "
                f"{self.parent_type}/{self.parent_id}"
            )
        self.snapshot = refreshed
        return self.snapshot

    def field_value(self, name: str) -> object | None:
        """Return the current value for one child-document field.

        Args:
            name: Child field name to read from the current snapshot.

        Returns:
            The current field value, or ``None`` when the field is absent.
        """
        return _field_values(self.snapshot).get(name)

    def set_field_value(self, name: str, value: Any) -> PlainDocument:
        """Update one child-document field and persist the change.

        Args:
            name: Child field name to update.
            value: Replacement field value.

        Returns:
            The refreshed generated child-document snapshot.

        Raises:
            DocumentOperationError: As :meth:`update_field_values`.
            DocumentNotFoundError: As :meth:`update_field_values`.
            DocumentConflictError: As :meth:`update_field_values`.
        """
        return self.update_field_values({name: value})

    def update_field_values(self, values: Mapping[str, Any]) -> PlainDocument:
        """Update multiple child-document fields in one parent update.

        Args:
            values: Child field values keyed by VI field name.

        Returns:
            The refreshed generated child-document snapshot.

        Raises:
            DocumentOperationError: If the child or parent type is a SOURCE
                type, a field is unknown or not writable, or a value does not
                fit its field.
            DocumentNotFoundError: If the parent or the child no longer exists.
            DocumentConflictError: If the parent changed under the SDK's feet.
        """
        # The SOURCE check and the field validation each read
        # the child type on a fresh handle. One read now serves both (it
        # caches the mode that ``assert_mutable`` consults), before the lock:
        # field validation must not hold the parent's lock while it fetches
        # metadata.
        entity_type = self.entity_type()
        self.assert_mutable("update")
        serialized = _validated_serialized_field_values(
            values, entity_type=entity_type, entity_name=self.child_type
        )

        def mutate(children: list[Any]) -> Sequence[Mapping[str, Any]]:
            index, payload = self._locate_child(children)
            child_fields = dict(cast(dict[str, Any], payload.get("fieldValues", {})))
            child_fields.update(serialized)
            payload["fieldValues"] = child_fields
            updated = [_child_payload_dict(child) for child in children]
            updated[index] = self._denormalize_child_payload(payload)
            return updated

        updated_parent, _ = _rewrite_children_locked(
            datahub_api=self.datahub_api,
            parent_type=self.parent_type,
            parent_id=self.parent_id,
            child_type=self.child_type,
            mutate=mutate,
        )
        self.snapshot = self._child_from_parent_snapshot(updated_parent)
        return self.snapshot

    def delete(self) -> None:
        """Remove this child document from its parent and persist the change.

        Raises:
            DocumentRuntimeError: If the parent type is a read-only SOURCE entity
                type, or the child no longer exists on the parent.
        """
        self.assert_mutable("delete")

        def mutate(children: list[Any]) -> Sequence[Mapping[str, Any]]:
            index, _ = self._locate_child(children)
            remaining = [_child_payload_dict(child) for child in children]
            del remaining[index]
            return remaining

        _rewrite_children_locked(
            datahub_api=self.datahub_api,
            parent_type=self.parent_type,
            parent_id=self.parent_id,
            child_type=self.child_type,
            mutate=mutate,
        )

    async def set_field_value_async(self, name: str, value: Any) -> PlainDocument:
        """Asynchronously update one child-document field and persist the change.

        Args:
            name: Child field name to update.
            value: Replacement field value.

        Returns:
            The refreshed generated child-document snapshot.

        Raises:
            DocumentOperationError: As :meth:`update_field_values_async`.
            DocumentNotFoundError: As :meth:`update_field_values_async`.
            DocumentConflictError: As :meth:`update_field_values_async`.
        """
        return await self.update_field_values_async({name: value})

    async def update_field_values_async(self, values: Mapping[str, Any]) -> PlainDocument:
        """Asynchronously update multiple child-document fields in one parent update.

        Same metadata read, lock window, precondition and child rewrite as
        :meth:`update_field_values`, with every request awaited.

        Args:
            values: Child field values keyed by VI field name.

        Returns:
            The refreshed generated child-document snapshot.

        Raises:
            DocumentOperationError: If the child or parent type is a SOURCE
                type, a field is unknown or not writable, or a value does not
                fit its field.
            DocumentNotFoundError: If the parent or the child no longer exists.
            DocumentConflictError: If the parent changed under the SDK's feet.
        """
        # See the sync twin.
        entity_type = await self.entity_type_async()
        await self.assert_mutable_async("update")
        serialized = _validated_serialized_field_values(
            values, entity_type=entity_type, entity_name=self.child_type
        )

        def mutate(children: list[Any]) -> Sequence[Mapping[str, Any]]:
            index, payload = self._locate_child(children)
            child_fields = dict(cast(dict[str, Any], payload.get("fieldValues", {})))
            child_fields.update(serialized)
            payload["fieldValues"] = child_fields
            updated = [_child_payload_dict(child) for child in children]
            updated[index] = self._denormalize_child_payload(payload)
            return updated

        updated_parent, _ = await _rewrite_children_locked_async(
            datahub_api=self.datahub_api,
            parent_type=self.parent_type,
            parent_id=self.parent_id,
            child_type=self.child_type,
            mutate=mutate,
        )
        self.snapshot = self._child_from_parent_snapshot(updated_parent)
        return self.snapshot

    async def delete_async(self) -> None:
        """Asynchronously remove this child document from its parent.

        Raises:
            DocumentRuntimeError: If the parent type is a read-only SOURCE entity
                type, or the child no longer exists on the parent.
        """
        await self.assert_mutable_async("delete")

        def mutate(children: list[Any]) -> Sequence[Mapping[str, Any]]:
            index, _ = self._locate_child(children)
            remaining = [_child_payload_dict(child) for child in children]
            del remaining[index]
            return remaining

        await _rewrite_children_locked_async(
            datahub_api=self.datahub_api,
            parent_type=self.parent_type,
            parent_id=self.parent_id,
            child_type=self.child_type,
            mutate=mutate,
        )

    def history_summary(self) -> ChildVersionSummaryCollection:
        """Fetch the child-document history summary payload.

        Deprecated: use :meth:`list_versions`, which pages.

        Returns:
            Every version-summary entry recorded for this child.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        matches = self._collect_child_versions()
        return ChildVersionSummaryCollection(items=matches, count=len(matches))

    def _parent_version_page(self, result: object) -> Page[VersionSummary]:
        # This used to stash the server's count in a dict the fetcher
        # read on its next call, which stopped an extra request past the total
        # but could not keep the walk going when the server clamped a page
        # short. Handing the paginator a Page lets it own both rules.
        raw = collection_items(result)
        return Page(
            items=[
                cast(VersionSummary, version)
                for version in raw
                if getattr(version, "version", UNSET) is not UNSET
            ],
            total=server_count(result),
            consumed=len(raw),
        )

    def _collect_child_versions(self) -> list[ChildVersionSummary]:
        # The spec exposes child versions only per parent version, so walk the
        # parent's versions and keep the entries that belong to this child.
        # Both summary listings default to limit=40 server-side; reading
        # only the first page silently dropped every child version recorded
        # under parent versions past the 40th (and entries past the 40th per
        # version). Page each listing to completion, stopping on the
        # server-reported count, with paginate's page cap and repeat guard.
        def parent_page(start: int, limit: int) -> Page[VersionSummary]:
            # A missing parent raises DocumentNotFoundError: an absent document
            # is not the same answer as a document with no child versions.
            result = ensure_datahub_success(
                self.datahub_api.get_version_history_summary_document(
                    object_type_name=self.parent_type,
                    document_id=self.parent_id,
                    start=start,
                    limit=limit,
                    # The generated default is the spec's placeholder
                    # text and 400s if sent literally; omit the sort parameter.
                    sort_by=UNSET,
                    include_display_label=True,
                )
            )
            return self._parent_version_page(result)

        matches: list[ChildVersionSummary] = []
        for parent_version in paginate(
            parent_page,
            page_size=_VERSION_PAGE_SIZE,
            id_of=_version_identity,
            label="parent document versions",
        ):
            version_id = cast(str, parent_version.version)

            def child_page(
                start: int,
                limit: int,
                version_id: str = version_id,
            ) -> Page[ChildVersionSummary]:
                result = ensure_datahub_success(
                    self.datahub_api.get_version_history_summary_child_document(
                        object_type_name=self.parent_type,
                        document_id=self.parent_id,
                        version=version_id,
                        child_doc_type=self.child_type,
                        start=start,
                        limit=limit,
                        # Same placeholder default on the child op.
                        sort_by=UNSET,
                        include_display_label=True,
                    ),
                    missing_is_none=True,
                )
                raw = collection_items(result)
                return Page(
                    items=cast(list[ChildVersionSummary], raw),
                    total=server_count(result),
                    consumed=len(raw),
                )

            for entry in paginate(
                child_page,
                page_size=_VERSION_PAGE_SIZE,
                id_of=_child_version_identity,
                label="child document versions",
            ):
                if getattr(entry, "id", UNSET) == self.child_id:
                    matches.append(entry)
        return matches

    async def _collect_child_versions_async(self) -> list[ChildVersionSummary]:
        # See _collect_child_versions.
        async def parent_page(start: int, limit: int) -> Page[VersionSummary]:
            result = ensure_datahub_success(
                await self.datahub_api.get_version_history_summary_document_async(
                    object_type_name=self.parent_type,
                    document_id=self.parent_id,
                    start=start,
                    limit=limit,
                    # See _collect_child_versions.
                    sort_by=UNSET,
                    include_display_label=True,
                )
            )
            return self._parent_version_page(result)

        parent_versions = [
            version
            async for version in paginate_async(
                parent_page,
                page_size=_VERSION_PAGE_SIZE,
                id_of=_version_identity,
                label="parent document versions",
            )
        ]
        matches: list[ChildVersionSummary] = []
        for parent_version in parent_versions:
            version_id = cast(str, parent_version.version)

            async def child_page(
                start: int,
                limit: int,
                version_id: str = version_id,
            ) -> Page[ChildVersionSummary]:
                result = ensure_datahub_success(
                    await self.datahub_api.get_version_history_summary_child_document_async(
                        object_type_name=self.parent_type,
                        document_id=self.parent_id,
                        version=version_id,
                        child_doc_type=self.child_type,
                        start=start,
                        limit=limit,
                        # Same placeholder default on the child op.
                        sort_by=UNSET,
                        include_display_label=True,
                    ),
                    missing_is_none=True,
                )
                raw = collection_items(result)
                return Page(
                    items=cast(list[ChildVersionSummary], raw),
                    total=server_count(result),
                    consumed=len(raw),
                )

            async for entry in paginate_async(
                child_page,
                page_size=_VERSION_PAGE_SIZE,
                id_of=_child_version_identity,
                label="child document versions",
            ):
                if getattr(entry, "id", UNSET) == self.child_id:
                    matches.append(entry)
        return matches

    def list_versions(self, *, start: int = 0, limit: int = 40) -> list[ChildVersionSummary]:
        """List one page of this child document's version history.

        The Data Hub exposes child versions per parent version, so the runtime
        walks the parent's versions, keeps the entries for this child, and
        slices the page afterwards.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Generated child version-summary payloads.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        return self.list_versions_page(start=start, limit=limit).items

    def list_versions_page(self, *, start: int = 0, limit: int = 40) -> Page[ChildVersionSummary]:
        """List one page of child versions, with the full count alongside.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            One page of generated child version-summary payloads, whose total is
            the number of versions this child actually has.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        # The exhaustive walk was fed a bare slice, so it stopped on the
        # first short page even though the collected history had more.
        matches = self._collect_child_versions()
        window = matches[start : start + limit]
        return Page(items=window, total=len(matches), consumed=len(window))

    def list_all_versions(self) -> list[ChildVersionSummary]:
        """Return every version of this child document in one read.

        The whole history is assembled in memory to answer any page of it, so
        an exhaustive read costs one collection rather than one per page.

        Returns:
            Generated child version-summary payloads, newest parent version
            first.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        # An exhaustive read of the versions rebuilt the whole history once per page.
        return self._collect_child_versions()

    async def list_versions_async(
        self, *, start: int = 0, limit: int = 40
    ) -> list[ChildVersionSummary]:
        """Asynchronously list one page of this child document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Generated child version-summary payloads.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        return (await self.list_versions_page_async(start=start, limit=limit)).items

    async def list_versions_page_async(
        self, *, start: int = 0, limit: int = 40
    ) -> Page[ChildVersionSummary]:
        """Async variant of :meth:`list_versions_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            One page of generated child version-summary payloads with the full
            count alongside.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        matches = await self._collect_child_versions_async()
        window = matches[start : start + limit]
        return Page(items=window, total=len(matches), consumed=len(window))

    async def list_all_versions_async(self) -> list[ChildVersionSummary]:
        """Async variant of :meth:`list_all_versions`.

        Returns:
            Generated child version-summary payloads, newest parent version
            first.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
        """
        return await self._collect_child_versions_async()

    def get_version(
        self,
        *,
        version: str,
        changed_only: bool = False,
        include_display_label: bool = True,
    ) -> ChildVersion | None:
        """Fetch this child document as it was under one parent version.

        Args:
            version: The parent document's version identifier (the
                ``parent_version`` of a listed child version).
            changed_only: Whether to return only the fields that changed.
            include_display_label: Whether to include the display label.

        Returns:
            The generated child-version payload, or ``None`` when the child
            did not exist under that parent version.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_version_history_child_document(
                object_type_name=self.parent_type,
                document_id=self.parent_id,
                version=version,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                changed_only=changed_only,
                include_display_label=include_display_label,
            ),
            missing_is_none=True,
        )
        return cast(ChildVersion | None, result)

    async def get_version_async(
        self,
        *,
        version: str,
        changed_only: bool = False,
        include_display_label: bool = True,
    ) -> ChildVersion | None:
        """Asynchronously fetch this child document under one parent version.

        Args:
            version: The parent document's version identifier.
            changed_only: Whether to return only the fields that changed.
            include_display_label: Whether to include the display label.

        Returns:
            The generated child-version payload, or ``None`` when the child
            did not exist under that parent version.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_version_history_child_document_async(
                object_type_name=self.parent_type,
                document_id=self.parent_id,
                version=version,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                changed_only=changed_only,
                include_display_label=include_display_label,
            ),
            missing_is_none=True,
        )
        return cast(ChildVersion | None, result)

    def list_version_history_info(
        self,
        *,
        version: str,
        start: int = 0,
        limit: int = 40,
        sort_by: str | None = None,
    ) -> list[Historyinfo]:
        """List the additional history entries for this child under one parent version.

        Args:
            version: The parent document's version identifier.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Generated history-info payloads; empty when there are none.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_version_additional_history_child_document(
                object_type_name=self.parent_type,
                document_id=self.parent_id,
                version=version,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                start=start,
                limit=limit,
                sort_by=sort_by if sort_by is not None else UNSET,
            ),
            missing_is_none=True,
        )
        return cast(list[Historyinfo], collection_items(result))

    async def list_version_history_info_async(
        self,
        *,
        version: str,
        start: int = 0,
        limit: int = 40,
        sort_by: str | None = None,
    ) -> list[Historyinfo]:
        """Asynchronously list the additional history entries for one parent version.

        Args:
            version: The parent document's version identifier.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Generated history-info payloads; empty when there are none.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_version_additional_history_child_document_async(
                object_type_name=self.parent_type,
                document_id=self.parent_id,
                version=version,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                start=start,
                limit=limit,
                sort_by=sort_by if sort_by is not None else UNSET,
            ),
            missing_is_none=True,
        )
        return cast(list[Historyinfo], collection_items(result))

    def field_history(self, *, field_name: str, version: int) -> FieldValue | None:
        """Fetch one child field value from a historical version.

        Args:
            field_name: Child field name to inspect.
            version: Historical version number.

        Returns:
            The generated child field-history payload, or ``None`` when the
            version or field does not exist.
        """
        return ensure_datahub_success(
            self.datahub_api.get_child_document_field_value_history(
                object_type_name=self.parent_type,
                document_id=self.parent_id,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                field_name=field_name,
                version=version,
            ),
            missing_is_none=True,
        )

    async def field_history_async(self, *, field_name: str, version: int) -> FieldValue | None:
        """Asynchronously fetch one child field value from a historical version.

        Args:
            field_name: Child field name to inspect.
            version: Historical version number.

        Returns:
            The generated child field-history payload, or ``None`` when the
            version or field does not exist.
        """
        return ensure_datahub_success(
            await self.datahub_api.get_child_document_field_value_history_async(
                object_type_name=self.parent_type,
                document_id=self.parent_id,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                field_name=field_name,
                version=version,
            ),
            missing_is_none=True,
        )

    def _generated_client(self) -> Any:
        client = getattr(self.datahub_api, "_client", None)
        if client is None:
            raise DocumentRuntimeError(
                "Child image operations require an underlying generated client"
            )
        return client

    def _files_api_required(self) -> FilesAPI:
        if self.files_api is None:
            raise DocumentRuntimeError("Child image operations require the Files API")
        return self.files_api

    def _files_generated_client(self) -> Any:
        client = getattr(self._files_api_required(), "_client", None)
        if client is None:
            raise DocumentRuntimeError("Child image operations require an underlying Files client")
        return client

    def _folders_api_required(self) -> FoldersAPI:
        if self.folders_api is None:
            raise DocumentRuntimeError("Child image operations require the Folders API")
        return self.folders_api

    # The child's images are addressed as files of a document of the
    # child's own type. The .../children/{type}/{id}/files/{fileId} item route
    # is not in the Data Hub spec (the service answers 404 to HEAD and 405 to
    # DELETE); /documents/{childType}/{childId}/files/{fileId} is.

    def _current_attachment_if_match(self, *, attachment_id: AttachmentId) -> str | None:
        attachment_key = _attachment_id_value(attachment_id)
        client = self._generated_client()
        # The generated HEAD on the child's own file route.
        response = generated_reply(
            lambda: _file_headers_op.sync_detailed(
                self.child_type,
                self.child_id,
                attachment_key,
                client=client,
                include_extracted_content=UNSET,
            ),
            _datahub_errors,
        ).as_response()
        etag = response.headers.get("ETag") if response.status_code == 200 else None
        if not etag:
            # The delete then went out without If-Match and nothing said
            # so. The document delete logs this case; the child now
            # does too, so the one unguarded path is visible.
            logger.warning(
                "Reading the ETag of image %s on child %s/%s answered %s with no ETag; "
                "deleting it without If-Match.",
                attachment_key,
                self.child_type,
                self.child_id,
                response.status_code,
            )
            return None
        return cast(str, etag)

    async def _current_attachment_if_match_async(
        self, *, attachment_id: AttachmentId
    ) -> str | None:
        attachment_key = _attachment_id_value(attachment_id)
        client = self._generated_client()
        response = (
            await generated_reply_async(
                lambda: _file_headers_op.asyncio_detailed(
                    self.child_type,
                    self.child_id,
                    attachment_key,
                    client=client,
                    include_extracted_content=UNSET,
                ),
                _datahub_errors,
            )
        ).as_response()
        etag = response.headers.get("ETag") if response.status_code == 200 else None
        if not etag:
            # See ``_current_attachment_if_match``.
            logger.warning(
                "Reading the ETag of image %s on child %s/%s answered %s with no ETag; "
                "deleting it without If-Match.",
                attachment_key,
                self.child_type,
                self.child_id,
                response.status_code,
            )
            return None
        return cast(str, etag)

    def _build_attachment_file(
        self,
        *,
        file_id: str,
        name: str,
        content_type: str,
        size: int,
        location: str | None = None,
        category: str | None = None,
        description: str | None = None,
    ) -> AttachmentFile:
        return AttachmentFile(
            id=UUID(file_id),
            name=name,
            original_name=name,
            category=category if category is not None else UNSET,
            location=location if location is not None else f"/files/files/{file_id}/content",
            type_=content_type,
            size=size,
            description=description if description is not None else UNSET,
        )

    def _upload_file_resource(
        self,
        *,
        file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
        name: str | None,
        content_type: str | None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> tuple[int, FileResource, str, str]:
        return _upload_file_resource_managed(
            files_client=self._files_generated_client(),
            folders_api=self._folders_api_required(),
            file=file,
            name=name,
            content_type=content_type,
            upload_folder_path=upload_folder_path or self.upload_folder_path,
            upload_folder_uri=upload_folder_uri or self.upload_folder_uri,
            upload_folder_uri_cache=self.upload_folder_uri_cache,
            context=(
                "Child image upload for "
                f"{self.parent_type}/{self.parent_id} -> {self.child_type}/{self.child_id}"
            ),
        )

    async def _upload_file_resource_async(
        self,
        *,
        file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
        name: str | None,
        content_type: str | None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> tuple[int, FileResource, str, str]:
        return await _upload_file_resource_managed_async(
            files_client=self._files_generated_client(),
            folders_api=self._folders_api_required(),
            file=file,
            name=name,
            content_type=content_type,
            upload_folder_path=upload_folder_path or self.upload_folder_path,
            upload_folder_uri=upload_folder_uri or self.upload_folder_uri,
            upload_folder_uri_cache=self.upload_folder_uri_cache,
            context=(
                "Child image upload for "
                f"{self.parent_type}/{self.parent_id} -> {self.child_type}/{self.child_id}"
            ),
        )

    def _delete_detached_uploaded_file(self, *, file_id: str) -> None:
        result = self.datahub_api.delete_detached_file(file_id=file_id)
        ensure_datahub_success(result)

    async def _delete_detached_uploaded_file_async(self, *, file_id: str) -> None:
        result = await self.datahub_api.delete_detached_file_async(file_id=file_id)
        ensure_datahub_success(result)

    def _cleanup_detached_upload(self, *, file_id: str) -> None:
        """Delete a stored file that never got attached, without masking the caller's error."""
        # Cleanup must not mask the original child-upload error.
        try:
            self._delete_detached_uploaded_file(file_id=file_id)
        except Exception as cleanup_exc:
            logger.warning(
                "Failed to delete detached uploaded file %s after child "
                "upload error; the file may persist as an orphan. "
                "Cleanup error: %s",
                file_id,
                cleanup_exc,
            )

    async def _cleanup_detached_upload_async(self, *, file_id: str) -> None:
        """Asynchronously delete a stored file that never got attached; see the sync twin."""
        # Cleanup must not mask the original child-upload error.
        try:
            await self._delete_detached_uploaded_file_async(file_id=file_id)
        except Exception as cleanup_exc:
            logger.warning(
                "Failed to delete detached uploaded file %s after child "
                "upload error; the file may persist as an orphan. "
                "Cleanup error: %s",
                file_id,
                cleanup_exc,
            )

    def _list_files_page(self, start: int, limit: int) -> Page[AttachmentFile]:
        result = ensure_datahub_success(
            self.datahub_api.get_child_document_files(
                object_type_name=self.parent_type,
                object_id=self.parent_id,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                start=start,
                limit=limit,
            )
        )
        raw = cast(list[AttachmentFile], collection_items(result))
        return Page(items=raw, total=server_count(result), consumed=len(raw))

    async def _list_files_page_async(self, start: int, limit: int) -> Page[AttachmentFile]:
        result = ensure_datahub_success(
            await self.datahub_api.get_child_document_files_async(
                object_type_name=self.parent_type,
                object_id=self.parent_id,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                start=start,
                limit=limit,
            )
        )
        raw = cast(list[AttachmentFile], collection_items(result))
        return Page(items=raw, total=server_count(result), consumed=len(raw))

    def list_images(self) -> list[AttachmentFile]:
        """List this child document's image files, whatever their category.

        Returns:
            The child document's files whose content type is an image.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        # One request at the service's default page size (10) was read as
        # the whole listing, so a child with more files lost images past the
        # tenth. The listing is now walked page by page.
        files = [
            item
            for item in paginate(
                self._list_files_page,
                page_size=_FILE_PAGE_SIZE,
                id_of=_file_identity,
                label=f"Files of child {self.child_type}/{self.child_id}",
            )
        ]
        return cast(list[AttachmentFile], _image_files(files))

    async def list_images_async(self) -> list[AttachmentFile]:
        """Asynchronously list this child document's image files, whatever their category.

        Returns:
            The child document's files whose content type is an image.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        # The listing is walked page by page.
        files = [
            item
            async for item in paginate_async(
                self._list_files_page_async,
                page_size=_FILE_PAGE_SIZE,
                id_of=_file_identity,
                label=f"Files of child {self.child_type}/{self.child_id}",
            )
        ]
        return cast(list[AttachmentFile], _image_files(files))

    def get_image(self, *, attachment_id: AttachmentId) -> AttachmentFile | None:
        """Fetch one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            The matching child image payload, or ``None`` when not found.
        """
        attachment_key = _attachment_id_value(attachment_id)
        for image in self.list_images():
            if str(getattr(image, "id", "")) == attachment_key:
                return image
        return None

    async def get_image_async(self, *, attachment_id: AttachmentId) -> AttachmentFile | None:
        """Asynchronously fetch one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            The matching child image payload, or ``None`` when not found.
        """
        attachment_key = _attachment_id_value(attachment_id)
        for image in await self.list_images_async():
            if str(getattr(image, "id", "")) == attachment_key:
                return image
        return None

    def download_image(self, *, attachment_id: AttachmentId) -> bytes:
        """Download one child image attachment's binary content.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
            DocumentOperationError: If the service returned no binary content.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = self.get_image(attachment_id=attachment_key)
        if image is None:
            # A missing image raised the base operation error, so a
            # caller could not tell "gone" from a server failure.
            raise _missing_error(
                f"Image {attachment_key} was not found on child {self.child_type}/{self.child_id}"
            )
        result = ensure_datahub_success(
            self.datahub_api.get_file_associated_with_child_object(
                object_type_name=self.parent_type,
                object_id=self.parent_id,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                file_id=attachment_key,
            ),
            missing_is_none=True,
        )
        if result is None:
            raise _missing_error(
                f"Image {attachment_key} was not found on child {self.child_type}/{self.child_id}"
            )
        if isinstance(result, bytes | bytearray):
            return bytes(result)
        raise DocumentRuntimeError(
            f"Image {attachment_key} on child {self.child_type}/{self.child_id} "
            "did not return binary content"
        )

    async def download_image_async(self, *, attachment_id: AttachmentId) -> bytes:
        """Asynchronously download one child image attachment's binary content.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
            DocumentOperationError: If the service returned no binary content.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = await self.get_image_async(attachment_id=attachment_key)
        if image is None:
            # See ``download_image``.
            raise _missing_error(
                f"Image {attachment_key} was not found on child {self.child_type}/{self.child_id}"
            )
        result = ensure_datahub_success(
            await self.datahub_api.get_file_associated_with_child_object_async(
                object_type_name=self.parent_type,
                object_id=self.parent_id,
                child_doc_type=self.child_type,
                child_doc_id=self.child_id,
                file_id=attachment_key,
            ),
            missing_is_none=True,
        )
        if result is None:
            raise _missing_error(
                f"Image {attachment_key} was not found on child {self.child_type}/{self.child_id}"
            )
        if isinstance(result, bytes | bytearray):
            return bytes(result)
        raise DocumentRuntimeError(
            f"Image {attachment_key} on child {self.child_type}/{self.child_id} "
            "did not return binary content"
        )

    def upload_image(
        self,
        *,
        file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentFile:
        """Upload a new image attachment to the current child document.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name for the uploaded image.
            content_type: Optional MIME type override.
            category: VI image category of the child's entity type, such as
                ``photo``. The service refuses an unknown category.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created child image payload.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                upload failed, the service refused the attach, or the image was
                stored under a category other than ``category``. In the last
                case the image stays attached and the error's ``raw`` holds
                what the service stored.
            DocumentNotFoundError: If the parent or the child no longer exists.
            DocumentConflictError: If the parent changed under the SDK's feet.
            MalformedResponseError: If the service accepted the attach but the
                image is not among the child's images afterwards. The stored
                file is kept; list the child's images to find it.
        """
        # The name comes from the path or the file object, so the image
        # is streamed by the upload and never read into memory here.
        file_name = name or _infer_file_name(file) or f"{uuid4()}"
        mime_type = _guess_content_type(file_name, content_type)
        if not _is_image_content_type(mime_type):
            raise DocumentRuntimeError("Image uploads require an image content type")
        sent_bytes, upload_metadata, file_name, mime_type = self._upload_file_resource(
            file=file,
            name=file_name,
            content_type=mime_type,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
        )
        file_id = cast(str, upload_metadata.id)
        uploaded_type = getattr(upload_metadata, "content_type", UNSET)
        uploaded_type = uploaded_type if isinstance(uploaded_type, str) else mime_type
        # The attach was a POST to .../children/{type}/{id}/files, which the
        # Data Hub spec does not define and the service answers 405, so no image
        # was ever added to an existing child. A child's images are attached the
        # way a create-with-images attaches them: a CREATE file operation on the
        # child entry, written with the parent under its lock (live, 2026-10-20).
        attachment = self._build_attachment_file(
            file_id=file_id,
            name=file_name,
            content_type=cast(str, uploaded_type),
            size=sent_bytes,
            location=_file_content_location(upload_metadata, file_id=file_id),
            category=category,
            description=description,
        ).to_dict()

        def mutate(children: list[Any]) -> Sequence[Mapping[str, Any]]:
            index, payload = self._locate_child(children)
            updated = [_child_payload_dict(child) for child in children]
            entry = self._denormalize_child_payload(payload)
            entry["fileOperations"] = [{"method": "CREATE", "body": attachment}]
            updated[index] = entry
            return updated

        attached = False
        try:
            try:
                _rewrite_children_locked(
                    datahub_api=self.datahub_api,
                    parent_type=self.parent_type,
                    parent_id=self.parent_id,
                    child_type=self.child_type,
                    mutate=mutate,
                )
            except SVIError as exc:
                # The parent may hold the reference already; deleting the
                # stored file then would break the child's image.
                attached = bool(getattr(exc, "outcome_unknown", False))
                raise
            attached = True
            created = self.get_image(attachment_id=file_id)
            if created is None:
                raise _malformed_success_error(
                    "document",
                    f"child image attach on {self.child_type}/{self.child_id}",
                    status_code=200,
                    content=b"",
                )
            if category is not None:
                _require_stored_category(
                    created,
                    requested=category,
                    target=f"child {self.child_type}/{self.child_id}",
                )
            return created
        finally:
            # This cleanup sat in `except Exception`, so Ctrl-C or a
            # cancelled task between the store and the attach skipped it and
            # left the stored file in the managed folder with no child document
            # pointing at it. A success flag in `finally` runs on any exit.
            if not attached:
                self._cleanup_detached_upload(file_id=file_id)

    async def upload_image_async(
        self,
        *,
        file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentFile:
        """Asynchronously upload a new image attachment to the current child document.

        Same store, locked parent write and cleanup as :meth:`upload_image`.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name for the uploaded image.
            content_type: Optional MIME type override.
            category: VI image category of the child's entity type, such as
                ``photo``. The service refuses an unknown category.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created child image payload.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                upload failed, the service refused the attach, or the image was
                stored under a category other than ``category``. In the last
                case the image stays attached and the error's ``raw`` holds
                what the service stored.
            DocumentNotFoundError: If the parent or the child no longer exists.
            DocumentConflictError: If the parent changed under the SDK's feet.
            MalformedResponseError: If the service accepted the attach but the
                image is not among the child's images afterwards. The stored
                file is kept; list the child's images to find it.
        """
        # The image is streamed by the upload and never read into memory here.
        file_name = name or _infer_file_name(file) or f"{uuid4()}"
        mime_type = _guess_content_type(file_name, content_type)
        if not _is_image_content_type(mime_type):
            raise DocumentRuntimeError("Image uploads require an image content type")
        sent_bytes, upload_metadata, file_name, mime_type = await self._upload_file_resource_async(
            file=file,
            name=file_name,
            content_type=mime_type,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
        )
        file_id = cast(str, upload_metadata.id)
        uploaded_type = getattr(upload_metadata, "content_type", UNSET)
        uploaded_type = uploaded_type if isinstance(uploaded_type, str) else mime_type
        # See ``upload_image``; the image is attached as a CREATE file
        # operation on the child entry, written with the parent under its lock.
        attachment = self._build_attachment_file(
            file_id=file_id,
            name=file_name,
            content_type=cast(str, uploaded_type),
            size=sent_bytes,
            location=_file_content_location(upload_metadata, file_id=file_id),
            category=category,
            description=description,
        ).to_dict()

        def mutate(children: list[Any]) -> Sequence[Mapping[str, Any]]:
            index, payload = self._locate_child(children)
            updated = [_child_payload_dict(child) for child in children]
            entry = self._denormalize_child_payload(payload)
            entry["fileOperations"] = [{"method": "CREATE", "body": attachment}]
            updated[index] = entry
            return updated

        attached = False
        try:
            try:
                await _rewrite_children_locked_async(
                    datahub_api=self.datahub_api,
                    parent_type=self.parent_type,
                    parent_id=self.parent_id,
                    child_type=self.child_type,
                    mutate=mutate,
                )
            except SVIError as exc:
                # The parent may hold the reference already; deleting the
                # stored file then would break the child's image.
                attached = bool(getattr(exc, "outcome_unknown", False))
                raise
            attached = True
            created = await self.get_image_async(attachment_id=file_id)
            if created is None:
                raise _malformed_success_error(
                    "document",
                    f"child image attach on {self.child_type}/{self.child_id}",
                    status_code=200,
                    content=b"",
                )
            if category is not None:
                _require_stored_category(
                    created,
                    requested=category,
                    target=f"child {self.child_type}/{self.child_id}",
                )
            return created
        finally:
            # A success flag in `finally` runs on any exit, a cancelled
            # task included.
            if not attached:
                await self._cleanup_detached_upload_async(file_id=file_id)

    def delete_image(self, *, attachment_id: AttachmentId) -> None:
        """Delete one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
            DocumentConflictError: If the image changed since its version was
                read (HTTP 412); refresh the child and retry.
            DocumentOperationError: If the service refused the delete, or the
                image is still listed after it.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = self.get_image(attachment_id=attachment_key)
        if image is None:
            # See ``download_image``.
            raise _missing_error(
                f"Image {attachment_key} was not found on child {self.child_type}/{self.child_id}"
            )
        # This sent DELETE .../children/{type}/{id}/files/{fileId}, a
        # route the spec does not define; the service answered 405 and no child
        # image could be removed. The documented file route on the child itself
        # removes it (live, 2026-10-20), guarded by the file's ETag.
        # Through the generated deleteFile, which the generator gives
        # the If-Match the spec omits.
        if_match = self._current_attachment_if_match(attachment_id=attachment_key)
        client = self._generated_client()
        response = generated_reply(
            lambda: _delete_file_op.sync_detailed(
                self.child_type,
                self.child_id,
                attachment_key,
                client=client,
                if_match=if_match if if_match is not None else UNSET,
            ),
            _datahub_errors,
        ).as_response()
        target = f"child {self.child_type}/{self.child_id}"
        if response.status_code == 412:
            raise DocumentConflictError(
                f"Image {attachment_key} on {target} changed since it was read "
                "(HTTP 412). Refresh the child and retry the delete.",
                status_code=412,
                raw=response.content,
            )
        if response.status_code not in {200, 204, 404}:
            raise DocumentRuntimeError(
                _response_error_message(response, "Child image delete failed"),
                status_code=response.status_code,
                raw=response.content,
            )
        if self.get_image(attachment_id=attachment_key) is not None:
            raise DocumentRuntimeError(
                f"Child image delete returned {response.status_code} but image "
                f"{attachment_key} is still listed on {target}",
                status_code=response.status_code,
            )

    async def delete_image_async(self, *, attachment_id: AttachmentId) -> None:
        """Asynchronously delete one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
            DocumentConflictError: If the image changed since its version was
                read (HTTP 412); refresh the child and retry.
            DocumentOperationError: If the service refused the delete, or the
                image is still listed after it.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = await self.get_image_async(attachment_id=attachment_key)
        if image is None:
            # See ``download_image``.
            raise _missing_error(
                f"Image {attachment_key} was not found on child {self.child_type}/{self.child_id}"
            )
        # The documented file route on the child itself, guarded by the
        # file's ETag. See ``delete_image``.
        if_match = await self._current_attachment_if_match_async(attachment_id=attachment_key)
        client = self._generated_client()
        response = (
            await generated_reply_async(
                lambda: _delete_file_op.asyncio_detailed(
                    self.child_type,
                    self.child_id,
                    attachment_key,
                    client=client,
                    if_match=if_match if if_match is not None else UNSET,
                ),
                _datahub_errors,
            )
        ).as_response()
        target = f"child {self.child_type}/{self.child_id}"
        if response.status_code == 412:
            raise DocumentConflictError(
                f"Image {attachment_key} on {target} changed since it was read "
                "(HTTP 412). Refresh the child and retry the delete.",
                status_code=412,
                raw=response.content,
            )
        if response.status_code not in {200, 204, 404}:
            raise DocumentRuntimeError(
                _response_error_message(response, "Child image delete failed"),
                status_code=response.status_code,
                raw=response.content,
            )
        if await self.get_image_async(attachment_id=attachment_key) is not None:
            raise DocumentRuntimeError(
                f"Child image delete returned {response.status_code} but image "
                f"{attachment_key} is still listed on {target}",
                status_code=response.status_code,
            )

    def entity_type(self) -> EntityType | None:
        """Fetch the entity-type definition backing this child document's type.

        Caches the type's MANAGED/SOURCE mode on the runtime as a side effect.

        Returns:
            The entity-type definition, or ``None`` when it cannot be found.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_stored_object_by_name(
                name=self.child_type,
                exclude_unauthorized=False,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        entity_type = cast(EntityType, result)
        type_code = getattr(entity_type, "type_", UNSET)
        if type_code is not UNSET:
            self.entity_type_mode = cast(str, type_code)
        return entity_type

    async def entity_type_async(self) -> EntityType | None:
        """Asynchronously fetch the entity-type definition backing this child's type.

        Caches the type's MANAGED/SOURCE mode on the runtime as a side effect.

        Returns:
            The entity-type definition, or ``None`` when it cannot be found.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_stored_object_by_name_async(
                name=self.child_type,
                exclude_unauthorized=False,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        entity_type = cast(EntityType, result)
        type_code = getattr(entity_type, "type_", UNSET)
        if type_code is not UNSET:
            self.entity_type_mode = cast(str, type_code)
        return entity_type

    def entity_field_infos(self, *, writable_only: bool = False) -> dict[str, EntityFieldInfo]:
        """Return normalized field metadata for the current child document type.

        Args:
            writable_only: Whether to omit non-writable fields.

        Returns:
            Normalized field metadata keyed by VI field name.
        """
        entity_type = self.entity_type()
        if entity_type is None:
            return {}
        return entity_type_fields(entity_type, writable_only=writable_only)

    def is_external(self) -> bool:
        """Return whether the child-document type is backed by an external source."""
        if self.entity_type_mode is None:
            self.entity_type()
        return self.entity_type_mode == "SOURCE"

    def parent_is_external(self) -> bool:
        """Return whether the parent document type is backed by an external source."""
        if self.parent_entity_type_mode is None:
            result = ensure_datahub_success(
                self.datahub_api.get_stored_object_by_name(
                    name=self.parent_type,
                    exclude_unauthorized=False,
                ),
                missing_is_none=True,
            )
            if result is not None:
                type_code = getattr(result, "type_", UNSET)
                if type_code is not UNSET:
                    self.parent_entity_type_mode = cast(str, type_code)
        return self.parent_entity_type_mode == "SOURCE"

    def assert_mutable(self, operation: str) -> None:
        """Raise when the child or parent entity type cannot be mutated.

        Args:
            operation: Human-readable operation name used in the error message.
        """
        target = f"child {self.child_type}/{self.child_id}"
        if self.parent_is_external():
            raise _source_type_refusal(
                operation, target, f"parent {self.parent_type}/{self.parent_id}"
            )
        if self.is_external():
            raise _source_type_refusal(operation, target, repr(self.child_type))

    async def is_external_async(self) -> bool:
        """Asynchronously return whether the child type is backed by an external source."""
        if self.entity_type_mode is None:
            await self.entity_type_async()
        return self.entity_type_mode == "SOURCE"

    async def parent_is_external_async(self) -> bool:
        """Asynchronously return whether the parent type is backed by an external source."""
        if self.parent_entity_type_mode is None:
            result = ensure_datahub_success(
                await self.datahub_api.get_stored_object_by_name_async(
                    name=self.parent_type,
                    exclude_unauthorized=False,
                ),
                missing_is_none=True,
            )
            if result is not None:
                type_code = getattr(result, "type_", UNSET)
                if type_code is not UNSET:
                    self.parent_entity_type_mode = cast(str, type_code)
        return self.parent_entity_type_mode == "SOURCE"

    async def assert_mutable_async(self, operation: str) -> None:
        """Asynchronously raise when the child or parent entity type cannot be mutated.

        Args:
            operation: Human-readable operation name used in the error message.

        Raises:
            DocumentRuntimeError: When the parent or the child type is a SOURCE type.
        """
        target = f"child {self.child_type}/{self.child_id}"
        if await self.parent_is_external_async():
            raise _source_type_refusal(
                operation, target, f"parent {self.parent_type}/{self.parent_id}"
            )
        if await self.is_external_async():
            raise _source_type_refusal(operation, target, repr(self.child_type))

    def _fetch_child(self, *, missing_is_none: bool) -> PlainDocument | None:
        # Only the first page of related documents (40 rows) was read, so
        # refresh() reported the 41st child onward as missing. ChildDocumentCollection
        # .get() already pages; this read now does the same.
        def fetch_page(start: int, limit: int) -> Page[PlainDocument]:
            result = ensure_datahub_success(
                self.datahub_api.get_related_documents(
                    entity_type_name=self.parent_type,
                    document_id=self.parent_id,
                    relationship_type_name=self.child_type,
                    start=start,
                    limit=limit,
                ),
                missing_is_none=missing_is_none,
            )
            items = getattr(result, "items", UNSET) if result is not None else UNSET
            if items is UNSET:
                return Page(items=[])
            raw = cast(list[PlainDocument], items)
            return Page(items=raw, total=server_count(result), consumed=len(raw))

        for item in paginate(
            fetch_page,
            page_size=_CHILD_PAGE_SIZE,
            id_of=_document_identifier,
            label=f"Child document ({self.child_type}) listing",
        ):
            if _document_identifier(item) == self.child_id:
                return item
        return None

    async def _fetch_child_async(self, *, missing_is_none: bool) -> PlainDocument | None:
        # See the sync twin.
        async def fetch_page(start: int, limit: int) -> Page[PlainDocument]:
            result = ensure_datahub_success(
                await self.datahub_api.get_related_documents_async(
                    entity_type_name=self.parent_type,
                    document_id=self.parent_id,
                    relationship_type_name=self.child_type,
                    start=start,
                    limit=limit,
                ),
                missing_is_none=missing_is_none,
            )
            items = getattr(result, "items", UNSET) if result is not None else UNSET
            if items is UNSET:
                return Page(items=[])
            raw = cast(list[PlainDocument], items)
            return Page(items=raw, total=server_count(result), consumed=len(raw))

        async for item in paginate_async(
            fetch_page,
            page_size=_CHILD_PAGE_SIZE,
            id_of=_document_identifier,
            label=f"Child document ({self.child_type}) listing",
        ):
            if _document_identifier(item) == self.child_id:
                return item
        return None

    def _locate_child(self, children: Sequence[Any]) -> tuple[int, dict[str, Any]]:
        """Find this child among the parent's children read under the lock.

        Args:
            children: Child entries as read from the locked parent snapshot.

        Returns:
            The child's index and its normalized payload.

        Raises:
            DocumentNotFoundError: If the child is no longer on the parent.
        """
        # The id used to be defaulted to this child's id before the
        # comparison, so an entry without an id matched first and the write went
        # to that record. Only the id the server sent identifies a child.
        for index, child in enumerate(children):
            if _sent_child_id(child) == self.child_id:
                return index, self._normalize_child_payload(child)
        raise DocumentNotFoundError(
            f"Child document {self.child_type}/{self.child_id} was not found on "
            f"{self.parent_type}/{self.parent_id}"
        )

    def _child_from_parent_snapshot(self, parent_snapshot: EnrichedDocument) -> PlainDocument:
        children = _field_values(parent_snapshot).get(self.child_type, [])
        for child in children:
            if _sent_child_id(child) == self.child_id:
                return PlainDocument.from_dict(self._normalize_child_payload(child))
        raise DocumentRuntimeError(
            f"Updated parent {self.parent_type}/{self.parent_id} did not include child "
            f"{self.child_type}/{self.child_id}"
        )

    def _normalize_child_payload(self, value: Any) -> dict[str, Any]:
        if hasattr(value, "to_dict"):
            payload = cast(dict[str, Any], value.to_dict())
        else:
            payload = dict(value)
        payload.setdefault("objectTypeName", self.child_type)
        payload.setdefault("id", self.child_id)
        field_values = payload.get("fieldValues")
        if field_values is None:
            field_values = {
                key: payload.pop(key)
                for key in list(payload.keys())
                if key not in {"objectTypeName", "id", "displayLabel"}
            }
            payload["fieldValues"] = field_values
        return payload

    def _denormalize_child_payload(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        normalized = dict(payload)
        normalized.setdefault("objectTypeName", self.child_type)
        normalized.setdefault("id", self.child_id)
        field_values = normalized.get("fieldValues")
        if isinstance(field_values, DocumentFieldValues):
            normalized["fieldValues"] = field_values.to_dict()
        elif not isinstance(field_values, dict):
            normalized["fieldValues"] = dict(cast(Mapping[str, Any], field_values or {}))
        return normalized

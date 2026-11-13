# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The state every part of a bound document runtime shares.

:class:`DocumentRuntimeState` holds the fields of a bound top-level document:
its identity, the generated API namespaces, the cached snapshot, the cached
MANAGED/SOURCE mode of its entity type and the upload-folder settings. It also
owns the two things every resource operation relies on: re-reading the
snapshot, and refusing a write to a SOURCE entity type.

The resource operations (comments, attachments, relationships, history,
conditions, sheets) are classes in their own modules that build on this one;
:class:`~sasvi._document_runtime_core.DocumentRuntime` combines them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, cast

from ._document_runtime_metadata import (
    DocumentRuntimeError,
    _missing_error,
    _source_type_refusal,
)
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.entity_type import EntityType
from ._generated.datahub.types import UNSET
from .api import DatahubAPI, FilesAPI, FoldersAPI, SandAPI
from .errors import ensure_datahub_success


@dataclass(repr=False)
class DocumentRuntimeState:
    """Fields, snapshot refresh and the SOURCE-type guard of a bound document.

    The base of every document-runtime part. It declares the state the parts
    share, so each part reads the same snapshot and the same cached entity-type
    mode, and a write anywhere is refused the same way for a SOURCE type.
    """

    # The parts are classes over this base, not collaborators the runtime holds.
    # Every part reads and replaces the same snapshot and entity-type cache, and
    # the bound handles call the runtime as one object. A collaborator would need
    # a back-reference to this state and a forwarding method on the runtime for
    # each of its operations.

    datahub_api: DatahubAPI
    document_type: str
    document_id: str
    snapshot: EnrichedDocument
    files_api: FilesAPI | None = None
    folders_api: FoldersAPI | None = None
    sand_api: SandAPI | None = None
    entity_type_mode: str | None = None
    upload_folder_path: str = "/visual-investigator"
    upload_folder_uri: str | None = None
    upload_folder_uri_cache: dict[tuple[str | None, str | None], str] = field(default_factory=dict)

    def refresh(self) -> EnrichedDocument:
        """Re-fetch the document and update the cached snapshot.

        Returns:
            The freshly fetched document snapshot.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
        """
        refreshed = ensure_datahub_success(
            self.datahub_api.get_document(
                entity_type_name=self.document_type,
                document_id=self.document_id,
                include_display_label=True,
            )
        )
        if refreshed is None:
            raise _missing_error(f"Document {self.document_type}/{self.document_id} was not found")
        self.snapshot = cast(EnrichedDocument, refreshed)
        return self.snapshot

    async def refresh_async(self) -> EnrichedDocument:
        """Asynchronously re-fetch the document and update the cached snapshot.

        Returns:
            The freshly fetched document snapshot.

        Raises:
            DocumentNotFoundError: If the document no longer exists.
        """
        refreshed = ensure_datahub_success(
            await self.datahub_api.get_document_async(
                entity_type_name=self.document_type,
                document_id=self.document_id,
                include_display_label=True,
            )
        )
        if refreshed is None:
            raise _missing_error(f"Document {self.document_type}/{self.document_id} was not found")
        self.snapshot = cast(EnrichedDocument, refreshed)
        return self.snapshot

    def entity_type(self) -> EntityType | None:
        """Fetch the entity-type definition backing this document's type.

        Caches the type's MANAGED/SOURCE mode on the runtime as a side effect.

        Returns:
            The entity-type definition, or ``None`` when it cannot be found.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_stored_object_by_name(
                name=self.document_type,
                exclude_unauthorized=False,
            ),
            missing_is_none=True,
        )
        return self._remember_entity_type(result)

    async def entity_type_async(self) -> EntityType | None:
        """Asynchronously fetch the entity-type definition backing this type.

        Caches the type's MANAGED/SOURCE mode on the runtime as a side effect.

        Returns:
            The entity-type definition, or ``None`` when it cannot be found.
        """
        # The async update path reached the *synchronous* metadata call, so two
        # blocking HTTP round trips ran on the event loop before the coroutine yielded
        # once. A native async binding already existed; the runtime simply had no async
        # twin to route through.
        result = ensure_datahub_success(
            await self.datahub_api.get_stored_object_by_name_async(
                name=self.document_type,
                exclude_unauthorized=False,
            ),
            missing_is_none=True,
        )
        return self._remember_entity_type(result)

    def fetch_entity_type_mode(self) -> str | None:
        """Return the MANAGED/SOURCE mode of this document's entity type.

        Reading the ``entity_type_mode`` attribute never sends a request. This
        call does, when nothing is cached.

        Returns:
            The cached mode when one is known, else the mode from a fresh
            entity-type read, or ``None`` when the type cannot be found.
        """
        # The explicit form of what the ``entity_type_mode`` property did on a
        # cache miss, where a plain attribute read sent a blocking GET.
        if self.entity_type_mode is not None:
            return self.entity_type_mode
        entity_type = self.entity_type()
        type_code = getattr(entity_type, "type_", UNSET) if entity_type is not None else UNSET
        return None if type_code is UNSET else cast(str, type_code)

    async def fetch_entity_type_mode_async(self) -> str | None:
        """Asynchronously return the MANAGED/SOURCE mode of the entity type.

        See :meth:`fetch_entity_type_mode`.

        Returns:
            The cached mode when one is known, else the mode from a fresh
            entity-type read, or ``None`` when the type cannot be found.
        """
        # See fetch_entity_type_mode.
        if self.entity_type_mode is not None:
            return self.entity_type_mode
        entity_type = await self.entity_type_async()
        type_code = getattr(entity_type, "type_", UNSET) if entity_type is not None else UNSET
        return None if type_code is UNSET else cast(str, type_code)

    def _remember_entity_type(self, result: Any) -> EntityType | None:
        """Cache the MANAGED/SOURCE mode from a fetched entity type.

        Args:
            result: The entity-type payload the server returned, or ``None``.

        Returns:
            The entity-type definition, or ``None`` when it could not be found.
        """
        if result is None:
            return None
        entity_type = cast(EntityType, result)
        type_code = getattr(entity_type, "type_", UNSET)
        if type_code is not UNSET:
            self.entity_type_mode = cast(str, type_code)
        return entity_type

    def _assert_mutable_for(self, entity_type: EntityType | None, operation: str) -> None:
        """Raise when an already-fetched entity type cannot be mutated.

        The pure half of :meth:`assert_mutable`, so a caller that has
        already paid for the metadata does not fetch it a second time.

        Args:
            entity_type: The entity type backing this document, if any.
            operation: Human-readable operation name used in the error message.

        Raises:
            DocumentRuntimeError: When the type is an external SOURCE type.
        """
        type_code = getattr(entity_type, "type_", UNSET) if entity_type is not None else UNSET
        if type_code is UNSET or type_code != "SOURCE":
            return
        raise self._source_type_refusal(operation)

    def _source_type_refusal(self, operation: str) -> DocumentRuntimeError:
        return _source_type_refusal(
            operation, f"{self.document_type}/{self.document_id}", repr(self.document_type)
        )

    def is_external(self) -> bool:
        """Return whether the document type is backed by an external source."""
        if self.entity_type_mode is None:
            self.entity_type()
        return self.entity_type_mode == "SOURCE"

    def assert_mutable(self, operation: str) -> None:
        """Raise when the current document type cannot be mutated.

        Args:
            operation: Human-readable operation name used in the error message.

        Raises:
            DocumentRuntimeError: When the type is an external SOURCE type.
        """
        if self.entity_type_mode is None:
            self.entity_type()
        if self.entity_type_mode != "SOURCE":
            return
        raise self._source_type_refusal(operation)

    async def assert_mutable_async(self, operation: str) -> None:
        """Async twin of :meth:`assert_mutable` that reads metadata without blocking.

        Args:
            operation: Human-readable operation name used in the error message.

        Raises:
            DocumentRuntimeError: When the type is an external SOURCE type.
        """
        # Async deletes, relationship edits and sheet copies called the
        # sync guard, which fetched entity metadata with a blocking request on
        # the event loop the first time a document was touched.
        if self.entity_type_mode is None:
            await self.entity_type_async()
        if self.entity_type_mode != "SOURCE":
            return
        raise self._source_type_refusal(operation)

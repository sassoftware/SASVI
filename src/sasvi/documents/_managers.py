# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Bound per-document manager helpers for related-resource operations.

Each manager wraps a :class:`~sasvi._document_runtime.DocumentRuntime` (or
:class:`~sasvi._document_runtime.ChildDocumentRuntime`) bound to one document and
exposes a small, discoverable surface for comments, attachments, images,
conditions, relationships, and history. Each returns handwritten record
wrappers rather than raw generated models. They are constructed and attached by the
:class:`~sasvi.documents.Document` wrapper, not instantiated directly.
"""

from __future__ import annotations

import builtins
import os
from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeAlias, cast
from uuid import UUID

from .._document_runtime import ChildDocumentRuntime, DocumentRuntime
from .._fsutil import PrivateFileWriter
from .._service_utils import Page, paginate, paginate_async
from ..errors import DocumentOperationError
from ._history import _action_type_query
from ._relationships import (
    DocumentRelationshipsService,
    RelationshipLinkUpdate,
    _created_link_record,
)
from ._wrappers import (
    ActionRecord,
    ActionSummaryRecord,
    AttachmentRecord,
    ChildVersionRecord,
    ChildVersionSummaryRecord,
    CommentCategoryRecord,
    CommentRecord,
    FieldHistoryRecord,
    HistoryInfoRecord,
    RelationshipLinkRecord,
    VersionRecord,
    VersionSummaryRecord,
)

if TYPE_CHECKING:
    from .._condition_records import ConfiguredConditionRecord, DocumentConditionEvaluationResult
    from ..types import ActionType, CommentCategory

AttachmentId: TypeAlias = str | UUID


def _require_batch_size(batch_size: int) -> None:
    if batch_size <= 0:
        raise DocumentOperationError("batch_size must be greater than 0")


class CommentsManager:
    """Bound helper for comment operations on one document.

    Args:
        runtime: Document runtime bound to the current document snapshot.
    """

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the comments manager to a document runtime.

        Args:
            runtime: Document runtime bound to the current document snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "CommentsManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .list(), .create(...), .update_category(...), or .categories())"
        )

    def list(self, *, start: int = 0, limit: int = 50) -> builtins.list[CommentRecord]:
        """List comments attached to the current document.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of comments to return.

        Returns:
            Handwritten :class:`CommentRecord` wrappers. Each exposes clean
            ``X | None`` properties plus ``.raw`` for the generated ``Comment``
            model.

        Raises:
            DocumentNotFoundError: If the document does not exist.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        return [
            CommentRecord(item) for item in self._runtime.list_comments(start=start, limit=limit)
        ]

    async def list_async(self, *, start: int = 0, limit: int = 50) -> builtins.list[CommentRecord]:
        """Asynchronously list comments attached to the current document.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of comments to return.

        Returns:
            Handwritten :class:`CommentRecord` wrappers.

        Raises:
            DocumentNotFoundError: If the document does not exist.
            DocumentOperationError: If the Data Hub refuses the read.
        """
        return [
            CommentRecord(item)
            for item in await self._runtime.list_comments_async(start=start, limit=limit)
        ]

    def create(
        self, *, text: str, category: CommentCategory | str = "GENERAL"
    ) -> builtins.list[CommentRecord]:
        """Create a comment on the current document.

        Args:
            text: Comment body text.
            category: VI comment category code (see ``sasvi.types.CommentCategory``).

        Returns:
            The refreshed comment list (as :class:`CommentRecord` wrappers)
            after the new comment is created.

        Raises:
            DocumentNotFoundError: If the document does not exist.
            DocumentOperationError: If the Data Hub refuses the comment, for example for an unknown
                category.
        """
        return [
            CommentRecord(item)
            for item in self._runtime.create_comment(text=text, category=category)
        ]

    async def create_async(
        self, *, text: str, category: CommentCategory | str = "GENERAL"
    ) -> builtins.list[CommentRecord]:
        """Asynchronously create a comment on the current document.

        Args:
            text: Comment body text.
            category: VI comment category code (see ``sasvi.types.CommentCategory``).

        Returns:
            The refreshed comment list after the new comment is created.

        Raises:
            DocumentNotFoundError: If the document does not exist.
            DocumentOperationError: If the Data Hub refuses the comment, for example for an unknown
                category.
        """
        return [
            CommentRecord(item)
            for item in await self._runtime.create_comment_async(text=text, category=category)
        ]

    def update_category(self, *, comment_id: int, category: CommentCategory | str) -> CommentRecord:
        """Change the category of one existing comment.

        The category is the only mutable property of a comment: the Data Hub
        keeps the text, author, and timestamps read-only for audit accuracy.

        Args:
            comment_id: Identifier of the comment to re-categorize.
            category: New category code (see ``sasvi.types.CommentCategory``).

        Returns:
            The updated comment.

        Raises:
            DocumentNotFoundError: If no comment with ``comment_id`` exists on
                the document.
            DocumentOperationError: If the Data Hub rejects the update.
        """
        return CommentRecord(
            self._runtime.update_comment_category(comment_id=comment_id, category=category)
        )

    async def update_category_async(
        self, *, comment_id: int, category: CommentCategory | str
    ) -> CommentRecord:
        """Asynchronously change the category of one existing comment.

        Args:
            comment_id: Identifier of the comment to re-categorize.
            category: New category code (see ``sasvi.types.CommentCategory``).

        Returns:
            The updated comment.

        Raises:
            DocumentNotFoundError: If no comment with ``comment_id`` exists on
                the document.
            DocumentOperationError: If the Data Hub rejects the update.
        """
        return CommentRecord(
            await self._runtime.update_comment_category_async(
                comment_id=comment_id, category=category
            )
        )

    def categories(self) -> builtins.list[CommentCategoryRecord]:
        """List the comment categories in use on the document with their counts.

        Returns:
            One record per category that has at least one comment.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return [CommentCategoryRecord(item) for item in self._runtime.list_comment_categories()]

    async def categories_async(self) -> builtins.list[CommentCategoryRecord]:
        """Asynchronously list the comment categories in use on the document.

        Returns:
            One record per category that has at least one comment.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return [
            CommentCategoryRecord(item)
            for item in await self._runtime.list_comment_categories_async()
        ]


class AttachmentsManager:
    """Bound helper for attachment operations on one document.

    Args:
        runtime: Document runtime bound to the current document snapshot.
    """

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the attachments manager to a document runtime.

        Args:
            runtime: Document runtime bound to the current document snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "AttachmentsManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .list(), .get(...), .download(...), .upload(...), or .delete(...))"
        )

    def list(self) -> builtins.list[AttachmentRecord]:
        """List attachments on the current document.

        Every file of category ``Attachment`` is returned, whatever its
        content type, and so is every file of another category that is not
        an image, such as one uploaded with ``upload(category=...)``. An image
        filed under an image category is what VI's image gallery shows; it is
        returned by ``images.list()``, not here.

        Returns:
            :class:`AttachmentRecord` wrappers. Each exposes clean
            ``X | None`` properties plus ``.raw`` for the generated ``File``
            model.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        return [AttachmentRecord(item) for item in self._runtime.list_attachment_files()]

    async def list_async(self) -> builtins.list[AttachmentRecord]:
        """Asynchronously list attachments on the current document.

        Returns the same files as :meth:`list`.

        Returns:
            :class:`AttachmentRecord` wrappers.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        return [
            AttachmentRecord(item) for item in await self._runtime.list_attachment_files_async()
        ]

    def get(self, *, attachment_id: AttachmentId) -> AttachmentRecord | None:
        """Fetch one attachment by id.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            The attachment record, or ``None`` when no attachment matches.
        """
        raw = self._runtime.get_attachment(attachment_id=attachment_id)
        return AttachmentRecord(raw) if raw is not None else None

    async def get_async(self, *, attachment_id: AttachmentId) -> AttachmentRecord | None:
        """Asynchronously fetch one attachment by id.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            The attachment record, or ``None`` when no attachment matches.
        """
        raw = await self._runtime.get_attachment_async(attachment_id=attachment_id)
        return AttachmentRecord(raw) if raw is not None else None

    def download(self, *, attachment_id: AttachmentId) -> bytes:
        """Download one attachment's binary content.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            Raw attachment bytes.

        Note:
            The entire attachment is buffered in memory and returned as bytes.
            For a large attachment use ``download_to`` or ``iter_bytes``.
        """
        return self._runtime.download_attachment(attachment_id=attachment_id)

    async def download_async(self, *, attachment_id: AttachmentId) -> bytes:
        """Asynchronously download one attachment's binary content.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            Raw attachment bytes.

        Note:
            The entire attachment is buffered in memory and returned as bytes.
            For a large attachment use ``download_to_async`` or ``iter_bytes_async``.
        """
        return await self._runtime.download_attachment_async(attachment_id=attachment_id)

    def iter_bytes(
        self, *, attachment_id: AttachmentId, chunk_size: int | None = None
    ) -> Iterator[bytes]:
        """Stream one attachment's content in chunks.

        ``download`` returns the whole attachment as one ``bytes``. This yields
        it piece by piece, so memory use does not grow with the file.
        The bytes yielded count against ``max_response_bytes``. The request is
        sent once, without retries.

        Args:
            attachment_id: Attachment identifier or UUID.
            chunk_size: Largest chunk to yield, 256 KiB by default.

        Returns:
            An iterator over the attachment's bytes, in order.

        Raises:
            DocumentOperationError: If the attachment does not exist, or the
                content route answers another error status (the typed subclass
                for that status is raised).
            ResponseTooLargeError: If the body passes ``max_response_bytes``.
            NetworkError: If the transfer fails before it completes, including
                ``ServiceUnreachableError`` and ``TLSError``.
        """
        # A download had to fit in memory before the caller saw its first byte.
        return self._runtime.iter_attachment_bytes(
            attachment_id=attachment_id, chunk_size=chunk_size
        )

    def iter_bytes_async(
        self, *, attachment_id: AttachmentId, chunk_size: int | None = None
    ) -> AsyncIterator[bytes]:
        """Asynchronously stream one attachment's content in chunks.

        Use it with ``async for``. The bytes yielded count against
        ``max_response_bytes``. The request is sent once, without retries.

        Args:
            attachment_id: Attachment identifier or UUID.
            chunk_size: Largest chunk to yield, 256 KiB by default.

        Returns:
            An async iterator over the attachment's bytes, in order.

        Raises:
            DocumentOperationError: If the attachment does not exist, or the
                content route answers another error status (the typed subclass
                for that status is raised).
            ResponseTooLargeError: If the body passes ``max_response_bytes``.
            NetworkError: If the transfer fails before it completes, including
                ``ServiceUnreachableError`` and ``TLSError``.
        """
        # live-waiver: iter_bytes_async -- same GET as iter_bytes, which the live suite reads
        return self._runtime.iter_attachment_bytes_async(
            attachment_id=attachment_id, chunk_size=chunk_size
        )

    def download_to(
        self,
        path: str | os.PathLike[str],
        *,
        attachment_id: AttachmentId,
        overwrite: bool = True,
    ) -> Path:
        """Stream one attachment into a file.

        The file is written with mode ``0600`` to a temporary name in the same
        directory and moved into place after the last byte, so a failed
        download leaves an existing file as it was. A symlink at ``path`` is
        refused.

        Args:
            path: Destination file path.
            attachment_id: Attachment identifier or UUID.
            overwrite: Replace an existing regular file when ``True``.

        Returns:
            The destination path.

        Raises:
            DocumentOperationError: If the attachment does not exist, or the
                content route answers another error status (the typed subclass
                for that status is raised).
            ResponseTooLargeError: If the body passes ``max_response_bytes``.
            NetworkError: If the transfer fails before it completes, including
                ``ServiceUnreachableError`` and ``TLSError``.
            FileNotFoundError: If the parent directory of ``path`` does not
                exist. It is not created, and ``~`` is not expanded.
            FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
            OSError: If ``path`` is a symlink or cannot be written.
        """
        target = Path(path)
        # The same 0600 temporary file and atomic placement as
        # every other export. The destination changes after the last byte.
        writer = PrivateFileWriter(target, overwrite=overwrite)
        try:
            for chunk in self._runtime.iter_attachment_bytes(attachment_id=attachment_id):
                writer.write(chunk)
        except BaseException:
            writer.abort()
            raise
        writer.commit()
        return target

    async def download_to_async(
        self,
        path: str | os.PathLike[str],
        *,
        attachment_id: AttachmentId,
        overwrite: bool = True,
    ) -> Path:
        """Asynchronously stream one attachment into a file.

        Same file guarantees as ``download_to``. File writes run in a worker
        thread.

        Args:
            path: Destination file path.
            attachment_id: Attachment identifier or UUID.
            overwrite: Replace an existing regular file when ``True``.

        Returns:
            The destination path.

        Raises:
            DocumentOperationError: If the attachment does not exist, or the
                content route answers another error status (the typed subclass
                for that status is raised).
            ResponseTooLargeError: If the body passes ``max_response_bytes``.
            NetworkError: If the transfer fails before it completes, including
                ``ServiceUnreachableError`` and ``TLSError``.
            FileNotFoundError: If the parent directory of ``path`` does not
                exist. It is not created, and ``~`` is not expanded.
            FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
            OSError: If ``path`` is a symlink or cannot be written.
        """
        # live-waiver: download_to_async -- same GET and writer as download_to, which is live
        import asyncio

        target = Path(path)
        # The HTTP read is native async. Only the disk work goes to a thread,
        # so a slow fsync does not stall the event loop.
        # A cancellation landed while a worker thread was still creating
        # the temporary file, writing to it or placing it. The thread kept going
        # after the caller saw CancelledError: an empty temporary file was left
        # behind, or abort() closed the handle under a running write. Each disk
        # step now runs as a shielded task, and on any failure the step in
        # flight finishes before cleanup.
        writer: PrivateFileWriter | None = None
        step: asyncio.Future[Any] | None = None
        try:
            step = asyncio.ensure_future(
                asyncio.to_thread(PrivateFileWriter, target, overwrite=overwrite)
            )
            active = cast(PrivateFileWriter, await asyncio.shield(step))
            writer = active
            async for chunk in self._runtime.iter_attachment_bytes_async(
                attachment_id=attachment_id
            ):
                step = asyncio.ensure_future(asyncio.to_thread(active.write, chunk))
                await asyncio.shield(step)
            step = asyncio.ensure_future(asyncio.to_thread(active.commit))
            await asyncio.shield(step)
        except BaseException:
            if step is not None:
                await _settle(step)
                if writer is None and not step.cancelled() and step.exception() is None:
                    writer = cast(PrivateFileWriter, step.result())
            if writer is not None:
                writer.abort()
            raise
        return target

    def upload(
        self,
        *,
        file: bytes | bytearray | str | builtins.object,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentRecord:
        """Upload a new attachment to the current document.

        Args:
            file: Attachment contents as bytes, file path, or file-like object.
            name: Optional display name. When omitted, the SDK infers it when possible.
            content_type: Optional MIME type override.
            category: Optional file category of the document's entity type.
                Without one, or with ``"Attachment"``, the file is stored as
                category ``Attachment``. Any other category is kept, and the
                upload fails if the service stores another one.
            description: Optional attachment description.
            upload_folder_path: Optional managed-folder path used for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created attachment as an :class:`AttachmentRecord` wrapper.

        Raises:
            DocumentOperationError: If the service refused the upload or the
                category, or stored the file under a category other than
                ``category``. In the last case the file stays attached and the
                error's ``raw`` holds what the service stored.
            DocumentNotFoundError: If the document no longer exists.

        Note:
            A path or a file object is streamed in 256 KiB chunks, so memory
            use does not grow with the file; ``bytes`` are sent as they are. A
            file object is sent from its current position. The upload is a
            ``POST``, which the default ``retry_methods`` leave out, so a
            failure mid-body is raised and the body is not resent.
        """
        return AttachmentRecord(
            self._runtime.upload_attachment(
                file=cast(Any, file),
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        )

    async def upload_async(
        self,
        *,
        file: bytes | bytearray | str | builtins.object,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentRecord:
        """Asynchronously upload a new attachment to the current document.

        Args:
            file: Attachment contents as bytes, file path, or file-like object.
            name: Optional display name. When omitted, the SDK infers it when possible.
            content_type: Optional MIME type override.
            category: Optional file category of the document's entity type.
                Without one, or with ``"Attachment"``, the file is stored as
                category ``Attachment``. Any other category is kept, and the
                upload fails if the service stores another one.
            description: Optional attachment description.
            upload_folder_path: Optional managed-folder path used for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created attachment as an :class:`AttachmentRecord` wrapper.

        Raises:
            DocumentOperationError: If the service refused the upload or the
                category, or stored the file under a category other than
                ``category``. In the last case the file stays attached and the
                error's ``raw`` holds what the service stored.
            DocumentNotFoundError: If the document no longer exists.

        Note:
            A path or a file object is streamed in 256 KiB chunks, so memory
            use does not grow with the file; ``bytes`` are sent as they are. A
            file object is sent from its current position. The upload is a
            ``POST``, which the default ``retry_methods`` leave out, so a
            failure mid-body is raised and the body is not resent.

            Each chunk of a path or file object is read on the event loop.
            When the task is cancelled after the file is stored but before it
            is attached, the stored file is deleted, and that delete finishes
            even if the caller is cancelled again.
        """
        return AttachmentRecord(
            await self._runtime.upload_attachment_async(
                file=cast(Any, file),
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        )

    def delete(self, *, attachment_id: AttachmentId) -> None:
        """Delete one attachment from the current document.

        Args:
            attachment_id: Attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no attachment with that id is attached.
            DocumentConflictError: If the attachment changed since its ETag was
                read (412). The delete is not resent without ``If-Match``;
                refresh the document and retry.
            DocumentOperationError: If the Data Hub refuses the delete, or the
                attachment is still listed after it.
        """
        self._runtime.delete_attachment(attachment_id=attachment_id)

    async def delete_async(self, *, attachment_id: AttachmentId) -> None:
        """Asynchronously delete one attachment from the current document.

        Args:
            attachment_id: Attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no attachment with that id is attached.
            DocumentConflictError: If the attachment changed since its ETag was
                read (412). The delete is not resent without ``If-Match``;
                refresh the document and retry.
            DocumentOperationError: If the Data Hub refuses the delete, or the
                attachment is still listed after it.
        """
        await self._runtime.delete_attachment_async(attachment_id=attachment_id)


class ImagesManager:
    """Bound helper for image/file-image operations on one document.

    Args:
        runtime: Document runtime bound to the current document snapshot.
    """

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the images manager to a document runtime.

        Args:
            runtime: Document runtime bound to the current document snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "ImagesManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .list(), .get(...), .download(...), .upload(...), or .delete(...))"
        )

    def list(self) -> builtins.list[AttachmentRecord]:
        """List the images on the current document, whatever their category.

        Returns:
            One record per file whose content type is an image: images filed
            under an image category and image files stored as attachments.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        return [AttachmentRecord(item) for item in self._runtime.list_images()]

    async def list_async(self) -> builtins.list[AttachmentRecord]:
        """Asynchronously list the images on the current document, whatever their category.

        Returns:
            One record per file whose content type is an image: images filed
            under an image category and image files stored as attachments.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        return [AttachmentRecord(item) for item in await self._runtime.list_images_async()]

    def get(self, *, attachment_id: AttachmentId) -> AttachmentRecord | None:
        """Fetch one image attachment by id.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Returns:
            The image record, or ``None`` when no image matches.
        """
        raw = self._runtime.get_image(attachment_id=attachment_id)
        return AttachmentRecord(raw) if raw is not None else None

    async def get_async(self, *, attachment_id: AttachmentId) -> AttachmentRecord | None:
        """Asynchronously fetch one image attachment by id.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Returns:
            The image record, or ``None`` when no image matches.
        """
        raw = await self._runtime.get_image_async(attachment_id=attachment_id)
        return AttachmentRecord(raw) if raw is not None else None

    def download(self, *, attachment_id: AttachmentId) -> bytes:
        """Download one image attachment's binary content.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image with that id is attached.
            DocumentOperationError: If the Data Hub refuses the read.

        Note:
            The entire image is buffered in memory and returned as bytes. To
            stream a large image instead, pass the same id to
            ``attachments.iter_bytes`` or ``attachments.download_to``; an image
            is an attachment with an image content type.
        """
        return self._runtime.download_image(attachment_id=attachment_id)

    async def download_async(self, *, attachment_id: AttachmentId) -> bytes:
        """Asynchronously download one image attachment's binary content.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image with that id is attached.
            DocumentOperationError: If the Data Hub refuses the read.

        Note:
            The entire image is buffered in memory and returned as bytes. To
            stream a large image instead, pass the same id to
            ``attachments.iter_bytes`` or ``attachments.download_to``; an image
            is an attachment with an image content type.
        """
        return await self._runtime.download_image_async(attachment_id=attachment_id)

    def upload(
        self,
        *,
        file: bytes | bytearray | str | builtins.object,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentRecord:
        """Upload a new image attachment to the current document.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name. When omitted, the SDK infers it when possible.
            content_type: Optional MIME type override.
            category: Image category of the document's entity type, such as
                ``photo``. Optional, but VI's image gallery shows only images
                filed under an image category; without one the image is stored
                as an ordinary attachment.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path used for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created image as an :class:`AttachmentRecord` wrapper.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                service refused the upload or the category, or it stored the
                image under a category other than ``category``. In the last
                case the image stays attached.
            DocumentNotFoundError: If the document no longer exists.

        Note:
            A path or a file object is streamed in 256 KiB chunks, so memory
            use does not grow with the file; ``bytes`` are sent as they are. A
            file object is sent from its current position. The upload is a
            ``POST``, which the default ``retry_methods`` leave out, so a
            failure mid-body is raised and the body is not resent.
        """
        return AttachmentRecord(
            self._runtime.upload_image(
                file=cast(Any, file),
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        )

    async def upload_async(
        self,
        *,
        file: bytes | bytearray | str | builtins.object,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentRecord:
        """Asynchronously upload a new image attachment to the current document.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name. When omitted, the SDK infers it when possible.
            content_type: Optional MIME type override.
            category: Image category of the document's entity type, such as
                ``photo``. Optional, but VI's image gallery shows only images
                filed under an image category; without one the image is stored
                as an ordinary attachment.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path used for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created image as an :class:`AttachmentRecord` wrapper.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                service refused the upload or the category, or it stored the
                image under a category other than ``category``. In the last
                case the image stays attached.
            DocumentNotFoundError: If the document no longer exists.

        Note:
            A path or a file object is streamed in 256 KiB chunks, so memory
            use does not grow with the file; ``bytes`` are sent as they are. A
            file object is sent from its current position. The upload is a
            ``POST``, which the default ``retry_methods`` leave out, so a
            failure mid-body is raised and the body is not resent.

            Each chunk of a path or file object is read on the event loop.
            When the task is cancelled after the file is stored but before it
            is attached, the stored file is deleted, and that delete finishes
            even if the caller is cancelled again.
        """
        return AttachmentRecord(
            await self._runtime.upload_image_async(
                file=cast(Any, file),
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        )

    def delete(self, *, attachment_id: AttachmentId) -> None:
        """Delete one image attachment from the current document.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no attachment with that id is attached.
            DocumentConflictError: If the attachment changed since its ETag was
                read (412). The delete is not resent without ``If-Match``;
                refresh the document and retry.
            DocumentOperationError: If the Data Hub refuses the delete, or the
                attachment is still listed after it.
        """
        self._runtime.delete_image(attachment_id=attachment_id)

    async def delete_async(self, *, attachment_id: AttachmentId) -> None:
        """Asynchronously delete one image attachment from the current document.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no attachment with that id is attached.
            DocumentConflictError: If the attachment changed since its ETag was
                read (412). The delete is not resent without ``If-Match``;
                refresh the document and retry.
            DocumentOperationError: If the Data Hub refuses the delete, or the
                attachment is still listed after it.
        """
        await self._runtime.delete_image_async(attachment_id=attachment_id)


class ConditionsManager:
    """Bound helper for configured condition operations on one document."""

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the conditions manager to a document runtime.

        Args:
            runtime: Document runtime bound to the current document snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "ConditionsManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .list() or .evaluate(...))"
        )

    def list(self) -> builtins.list[ConfiguredConditionRecord]:
        """List configured conditions that apply to this document's type.

        Returns:
            Condition records evaluable against this document.
        """
        return cast(
            builtins.list["ConfiguredConditionRecord"],
            self._runtime.configured_conditions(),
        )

    async def list_async(self) -> builtins.list[ConfiguredConditionRecord]:
        """Asynchronously list configured conditions for this document's type.

        Returns:
            Condition records evaluable against this document.
        """
        return cast(
            builtins.list["ConfiguredConditionRecord"],
            await self._runtime.configured_conditions_async(),
        )

    def evaluate(
        self,
        *,
        condition_ids: builtins.list[str] | None = None,
    ) -> builtins.list[DocumentConditionEvaluationResult]:
        """Evaluate conditions against the current document snapshot.

        Args:
            condition_ids: Conditions to evaluate. When ``None``, evaluates
                every condition returned by :meth:`list`.

        Returns:
            One evaluation result per condition.
        """
        return cast(
            builtins.list["DocumentConditionEvaluationResult"],
            self._runtime.evaluate_configured_conditions(condition_ids=condition_ids),
        )

    async def evaluate_async(
        self,
        *,
        condition_ids: builtins.list[str] | None = None,
    ) -> builtins.list[DocumentConditionEvaluationResult]:
        """Asynchronously evaluate conditions against the current document.

        Args:
            condition_ids: Conditions to evaluate. When ``None``, evaluates
                every condition returned by :meth:`list_async`.

        Returns:
            One evaluation result per condition.
        """
        return cast(
            builtins.list["DocumentConditionEvaluationResult"],
            await self._runtime.evaluate_configured_conditions_async(condition_ids=condition_ids),
        )


class RelationshipsManager:
    """Bound helper for relationship links on one document.

    Every id-addressed method first verifies that the link touches the bound
    document, so a link id from another document cannot be read, edited, or
    removed through this manager.

    Args:
        runtime: Document runtime bound to the current document snapshot.
    """

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the relationships manager to a document runtime.

        Args:
            runtime: Document runtime bound to the current document snapshot.
        """
        self._runtime = runtime
        self._service = DocumentRelationshipsService(datahub_api=runtime.datahub_api)

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "RelationshipsManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .list(), .get(...), .create(...), .update(...), .remove(...), "
            ".versions(...), or .actions(...))"
        )

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 100,
        relationship_name: str | None = None,
    ) -> builtins.list[RelationshipLinkRecord]:
        """List relationship links connected to the current document.

        The Data Hub has no server-side paging for this listing: every link of
        the document is read on each call, and ``start`` and ``limit`` slice
        that result client-side.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of links to return.
            relationship_name: Optional relationship type name filter.

        Returns:
            :class:`RelationshipLinkRecord` wrappers. Each exposes clean
            ``X | None`` properties plus ``.raw`` for the generated model.
        """
        return [
            RelationshipLinkRecord(item)
            for item in self._runtime.list_relationships(
                start=start,
                limit=limit,
                relationship_name=relationship_name,
            )
        ]

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 100,
        relationship_name: str | None = None,
    ) -> builtins.list[RelationshipLinkRecord]:
        """Asynchronously list relationship links connected to the document.

        See :meth:`list`: every link is read and sliced client-side.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of links to return.
            relationship_name: Optional relationship type name filter.

        Returns:
            :class:`RelationshipLinkRecord` wrappers.
        """
        return [
            RelationshipLinkRecord(item)
            for item in await self._runtime.list_relationships_async(
                start=start,
                limit=limit,
                relationship_name=relationship_name,
            )
        ]

    def get(self, *, relationship_link_id: str) -> RelationshipLinkRecord | None:
        """Fetch one relationship link of the current document by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Returns:
            The link record, or ``None`` when no link has that id.

        Raises:
            DocumentOperationError: If the link exists but does not touch the
                current document.
        """
        link = self._service.get(relationship_link_id=relationship_link_id)
        if link is None:
            return None
        self._runtime._assert_link_belongs(link.raw)
        return link

    async def get_async(self, *, relationship_link_id: str) -> RelationshipLinkRecord | None:
        """Asynchronously fetch one relationship link of the current document.

        Args:
            relationship_link_id: Relationship-link identifier.

        Returns:
            The link record, or ``None`` when no link has that id.

        Raises:
            DocumentOperationError: If the link exists but does not touch the
                current document.
        """
        link = await self._service.get_async(relationship_link_id=relationship_link_id)
        if link is None:
            return None
        self._runtime._assert_link_belongs(link.raw)
        return link

    def create(
        self,
        other: object | None = None,
        *,
        body: Mapping[str, Any] | object | None = None,
        relationship: str | None = None,
        field_values: Mapping[str, Any] | None = None,
        valid_from: datetime | str | None = None,
        valid_to: datetime | str | None = None,
    ) -> RelationshipLinkRecord:
        """Create one relationship link from the current document.

        Args:
            other: Target document: a bound ``Document``, a ``(type, id)``
                tuple, or any object exposing document-like identifier
                attributes. Required unless ``body`` is given.
            body: Advanced escape hatch: a full ``RelationshipLink`` model or
                wire-shaped dict sent as-is. Mutually exclusive with the other
                arguments.
            relationship: Relationship type name or qualified name. Optional
                when exactly one type is valid between the two document types.
            field_values: Optional relationship field values keyed by name.
            valid_from: Optional validity start as a ``datetime`` or ISO-8601 string.
            valid_to: Optional validity end as a ``datetime`` or ISO-8601 string.

        Returns:
            The created relationship link.

        Raises:
            DocumentOperationError: If ``body`` is mixed with the structured
                arguments, neither ``other`` nor ``body`` is given, the
                relationship type cannot be resolved, or the document's entity
                type is a SOURCE type.
            MalformedResponseError: If the server accepted the create but its
                answer names no link; the link may exist.
        """
        if body is not None and any(
            value is not None for value in (other, relationship, field_values, valid_from, valid_to)
        ):
            raise DocumentOperationError(
                "Use either body or other/relationship/field_values/valid_from/valid_to "
                "when creating a relationship"
            )
        # The two create paths applied different rules. ``body=`` ran
        # the SOURCE-type guard but bound an echo without an id (only the
        # service path refused one), so later calls on the record addressed
        # nothing; ``other`` checked the echo but skipped the guard, so a
        # SOURCE document could create a link the SDK refuses to update or
        # remove. Both paths now apply both rules.
        if body is not None:
            return _created_link_record(self._runtime.create_relationship(body=body))
        if other is None:
            raise DocumentOperationError(
                "Relationship creation requires either body or a target document reference"
            )
        self._runtime.assert_mutable("update")
        return self._service.create(
            from_document=(self._runtime.document_type, self._runtime.document_id),
            to_document=other,
            relationship=relationship,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
        )

    async def create_async(
        self,
        other: object | None = None,
        *,
        body: Mapping[str, Any] | object | None = None,
        relationship: str | None = None,
        field_values: Mapping[str, Any] | None = None,
        valid_from: datetime | str | None = None,
        valid_to: datetime | str | None = None,
    ) -> RelationshipLinkRecord:
        """Asynchronously create one relationship link from the current document.

        Args:
            other: Target document: a bound ``Document``, a ``(type, id)``
                tuple, or any object exposing document-like identifier
                attributes. Required unless ``body`` is given.
            body: Advanced escape hatch: a full ``RelationshipLink`` model or
                wire-shaped dict sent as-is. Mutually exclusive with the other
                arguments.
            relationship: Relationship type name or qualified name.
            field_values: Optional relationship field values keyed by name.
            valid_from: Optional validity start as a ``datetime`` or ISO-8601 string.
            valid_to: Optional validity end as a ``datetime`` or ISO-8601 string.

        Returns:
            The created relationship link.

        Raises:
            DocumentOperationError: If ``body`` is mixed with the structured
                arguments, neither ``other`` nor ``body`` is given, the
                relationship type cannot be resolved, or the document's entity
                type is a SOURCE type.
            MalformedResponseError: If the server accepted the create but its
                answer names no link; the link may exist.
        """
        if body is not None and any(
            value is not None for value in (other, relationship, field_values, valid_from, valid_to)
        ):
            raise DocumentOperationError(
                "Use either body or other/relationship/field_values/valid_from/valid_to "
                "when creating a relationship"
            )
        # See ``create``; both paths apply the SOURCE-type guard and the
        # echo check.
        if body is not None:
            return _created_link_record(await self._runtime.create_relationship_async(body=body))
        if other is None:
            raise DocumentOperationError(
                "Relationship creation requires either body or a target document reference"
            )
        await self._runtime.assert_mutable_async("update")
        return await self._service.create_async(
            from_document=(self._runtime.document_type, self._runtime.document_id),
            to_document=other,
            relationship=relationship,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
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
        """Edit one relationship link of the current document.

        Delegates to ``client.documents.relationships.update`` after verifying
        that the link touches the current document and that the document type
        is writable.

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
                ``If-Match`` so a link changed since then fails with 412.

        Returns:
            The updated relationship link.

        Raises:
            DocumentOperationError: If the document type is read-only, the link
                does not touch the current document, or the arguments conflict.
            DocumentNotFoundError: If no link has that id.
            DocumentConflictError: If the link changed since it was read (412).
        """
        self._runtime.assert_mutable("update")
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.update(
            relationship_link_id=relationship_link_id,
            changes=changes,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
            body=body,
            if_match=if_match,
        )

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
        """Asynchronously edit one relationship link of the current document.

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
                ``If-Match`` so a link changed since then fails with 412.

        Returns:
            The updated relationship link.

        Raises:
            DocumentOperationError: If the document type is read-only, the link
                does not touch the current document, or the arguments conflict.
            DocumentNotFoundError: If no link has that id.
            DocumentConflictError: If the link changed since it was read (412).
        """
        await self._runtime.assert_mutable_async("update")
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.update_async(
            relationship_link_id=relationship_link_id,
            changes=changes,
            field_values=field_values,
            valid_from=valid_from,
            valid_to=valid_to,
            body=body,
            if_match=if_match,
        )

    def remove(self, *, relationship_link_id: str) -> None:
        """Remove one relationship link by id.

        Removing a relationship link detaches the association between two
        documents; the documents themselves are left intact.

        Args:
            relationship_link_id: Relationship-link identifier.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        self._runtime.delete_relationship(relationship_link_id=relationship_link_id)

    async def remove_async(self, *, relationship_link_id: str) -> None:
        """Asynchronously remove one relationship link by id.

        Args:
            relationship_link_id: Relationship-link identifier.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        await self._runtime.delete_relationship_async(relationship_link_id=relationship_link_id)

    def versions(
        self, *, relationship_link_id: str, start: int = 0, limit: int = 40
    ) -> builtins.list[VersionSummaryRecord]:
        """List one page of a link's version history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Version summaries, newest first.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.versions(
            relationship_link_id=relationship_link_id, start=start, limit=limit
        )

    async def versions_async(
        self, *, relationship_link_id: str, start: int = 0, limit: int = 40
    ) -> builtins.list[VersionSummaryRecord]:
        """Asynchronously list one page of a link's version history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Version summaries, newest first.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.versions_async(
            relationship_link_id=relationship_link_id, start=start, limit=limit
        )

    def versions_all(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 40,
        max_items: int | None = None,
    ) -> builtins.list[VersionSummaryRecord]:
        """List a link's whole version history, paging until exhausted.

        Args:
            relationship_link_id: Relationship-link identifier.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of versions returned.

        Returns:
            Every version summary, newest first.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0, or
                the link does not exist or does not touch the current document.
        """
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.versions_all(
            relationship_link_id=relationship_link_id, batch_size=batch_size, max_items=max_items
        )

    async def versions_all_async(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 40,
        max_items: int | None = None,
    ) -> builtins.list[VersionSummaryRecord]:
        """Asynchronously list a link's whole version history.

        Args:
            relationship_link_id: Relationship-link identifier.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of versions returned.

        Returns:
            Every version summary, newest first.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0, or
                the link does not exist or does not touch the current document.
        """
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.versions_all_async(
            relationship_link_id=relationship_link_id, batch_size=batch_size, max_items=max_items
        )

    def version(
        self, *, relationship_link_id: str, version: str | int, changed_only: bool = False
    ) -> VersionRecord | None:
        """Fetch one historical version of a link with its field values.

        Args:
            relationship_link_id: Relationship-link identifier.
            version: Version identifier as reported by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The version, or ``None`` when that version does not exist.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.version(
            relationship_link_id=relationship_link_id, version=version, changed_only=changed_only
        )

    async def version_async(
        self, *, relationship_link_id: str, version: str | int, changed_only: bool = False
    ) -> VersionRecord | None:
        """Asynchronously fetch one historical version of a link.

        Args:
            relationship_link_id: Relationship-link identifier.
            version: Version identifier as reported by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The version, or ``None`` when that version does not exist.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.version_async(
            relationship_link_id=relationship_link_id, version=version, changed_only=changed_only
        )

    def actions(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
        """List one page of a link's action history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Action summaries.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value,
                or the link does not exist or does not touch the current document.
        """
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.actions(
            relationship_link_id=relationship_link_id,
            start=start,
            limit=limit,
            action_type=action_type,
            sort_by=sort_by,
        )

    async def actions_async(
        self,
        *,
        relationship_link_id: str,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
        """Asynchronously list one page of a link's action history.

        Args:
            relationship_link_id: Relationship-link identifier.
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Action summaries.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value,
                or the link does not exist or does not touch the current document.
        """
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.actions_async(
            relationship_link_id=relationship_link_id,
            start=start,
            limit=limit,
            action_type=action_type,
            sort_by=sort_by,
        )

    def actions_all(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 50,
        max_items: int | None = None,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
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
                ``action_type`` holds an unknown value, or the link does not
                exist or does not touch the current document.
        """
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.actions_all(
            relationship_link_id=relationship_link_id,
            batch_size=batch_size,
            max_items=max_items,
            action_type=action_type,
            sort_by=sort_by,
        )

    async def actions_all_async(
        self,
        *,
        relationship_link_id: str,
        batch_size: int = 50,
        max_items: int | None = None,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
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
                ``action_type`` holds an unknown value, or the link does not
                exist or does not touch the current document.
        """
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.actions_all_async(
            relationship_link_id=relationship_link_id,
            batch_size=batch_size,
            max_items=max_items,
            action_type=action_type,
            sort_by=sort_by,
        )

    def action(self, *, relationship_link_id: str, action_id: str) -> ActionRecord | None:
        """Fetch one action-history entry of a link with its detail blocks.

        Args:
            relationship_link_id: Relationship-link identifier.
            action_id: Action identifier as reported by :meth:`actions`.

        Returns:
            The action, or ``None`` when that action does not exist.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        self._runtime.get_owned_relationship(relationship_link_id=relationship_link_id)
        return self._service.action(relationship_link_id=relationship_link_id, action_id=action_id)

    async def action_async(
        self, *, relationship_link_id: str, action_id: str
    ) -> ActionRecord | None:
        """Asynchronously fetch one action-history entry of a link.

        Args:
            relationship_link_id: Relationship-link identifier.
            action_id: Action identifier as reported by :meth:`actions`.

        Returns:
            The action, or ``None`` when that action does not exist.

        Raises:
            DocumentNotFoundError: If the link does not exist.
            DocumentOperationError: If the link does not touch the current document.
        """
        await self._runtime.get_owned_relationship_async(relationship_link_id=relationship_link_id)
        return await self._service.action_async(
            relationship_link_id=relationship_link_id, action_id=action_id
        )


class HistoryManager:
    """Bound helper for a document's version, action, and field history.

    Versions (``versions``/``version``) are the Data Hub's snapshots of the
    document's field values; actions (``actions``/``action``) are the audit
    trail of who did what to it. Both are the Data Hub document trail. For an
    alert, the alert service's own audit trail lives on ``alert.audit``.

    Args:
        runtime: Document runtime bound to the current document snapshot.
    """

    def __init__(self, runtime: DocumentRuntime) -> None:
        """Bind the history manager to a document runtime.

        Args:
            runtime: Document runtime bound to the current document snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound document and entry points."""
        return (
            "HistoryManager("
            f"document_type={self._runtime.document_type!r}, "
            f"document_id={self._runtime.document_id!r}, "
            "call .versions(), .version(...), .actions(), .action(...), or .field(...))"
        )

    def versions(
        self, *, start: int = 0, limit: int = 40, sort_by: str | None = None
    ) -> builtins.list[VersionSummaryRecord]:
        """List one page of the document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.
            sort_by: Optional ``<field>:ascending|descending`` sort; the
                server default (newest first) applies when omitted.

        Returns:
            Version summaries; empty when the document has no version history.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return self._versions_page(start=start, limit=limit, sort_by=sort_by).items

    def _versions_page(
        self, *, start: int = 0, limit: int = 40, sort_by: str | None = None
    ) -> Page[VersionSummaryRecord]:
        """Fetch one page of versions, keeping the Data Hub's reported count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            One page of version summaries with the server's total.
        """
        # The exhaustive walk was fed a bare list, so a page the Data Hub
        # clamped short of the requested limit ended the history early.
        return self._runtime.list_versions(start=start, limit=limit, sort_by=sort_by).map(
            VersionSummaryRecord
        )

    async def versions_async(
        self, *, start: int = 0, limit: int = 40, sort_by: str | None = None
    ) -> builtins.list[VersionSummaryRecord]:
        """Asynchronously list one page of the document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Version summaries; empty when the document has no version history.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return (await self._versions_page_async(start=start, limit=limit, sort_by=sort_by)).items

    async def _versions_page_async(
        self, *, start: int = 0, limit: int = 40, sort_by: str | None = None
    ) -> Page[VersionSummaryRecord]:
        """Async variant of :meth:`_versions_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            One page of version summaries with the server's total.
        """
        page = await self._runtime.list_versions_async(start=start, limit=limit, sort_by=sort_by)
        return page.map(VersionSummaryRecord)

    def versions_all(
        self,
        *,
        batch_size: int = 40,
        max_items: int | None = None,
        sort_by: str | None = None,
    ) -> builtins.list[VersionSummaryRecord]:
        """List the document's whole version history, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of versions returned.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Every version summary.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a page.
        """
        _require_batch_size(batch_size)
        return list(
            paginate(
                lambda start, limit: self._versions_page(start=start, limit=limit, sort_by=sort_by),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.version,
                label="document versions",
            )
        )

    async def versions_all_async(
        self,
        *,
        batch_size: int = 40,
        max_items: int | None = None,
        sort_by: str | None = None,
    ) -> builtins.list[VersionSummaryRecord]:
        """Asynchronously list the document's whole version history.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of versions returned.
            sort_by: Optional ``<field>:ascending|descending`` sort.

        Returns:
            Every version summary.

        Raises:
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a page.
        """
        _require_batch_size(batch_size)

        async def _page(start: int, limit: int) -> Page[VersionSummaryRecord]:
            return await self._versions_page_async(start=start, limit=limit, sort_by=sort_by)

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.version,
                label="document versions",
            )
        ]

    def version(self, *, version: str | int, changed_only: bool = False) -> VersionRecord | None:
        """Fetch one historical version of the document with its field values.

        Args:
            version: Version identifier as reported by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The version, or ``None`` when it does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = self._runtime.get_version(version=str(version), changed_only=changed_only)
        return VersionRecord(raw) if raw is not None else None

    async def version_async(
        self, *, version: str | int, changed_only: bool = False
    ) -> VersionRecord | None:
        """Asynchronously fetch one historical version of the document.

        Args:
            version: Version identifier as reported by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The version, or ``None`` when it does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = await self._runtime.get_version_async(version=str(version), changed_only=changed_only)
        return VersionRecord(raw) if raw is not None else None

    def version_items(
        self, *, version: str | int, start: int = 0, limit: int = 40
    ) -> builtins.list[HistoryInfoRecord]:
        """List the additional history entries recorded for one version.

        These describe related items (insights, workspaces, files) that changed
        as part of the version rather than document fields.

        Args:
            version: Version identifier as reported by :meth:`versions`.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.

        Returns:
            History entries; empty when the version has none.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return [
            HistoryInfoRecord(item)
            for item in self._runtime.list_version_history_info(
                version=str(version), start=start, limit=limit
            )
        ]

    async def version_items_async(
        self, *, version: str | int, start: int = 0, limit: int = 40
    ) -> builtins.list[HistoryInfoRecord]:
        """Asynchronously list the additional history entries for one version.

        Args:
            version: Version identifier as reported by :meth:`versions`.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.

        Returns:
            History entries; empty when the version has none.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return [
            HistoryInfoRecord(item)
            for item in await self._runtime.list_version_history_info_async(
                version=str(version), start=start, limit=limit
            )
        ]

    def actions(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
        """List one page of the document's action history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Action summaries; empty when the document has no action history.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value or
                the Data Hub rejects the read.
        """
        return self._actions_page(
            start=start, limit=limit, action_type=action_type, sort_by=sort_by
        ).items

    def _actions_page(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> Page[ActionSummaryRecord]:
        """Fetch one page of actions, keeping the Data Hub's reported count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            One page of action summaries with the server's total.
        """
        # See _versions_page.
        return self._runtime.list_actions(
            start=start,
            limit=limit,
            sort_by=sort_by,
            action_type=_action_type_query(action_type),
        ).map(ActionSummaryRecord)

    async def actions_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
        """Asynchronously list one page of the document's action history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            Action summaries; empty when the document has no action history.

        Raises:
            DocumentOperationError: If ``action_type`` holds an unknown value or
                the Data Hub rejects the read.
        """
        return (
            await self._actions_page_async(
                start=start, limit=limit, action_type=action_type, sort_by=sort_by
            )
        ).items

    async def _actions_page_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> Page[ActionSummaryRecord]:
        """Async variant of :meth:`_actions_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: One or more ``sasvi.types.ActionType`` values to keep.
            sort_by: ``<field>:ascending|descending`` sort expression.

        Returns:
            One page of action summaries with the server's total.
        """
        page = await self._runtime.list_actions_async(
            start=start,
            limit=limit,
            sort_by=sort_by,
            action_type=_action_type_query(action_type),
        )
        return page.map(ActionSummaryRecord)

    def actions_all(
        self,
        *,
        batch_size: int = 50,
        max_items: int | None = None,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
        """List the document's whole action history, paging until exhausted.

        Args:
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
                    start=start, limit=limit, action_type=action_type, sort_by=sort_by
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.action_id,
                label="document actions",
            )
        )

    async def actions_all_async(
        self,
        *,
        batch_size: int = 50,
        max_items: int | None = None,
        action_type: ActionType | Sequence[ActionType] | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[ActionSummaryRecord]:
        """Asynchronously list the document's whole action history.

        Args:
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
                start=start, limit=limit, action_type=action_type, sort_by=sort_by
            )

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda item: item.action_id,
                label="document actions",
            )
        ]

    def action(self, *, action_id: str, table_limit: int = 10) -> ActionRecord | None:
        """Fetch one action-history entry with its detail blocks.

        Args:
            action_id: Action identifier as reported by :meth:`actions`.
            table_limit: Maximum rows per detail table.

        Returns:
            The action, or ``None`` when it does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = self._runtime.get_action(action_id=action_id, table_limit=table_limit)
        return ActionRecord(raw) if raw is not None else None

    async def action_async(self, *, action_id: str, table_limit: int = 10) -> ActionRecord | None:
        """Asynchronously fetch one action-history entry with its detail blocks.

        Args:
            action_id: Action identifier as reported by :meth:`actions`.
            table_limit: Maximum rows per detail table.

        Returns:
            The action, or ``None`` when it does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = await self._runtime.get_action_async(action_id=action_id, table_limit=table_limit)
        return ActionRecord(raw) if raw is not None else None

    def field(self, field_name: str, *, version: int) -> FieldHistoryRecord | None:
        """Return one field value from a specific historical version.

        Args:
            field_name: VI field name to inspect.
            version: Historical version number.

        Returns:
            The field's historical value, or ``None`` when the version or
            field does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = self._runtime.field_history(field_name=field_name, version=version)
        return FieldHistoryRecord(raw, version=version) if raw is not None else None

    async def field_async(self, field_name: str, *, version: int) -> FieldHistoryRecord | None:
        """Asynchronously return one field value from a specific historical version.

        Args:
            field_name: VI field name to inspect.
            version: Historical version number.

        Returns:
            The field's historical value, or ``None`` when the version or
            field does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = await self._runtime.field_history_async(field_name=field_name, version=version)
        return FieldHistoryRecord(raw, version=version) if raw is not None else None


class ChildHistoryManager:
    """Bound helper for version and field history on one child document.

    The Data Hub exposes child versions per parent version, so ``versions``
    walks the parent's history and keeps the entries for this child. There is
    no ``actions()`` here: the spec declares no child action-history
    operation.

    Args:
        runtime: Child-document runtime bound to the current child snapshot.
    """

    def __init__(self, runtime: ChildDocumentRuntime) -> None:
        """Bind the child-history manager to a child-document runtime.

        Args:
            runtime: Child-document runtime bound to the current child snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound child document."""
        return (
            "ChildHistoryManager("
            f"parent_type={self._runtime.parent_type!r}, "
            f"parent_id={self._runtime.parent_id!r}, "
            f"child_type={self._runtime.child_type!r}, "
            f"child_id={self._runtime.child_id!r}, "
            "call .versions(), .version(...), .version_items(...), or .field(...))"
        )

    def versions(
        self, *, start: int = 0, limit: int = 40
    ) -> builtins.list[ChildVersionSummaryRecord]:
        """List one page of the child document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Child version summaries.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If the Data Hub rejects a read.
        """
        return [
            ChildVersionSummaryRecord(item)
            for item in self._runtime.list_versions(start=start, limit=limit)
        ]

    async def versions_async(
        self, *, start: int = 0, limit: int = 40
    ) -> builtins.list[ChildVersionSummaryRecord]:
        """Asynchronously list one page of the child document's version history.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of versions to return.

        Returns:
            Child version summaries.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If the Data Hub rejects a read.
        """
        return [
            ChildVersionSummaryRecord(item)
            for item in await self._runtime.list_versions_async(start=start, limit=limit)
        ]

    def versions_all(
        self, *, batch_size: int = 40, max_items: int | None = None
    ) -> builtins.list[ChildVersionSummaryRecord]:
        """List the child document's whole version history.

        Args:
            batch_size: Accepted for signature parity with
                ``HistoryManager.versions_all`` and validated (must be greater
                than 0), but otherwise unused: the child history comes from one
                read of the parent's whole version list.
            max_items: Optional ceiling on the number of versions returned.

        Returns:
            Every child version summary.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a read.
        """
        _require_batch_size(batch_size)
        # This walked `paginate` over a runtime that rebuilds the whole
        # child history to answer any one page, so an exhaustive read collected
        # it once per page. The runtime already has every version after one
        # call; take it and apply the caller's ceiling.
        versions = self._runtime.list_all_versions()
        if max_items is not None:
            versions = versions[:max_items]
        return [ChildVersionSummaryRecord(item) for item in versions]

    async def versions_all_async(
        self, *, batch_size: int = 40, max_items: int | None = None
    ) -> builtins.list[ChildVersionSummaryRecord]:
        """Asynchronously list the child document's whole version history.

        Args:
            batch_size: Accepted for signature parity with
                ``HistoryManager.versions_all`` and validated (must be greater
                than 0), but otherwise unused: the child history comes from one
                read of the parent's whole version list.
            max_items: Optional ceiling on the number of versions returned.

        Returns:
            Every child version summary.

        Raises:
            DocumentNotFoundError: If the parent document does not exist.
            DocumentOperationError: If ``batch_size`` is not greater than 0 or
                the Data Hub rejects a read.
        """
        _require_batch_size(batch_size)
        # Async parity for the single collection.
        versions = await self._runtime.list_all_versions_async()
        if max_items is not None:
            versions = versions[:max_items]
        return [ChildVersionSummaryRecord(item) for item in versions]

    def version(
        self, *, version: str | int, changed_only: bool = False
    ) -> ChildVersionRecord | None:
        """Fetch the child document as it was under one parent version.

        Args:
            version: The parent document's version identifier. Take it from
                the ``parent_version`` of an entry returned by :meth:`versions`.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The child version, or ``None`` when the child did not exist under
            that parent version.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = self._runtime.get_version(version=str(version), changed_only=changed_only)
        return ChildVersionRecord(raw) if raw is not None else None

    async def version_async(
        self, *, version: str | int, changed_only: bool = False
    ) -> ChildVersionRecord | None:
        """Asynchronously fetch the child document under one parent version.

        Args:
            version: The parent document's version identifier.
            changed_only: Whether to return only the fields that changed.

        Returns:
            The child version, or ``None`` when the child did not exist under
            that parent version.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = await self._runtime.get_version_async(version=str(version), changed_only=changed_only)
        return ChildVersionRecord(raw) if raw is not None else None

    def version_items(
        self, *, version: str | int, start: int = 0, limit: int = 40
    ) -> builtins.list[HistoryInfoRecord]:
        """List the additional history entries for the child under one parent version.

        Args:
            version: The parent document's version identifier.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.

        Returns:
            History entries; empty when there are none.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return [
            HistoryInfoRecord(item)
            for item in self._runtime.list_version_history_info(
                version=str(version), start=start, limit=limit
            )
        ]

    async def version_items_async(
        self, *, version: str | int, start: int = 0, limit: int = 40
    ) -> builtins.list[HistoryInfoRecord]:
        """Asynchronously list the additional history entries for one parent version.

        Args:
            version: The parent document's version identifier.
            start: Zero-based page offset.
            limit: Maximum number of entries to return.

        Returns:
            History entries; empty when there are none.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        return [
            HistoryInfoRecord(item)
            for item in await self._runtime.list_version_history_info_async(
                version=str(version), start=start, limit=limit
            )
        ]

    def field(self, field_name: str, *, version: int) -> FieldHistoryRecord | None:
        """Return one child field value from a specific historical version.

        Args:
            field_name: Child field name to inspect.
            version: Historical version number.

        Returns:
            The field's historical value, or ``None`` when the version or
            field does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = self._runtime.field_history(field_name=field_name, version=version)
        return FieldHistoryRecord(raw, version=version) if raw is not None else None

    async def field_async(self, field_name: str, *, version: int) -> FieldHistoryRecord | None:
        """Asynchronously return one child field value from a historical version.

        Args:
            field_name: Child field name to inspect.
            version: Historical version number.

        Returns:
            The field's historical value, or ``None`` when the version or
            field does not exist.

        Raises:
            DocumentOperationError: If the Data Hub rejects the read.
        """
        raw = await self._runtime.field_history_async(field_name=field_name, version=version)
        return FieldHistoryRecord(raw, version=version) if raw is not None else None


class ChildImagesManager:
    """Bound helper for images on one child document.

    Args:
        runtime: Child-document runtime bound to the current child snapshot.
    """

    def __init__(self, runtime: ChildDocumentRuntime) -> None:
        """Bind the child-images manager to a child-document runtime.

        Args:
            runtime: Child-document runtime bound to the current child snapshot.
        """
        self._runtime = runtime

    def __repr__(self) -> str:
        """Return a representation naming the bound child document."""
        return (
            "ChildImagesManager("
            f"parent_type={self._runtime.parent_type!r}, "
            f"parent_id={self._runtime.parent_id!r}, "
            f"child_type={self._runtime.child_type!r}, "
            f"child_id={self._runtime.child_id!r}, "
            "call .list(), .get(...), .download(...), .upload(...), or .delete(...))"
        )

    def list(self) -> builtins.list[AttachmentRecord]:
        """List the images on the current child document, whatever their category.

        Returns:
            One record per file of the child whose content type is an image.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        return [AttachmentRecord(item) for item in self._runtime.list_images()]

    async def list_async(self) -> builtins.list[AttachmentRecord]:
        """Asynchronously list the images on the current child document.

        Returns:
            One record per file of the child whose content type is an image.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        return [AttachmentRecord(item) for item in await self._runtime.list_images_async()]

    def get(self, *, attachment_id: AttachmentId) -> AttachmentRecord | None:
        """Fetch one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            The image record, or ``None`` when no image matches.
        """
        raw = self._runtime.get_image(attachment_id=attachment_id)
        return AttachmentRecord(raw) if raw is not None else None

    async def get_async(self, *, attachment_id: AttachmentId) -> AttachmentRecord | None:
        """Asynchronously fetch one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            The image record, or ``None`` when no image matches.
        """
        raw = await self._runtime.get_image_async(attachment_id=attachment_id)
        return AttachmentRecord(raw) if raw is not None else None

    def download(self, *, attachment_id: AttachmentId) -> bytes:
        """Download one child image attachment's binary content.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image with that id is attached to the child.
            DocumentOperationError: If the Data Hub refuses the read.

        Note:
            The entire image is buffered in memory and returned as bytes; a
            child image has no streaming read.
        """
        return self._runtime.download_image(attachment_id=attachment_id)

    async def download_async(self, *, attachment_id: AttachmentId) -> bytes:
        """Asynchronously download one child image attachment's binary content.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image with that id is attached to the child.
            DocumentOperationError: If the Data Hub refuses the read.

        Note:
            The entire image is buffered in memory and returned as bytes; a
            child image has no streaming read.
        """
        return await self._runtime.download_image_async(attachment_id=attachment_id)

    def upload(
        self,
        *,
        file: bytes | bytearray | str | builtins.object,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentRecord:
        """Upload a new image attachment to the current child document.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name. When omitted, the SDK infers it when possible.
            content_type: Optional MIME type override.
            category: Image category of the child's entity type, such as
                ``photo``. The service refuses an unknown category.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path used for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created image as an :class:`AttachmentRecord` wrapper.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                service refused the upload or the category, or it stored the
                image under a category other than ``category``. In the last
                case the image stays attached.
            DocumentNotFoundError: If the parent or the child no longer exists.

        Note:
            A path or a file object is streamed in 256 KiB chunks, so memory
            use does not grow with the file; ``bytes`` are sent as they are. A
            file object is sent from its current position. The upload is a
            ``POST``, which the default ``retry_methods`` leave out, so a
            failure mid-body is raised and the body is not resent.
        """
        return AttachmentRecord(
            self._runtime.upload_image(
                file=cast(Any, file),
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        )

    async def upload_async(
        self,
        *,
        file: bytes | bytearray | str | builtins.object,
        name: str | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        upload_folder_path: str | None = None,
        upload_folder_uri: str | None = None,
    ) -> AttachmentRecord:
        """Asynchronously upload a new image attachment to the current child document.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name. When omitted, the SDK infers it when possible.
            content_type: Optional MIME type override.
            category: Image category of the child's entity type, such as
                ``photo``. The service refuses an unknown category.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path used for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created image as an :class:`AttachmentRecord` wrapper.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                service refused the upload or the category, or it stored the
                image under a category other than ``category``. In the last
                case the image stays attached.
            DocumentNotFoundError: If the parent or the child no longer exists.
            DocumentConflictError: If the parent changed while the image was
                being attached.

        Note:
            A path or a file object is streamed in 256 KiB chunks, each read on
            the event loop; ``bytes`` are sent as they are. The upload is a
            ``POST``, which the default ``retry_methods`` leave out, so a
            failure mid-body is raised and the body is not resent. The image is
            attached by a locked write of the parent, as in :meth:`upload`.
            When the task is cancelled before the attach, the stored file is
            deleted, and that delete finishes even if the caller is cancelled
            again.
        """
        return AttachmentRecord(
            await self._runtime.upload_image_async(
                file=cast(Any, file),
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        )

    def delete(self, *, attachment_id: AttachmentId) -> None:
        """Delete one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no image with that id is attached to the child.
            DocumentConflictError: If the image changed since its version was
                read (412). The delete is not resent without ``If-Match``;
                refresh the child and retry.
            DocumentOperationError: If the Data Hub refuses the delete, or the
                image is still listed after it.
        """
        self._runtime.delete_image(attachment_id=attachment_id)

    async def delete_async(self, *, attachment_id: AttachmentId) -> None:
        """Asynchronously delete one child image attachment by id.

        Args:
            attachment_id: Child image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no image with that id is attached to the child.
            DocumentConflictError: If the image changed since its version was
                read (412). The delete is not resent without ``If-Match``;
                refresh the child and retry.
            DocumentOperationError: If the Data Hub refuses the delete, or the
                image is still listed after it.
        """
        await self._runtime.delete_image_async(attachment_id=attachment_id)


async def _settle(step: Any) -> None:
    """Wait for a worker-thread step to finish, even while being cancelled.

    Args:
        step: The future of a disk step running in a worker thread.
    """
    import asyncio

    while not step.done():
        try:
            await asyncio.wait({step})
        except asyncio.CancelledError:
            # The caller's exception is re-raised once the step has finished.
            continue

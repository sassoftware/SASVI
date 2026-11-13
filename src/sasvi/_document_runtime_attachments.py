# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Attachments and images of a bound top-level document.

Lists, reads, streams, uploads and deletes the files associated with one
document, whatever their category. The transport accessors the raw-HTTP routes
need (the ETag probe, the streamed download and the two-route delete) live here
too, because nothing else on the document sends requests outside the
generated bindings. Stateless file helpers are in ``_document_runtime_files``.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from functools import partial
from typing import TYPE_CHECKING, Any, BinaryIO, cast
from urllib.parse import quote, urlsplit

import httpx2

from ._document_runtime_base import AttachmentId
from ._document_runtime_files import (
    _ATTACHMENT_CATEGORY,
    _FILE_PAGE_SIZE,
    _attachment_files,
    _attachment_id_value,
    _attachment_or_none,
    _build_attachment_file,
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
from ._document_runtime_metadata import DocumentRuntimeError, _missing_error
from ._document_runtime_state import DocumentRuntimeState
from ._errors_build import http_status_error as _http_status_error
from ._generated.datahub import errors as _datahub_errors
from ._generated.datahub.models.file import File as AttachmentFile
from ._generated.datahub.types import UNSET
from ._generated.files.models.file_resource import FileResource
from ._generated_reply import generated_reply, generated_reply_async
from ._service_utils import Page, collection_items, paginate, paginate_async, server_count
from ._streaming import checked_stream, checked_stream_async, response_cap
from .api import FilesAPI, FoldersAPI
from .api._namespace import _LazyOp
from .errors import DocumentConflictError, ensure_datahub_success

if TYPE_CHECKING:
    from ._generated.datahub.api.attachments import (
        delete_document_attachments as _delete_attachment_op,
    )
    from ._generated.datahub.api.files import delete_file as _delete_file_op
    from ._generated.datahub.api.files import get_file_associated_with_object as _get_file_op
    from ._generated.datahub.api.files import headers_for_file_association as _file_headers_op
else:
    # Imported on first use, so building a client loads none of them.
    _delete_attachment_op = _LazyOp(
        "sasvi._generated.datahub.api.attachments.delete_document_attachments"
    )
    _delete_file_op = _LazyOp("sasvi._generated.datahub.api.files.delete_file")
    _get_file_op = _LazyOp("sasvi._generated.datahub.api.files.get_file_associated_with_object")
    _file_headers_op = _LazyOp("sasvi._generated.datahub.api.files.headers_for_file_association")

logger = logging.getLogger(__name__)


class DocumentAttachmentOperations(DocumentRuntimeState):
    """Attachment and image operations of a bound top-level document."""

    def list_attachments(self) -> list[AttachmentFile]:
        """List attachment metadata for the current document."""
        result = ensure_datahub_success(
            self.datahub_api.get_document_attachments(
                entity_type_name=self.document_type,
                document_id=self.document_id,
            )
        )
        return cast(list[AttachmentFile], collection_items(result))

    async def list_attachments_async(self) -> list[AttachmentFile]:
        """Asynchronously list attachment metadata for the current document."""
        result = ensure_datahub_success(
            await self.datahub_api.get_document_attachments_async(
                entity_type_name=self.document_type,
                document_id=self.document_id,
            )
        )
        return cast(list[AttachmentFile], collection_items(result))

    def list_attachment_files(self) -> list[AttachmentFile]:
        """List the document's attachments, including files filed under other categories.

        Returns every file of category ``Attachment``, as the attachments
        listing does, followed by every other file that is not an image.
        Images filed under an image category are left to ``list_images``.

        Returns:
            The attachment payloads, without repeated ids.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        # attachments.upload(category=...) now files a non-"Attachment"
        # category through the files route, which the attachments listing
        # leaves out, so the upload's own record would never be listed.
        attachments = self.list_attachments()
        files = [
            item
            for item in paginate(
                self._list_files_page,
                page_size=_FILE_PAGE_SIZE,
                id_of=_file_identity,
                label=f"Files of {self.document_type}/{self.document_id}",
            )
        ]
        return cast(list[AttachmentFile], _attachment_files([*attachments, *files]))

    async def list_attachment_files_async(self) -> list[AttachmentFile]:
        """Asynchronously list attachments, including files filed under other categories.

        Returns:
            The attachment payloads, without repeated ids.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        attachments = await self.list_attachments_async()
        files = [
            item
            async for item in paginate_async(
                self._list_files_page_async,
                page_size=_FILE_PAGE_SIZE,
                id_of=_file_identity,
                label=f"Files of {self.document_type}/{self.document_id}",
            )
        ]
        return cast(list[AttachmentFile], _attachment_files([*attachments, *files]))

    def get_attachment(self, *, attachment_id: AttachmentId) -> AttachmentFile | None:
        """Fetch one attachment by id.

        A file filed under a category other than ``Attachment`` is read
        through the files route when it is not an image.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            The matching attachment payload, or ``None`` when not found.
        """
        attachment_key = _attachment_id_value(attachment_id)
        result = ensure_datahub_success(
            self.datahub_api.get_document_attachment(
                entity_type_name=self.document_type,
                document_id=self.document_id,
                attachment_id=attachment_key,
            ),
            missing_is_none=True,
        )
        if result is None:
            # The attachments route answers "not found" for a file filed
            # under another category, so an attachment uploaded with one could
            # not be read or deleted through attachments.get and delete.
            return cast(
                AttachmentFile | None,
                _attachment_or_none(self._file_association(attachment_key)),
            )
        return cast(AttachmentFile, result)

    async def get_attachment_async(self, *, attachment_id: AttachmentId) -> AttachmentFile | None:
        """Asynchronously fetch one attachment by id.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            The matching attachment payload, or ``None`` when not found.
        """
        attachment_key = _attachment_id_value(attachment_id)
        result = ensure_datahub_success(
            await self.datahub_api.get_document_attachment_async(
                entity_type_name=self.document_type,
                document_id=self.document_id,
                attachment_id=attachment_key,
            ),
            missing_is_none=True,
        )
        if result is None:
            # See ``get_attachment``.
            return cast(
                AttachmentFile | None,
                _attachment_or_none(await self._file_association_async(attachment_key)),
            )
        return cast(AttachmentFile, result)

    def download_attachment(self, *, attachment_id: AttachmentId) -> bytes:
        """Download one attachment's binary content.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            Raw attachment bytes.

        Raises:
            DocumentNotFoundError: If the attachment does not exist.
            DocumentOperationError: If the service returned no binary content.
        """
        attachment_key = _attachment_id_value(attachment_id)
        result = ensure_datahub_success(
            self.datahub_api.get_file_associated_with_object(
                object_type_name=self.document_type,
                object_id=self.document_id,
                file_id=attachment_key,
            ),
            missing_is_none=True,
        )
        if result is None:
            raise _missing_error(
                f"Attachment {attachment_key} was not found on "
                f"{self.document_type}/{self.document_id}"
            )
        if isinstance(result, bytes | bytearray):
            return bytes(result)
        raise DocumentRuntimeError(
            f"Attachment {attachment_key} on {self.document_type}/{self.document_id} "
            "did not return binary content"
        )

    def _generated_client(self) -> Any:
        client = getattr(self.datahub_api, "_client", None)
        if client is None:
            raise DocumentRuntimeError("Document operations require an underlying generated client")
        return client

    def _httpx_client(self) -> httpx2.Client:
        return cast(httpx2.Client, self._generated_client().get_httpx_client())

    def _files_api_required(self) -> FilesAPI:
        if self.files_api is None:
            raise DocumentRuntimeError("Document file operations require the Files API")
        return self.files_api

    def _files_generated_client(self) -> Any:
        client = getattr(self._files_api_required(), "_client", None)
        if client is None:
            raise DocumentRuntimeError(
                "Document file operations require an underlying Files client"
            )
        return client

    def _folders_api_required(self) -> FoldersAPI:
        if self.folders_api is None:
            raise DocumentRuntimeError("Document file operations require the Folders API")
        return self.folders_api

    def _current_attachment_if_match(self, *, attachment_id: AttachmentId) -> str | None:
        attachment_key = _attachment_id_value(attachment_id)
        client = self._generated_client()
        # The HEAD was sent by hand although headersForFileAssociation
        # covers it. includeExtractedContent is left out, as before.
        response = generated_reply(
            lambda: _file_headers_op.sync_detailed(
                self.document_type,
                self.document_id,
                attachment_key,
                client=client,
                include_extracted_content=UNSET,
            ),
            _datahub_errors,
        ).as_response()
        # A rejected HEAD was read as "no ETag" without a word, and the
        # delete went out unconditionally. That stays the behaviour for a
        # rejected HEAD, but it is now logged.
        if response.status_code >= 400:
            logger.warning(
                "Reading the ETag of attachment %s answered %s; deleting it without If-Match.",
                attachment_key,
                response.status_code,
            )
            return None
        etag = response.headers.get("ETag")
        if not etag:
            # A HEAD that succeeded without an ETag also sent the delete
            # unguarded, silently. It is the only case left in which a delete
            # goes out without If-Match, so it is logged like the one above.
            logger.warning(
                "Reading the ETag of attachment %s returned none; deleting it without If-Match.",
                attachment_key,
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
                    self.document_type,
                    self.document_id,
                    attachment_key,
                    client=client,
                    include_extracted_content=UNSET,
                ),
                _datahub_errors,
            )
        ).as_response()
        # A rejected HEAD was read as "no ETag" without a word, and the
        # delete went out unconditionally. That stays the behaviour for a
        # rejected HEAD, but it is now logged.
        if response.status_code >= 400:
            logger.warning(
                "Reading the ETag of attachment %s answered %s; deleting it without If-Match.",
                attachment_key,
                response.status_code,
            )
            return None
        etag = response.headers.get("ETag")
        if not etag:
            # A HEAD that succeeded without an ETag also sent the delete
            # unguarded, silently. It is the only case left in which a delete
            # goes out without If-Match, so it is logged like the one above.
            logger.warning(
                "Reading the ETag of attachment %s returned none; deleting it without If-Match.",
                attachment_key,
            )
            return None
        return cast(str, etag)

    def document_file_location(self, *, attachment_id: AttachmentId) -> str:
        """Return the document-scoped content URL path for an attachment.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            Document-relative content URL path.
        """
        attachment_key = _attachment_id_value(attachment_id)
        prefix = ""
        base_url = getattr(self._httpx_client(), "base_url", None)
        if base_url is not None:
            base_path = urlsplit(str(base_url)).path.rstrip("/")
            if base_path and base_path != "/":
                prefix = base_path
        return (
            f"{prefix}/documents/{quote(self.document_type, safe='')}/"
            f"{quote(self.document_id, safe='')}/files/{quote(attachment_key, safe='')}/content"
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
            context=f"Attachment upload for {self.document_type}/{self.document_id}",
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
            context=f"Attachment upload for {self.document_type}/{self.document_id}",
        )

    def _delete_detached_uploaded_file(self, *, file_id: str) -> None:
        result = self.datahub_api.delete_detached_file(file_id=file_id)
        ensure_datahub_success(result)

    async def _delete_detached_uploaded_file_async(self, *, file_id: str) -> None:
        result = await self.datahub_api.delete_detached_file_async(file_id=file_id)
        ensure_datahub_success(result)

    def _cleanup_detached_upload(self, *, file_id: str) -> None:
        """Delete a stored file that never got attached, without masking the caller's error."""
        # The caller-visible exception stays the genuine cause. A
        # failed delete is logged with the file id so operators can reconcile.
        try:
            self._delete_detached_uploaded_file(file_id=file_id)
        except Exception as cleanup_exc:
            logger.warning(
                "Failed to delete detached uploaded file %s after upload "
                "error; the file may persist as an orphan in the managed "
                "folder. Cleanup error: %s",
                file_id,
                cleanup_exc,
            )

    async def _cleanup_detached_upload_async(self, *, file_id: str) -> None:
        """Asynchronously delete a stored file that never got attached; see the sync twin."""
        # See _cleanup_detached_upload.
        try:
            await self._delete_detached_uploaded_file_async(file_id=file_id)
        except Exception as cleanup_exc:
            logger.warning(
                "Failed to delete detached uploaded file %s after upload "
                "error; the file may persist as an orphan in the managed "
                "folder. Cleanup error: %s",
                file_id,
                cleanup_exc,
            )

    def _attachment_is_gone(self, *, attachment_id: str) -> bool:
        return self.get_attachment(attachment_id=attachment_id) is None

    async def _attachment_is_gone_async(self, *, attachment_id: str) -> bool:
        return await self.get_attachment_async(attachment_id=attachment_id) is None

    def _image_file_is_gone(self, *, attachment_id: str) -> bool:
        return self._file_association(attachment_id) is None

    async def _image_file_is_gone_async(self, *, attachment_id: str) -> bool:
        return await self._file_association_async(attachment_id) is None

    def _wait_for_attachment_absent(
        self,
        *,
        attachment_id: str,
        timeout_seconds: float = 2.0,
        interval_seconds: float = 0.25,
        is_gone: Callable[..., bool] | None = None,
    ) -> bool:
        check = is_gone or self._attachment_is_gone
        deadline = time.monotonic() + timeout_seconds
        while True:
            if check(attachment_id=attachment_id):
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(interval_seconds)

    async def _wait_for_attachment_absent_async(
        self,
        *,
        attachment_id: str,
        timeout_seconds: float = 2.0,
        interval_seconds: float = 0.25,
        is_gone: Callable[..., Awaitable[bool]] | None = None,
    ) -> bool:
        check = is_gone or self._attachment_is_gone_async
        deadline = time.monotonic() + timeout_seconds
        while True:
            if await check(attachment_id=attachment_id):
                return True
            if time.monotonic() >= deadline:
                return False
            await asyncio.sleep(interval_seconds)

    async def download_attachment_async(self, *, attachment_id: AttachmentId) -> bytes:
        """Asynchronously download one attachment's binary content.

        Args:
            attachment_id: Attachment identifier or UUID.

        Returns:
            Raw attachment bytes.

        Raises:
            DocumentNotFoundError: If the attachment does not exist.
            DocumentOperationError: If the service returned no binary content.
        """
        attachment_key = _attachment_id_value(attachment_id)
        result = ensure_datahub_success(
            await self.datahub_api.get_file_associated_with_object_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                file_id=attachment_key,
            ),
            missing_is_none=True,
        )
        if result is None:
            raise _missing_error(
                f"Attachment {attachment_key} was not found on "
                f"{self.document_type}/{self.document_id}"
            )
        if isinstance(result, bytes | bytearray):
            return bytes(result)
        raise DocumentRuntimeError(
            f"Attachment {attachment_key} on {self.document_type}/{self.document_id} "
            "did not return binary content"
        )

    def _attachment_content_path(self, attachment_key: str) -> str:
        return (
            f"/documents/{quote(self.document_type, safe='')}/"
            f"{quote(self.document_id, safe='')}/files/{quote(attachment_key, safe='')}/content"
        )

    def iter_attachment_bytes(
        self, *, attachment_id: AttachmentId, chunk_size: int | None = None
    ) -> Iterator[bytes]:
        """Stream one attachment's content in chunks.

        The iterator counts what it yields against ``max_response_bytes``.
        The request is sent once, without retries, and
        ``request_deadline_seconds`` does not bound it.

        Args:
            attachment_id: Attachment identifier or UUID.
            chunk_size: Largest chunk to yield, 256 KiB by default.

        Yields:
            The attachment's bytes, in order.

        Raises:
            DocumentNotFoundError: If the attachment does not exist.
            DocumentOperationError: If the content route answers another error
                status; the typed subclass for that status is raised.
            ResponseTooLargeError: If the body passes ``max_response_bytes``.
            NetworkError: If the transfer fails before it completes, including
                ``ServiceUnreachableError`` and ``TLSError``.
        """
        attachment_key = _attachment_id_value(attachment_id)
        client = self._generated_client()
        # The download streamed through the hardened client by hand,
        # because the generated operation buffered the whole body. The
        # generator now emits a stream variant, and _streaming applies the
        # response cap and the error mapping a stream skips.
        with checked_stream(
            lambda: _get_file_op.stream(
                self.document_type,
                self.document_id,
                attachment_key,
                client=client,
                range_=UNSET,
                if_range=UNSET,
            ),
            method="GET",
            url=self._attachment_content_path(attachment_key),
            max_bytes=response_cap(client),
            failure=self._download_failure(attachment_key),
        ) as body:
            yield from body.iter_bytes(chunk_size)

    async def iter_attachment_bytes_async(
        self, *, attachment_id: AttachmentId, chunk_size: int | None = None
    ) -> AsyncIterator[bytes]:
        """Asynchronously stream one attachment's content in chunks.

        Args:
            attachment_id: Attachment identifier or UUID.
            chunk_size: Largest chunk to yield, 256 KiB by default.

        Yields:
            The attachment's bytes, in order.

        Raises:
            DocumentNotFoundError: If the attachment does not exist.
            DocumentOperationError: If the content route answers another error
                status; the typed subclass for that status is raised.
            ResponseTooLargeError: If the body passes ``max_response_bytes``.
            NetworkError: If the transfer fails before it completes, including
                ``ServiceUnreachableError`` and ``TLSError``.
        """
        attachment_key = _attachment_id_value(attachment_id)
        client = self._generated_client()
        async with checked_stream_async(
            lambda: _get_file_op.stream_async(
                self.document_type,
                self.document_id,
                attachment_key,
                client=client,
                range_=UNSET,
                if_range=UNSET,
            ),
            method="GET",
            url=self._attachment_content_path(attachment_key),
            max_bytes=response_cap(client),
            failure=self._download_failure(attachment_key),
        ) as body:
            async for chunk in body.iter_bytes_async(chunk_size):
                yield chunk

    def _download_failure(self, attachment_key: str) -> Callable[[int, bytes], Exception]:
        """Build the error for a failed attachment download from its status and body."""

        def failure(status_code: int, body: bytes) -> Exception:
            if status_code == 404:
                return _missing_error(
                    f"Attachment {attachment_key} was not found on "
                    f"{self.document_type}/{self.document_id}"
                )
            return _http_status_error(
                "document",
                f"Attachment download for {self.document_type}/{self.document_id}",
                status_code=status_code,
                content=body,
            )

        return failure

    def upload_attachment(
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
        """Upload a new attachment to the current document.

        A path or a file object is streamed in 256 KiB chunks. The upload is a
        ``POST``, which the default ``retry_methods`` leave out, so a failure
        mid-body is raised and the body is not resent.

        Without a ``category``, or with ``"Attachment"``, the file goes
        through the attachments route and is stored as category
        ``Attachment``. Any other category goes through the files route, which
        keeps it, and the stored category is checked.

        Args:
            file: Attachment contents as bytes, file path, or file-like object.
            name: Optional display name for the uploaded attachment.
            content_type: Optional MIME type override.
            category: Optional file category of the document's entity type.
            description: Optional attachment description.
            upload_folder_path: Optional managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created attachment payload.

        Raises:
            DocumentOperationError: If the upload or the attach was refused
                (for example an unknown category), or the service stored the
                file under a category other than ``category``. In the last
                case the file stays attached and the error's ``raw`` holds
                what the service stored.
            DocumentNotFoundError: If the document no longer exists.
        """
        if category is not None and category != _ATTACHMENT_CATEGORY:
            # The attachments route ignores the category and stores every
            # file as "Attachment", so a category passed here was dropped without
            # a word. Categorised images moved to the files route first; other
            # files take the same route and the same stored-category check.
            return self._upload_categorised_file(
                file=file,
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
                noun="File",
            )
        sent_bytes, upload_metadata, file_name, mime_type = self._upload_file_resource(
            file=file,
            name=name,
            content_type=content_type,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
        )
        file_id = cast(str, upload_metadata.id)
        uploaded_type = getattr(upload_metadata, "content_type", UNSET)
        uploaded_type = uploaded_type if isinstance(uploaded_type, str) else mime_type
        attached = False
        try:
            created = cast(
                AttachmentFile,
                ensure_datahub_success(
                    self.datahub_api.create_document_attachment(
                        entity_type_name=self.document_type,
                        document_id=self.document_id,
                        body=_build_attachment_file(
                            file_id=file_id,
                            name=file_name,
                            content_type=cast(str, uploaded_type),
                            size=sent_bytes,
                            location=_file_content_location(upload_metadata, file_id=file_id),
                            category=category,
                            description=description,
                        ),
                    )
                ),
            )
            attached = True
            return created
        finally:
            # This cleanup sat in `except Exception`, so Ctrl-C or a
            # cancelled task between the store and the attach skipped it and
            # left the stored file in the managed folder with no document
            # pointing at it. A success flag in `finally` runs on any exit.
            if not attached:
                self._cleanup_detached_upload(file_id=file_id)

    async def upload_attachment_async(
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
        """Asynchronously upload a new attachment to the current document.

        Same routes, checks and cleanup as :meth:`upload_attachment`. A path or
        a file object is streamed in 256 KiB chunks, each read on the event loop.

        Args:
            file: Attachment contents as bytes, file path, or file-like object.
            name: Optional display name for the uploaded attachment.
            content_type: Optional MIME type override.
            category: Optional file category of the document's entity type.
            description: Optional attachment description.
            upload_folder_path: Optional managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created attachment payload.

        Raises:
            DocumentOperationError: If the upload or the attach was refused
                (for example an unknown category), or the service stored the
                file under a category other than ``category``. In the last
                case the file stays attached and the error's ``raw`` holds
                what the service stored.
            DocumentNotFoundError: If the document no longer exists.
        """
        if category is not None and category != _ATTACHMENT_CATEGORY:
            # The attachments route ignores the category and stores every
            # file as "Attachment", so a category passed here was dropped without
            # a word. Categorised images moved to the files route first; other
            # files take the same route and the same stored-category check.
            return await self._upload_categorised_file_async(
                file=file,
                name=name,
                content_type=content_type,
                category=category,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
                noun="File",
            )
        sent_bytes, upload_metadata, file_name, mime_type = await self._upload_file_resource_async(
            file=file,
            name=name,
            content_type=content_type,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
        )
        file_id = cast(str, upload_metadata.id)
        uploaded_type = getattr(upload_metadata, "content_type", UNSET)
        uploaded_type = uploaded_type if isinstance(uploaded_type, str) else mime_type
        attached = False
        try:
            created = cast(
                AttachmentFile,
                ensure_datahub_success(
                    await self.datahub_api.create_document_attachment_async(
                        entity_type_name=self.document_type,
                        document_id=self.document_id,
                        body=_build_attachment_file(
                            file_id=file_id,
                            name=file_name,
                            content_type=cast(str, uploaded_type),
                            size=sent_bytes,
                            location=_file_content_location(upload_metadata, file_id=file_id),
                            category=category,
                            description=description,
                        ),
                    )
                ),
            )
            attached = True
            return created
        finally:
            # This cleanup sat in `except Exception`, so Ctrl-C or a
            # cancelled task between the store and the attach skipped it and
            # left the stored file in the managed folder with no document
            # pointing at it. A success flag in `finally` runs on any exit.
            if not attached:
                await self._cleanup_detached_upload_async(file_id=file_id)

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
        """Upload a new image to the current document.

        With a ``category``, the image is associated with the document under
        that image category, which is what VI's image gallery shows. Without
        one, it is stored as an ordinary attachment (category ``Attachment``):
        ``list_images`` still returns it, but VI's image gallery does not.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name for the uploaded image.
            content_type: Optional MIME type override.
            category: VI image category of the document's entity type, such as
                ``photo``. Optional, but needed for the image to appear in VI.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created image payload.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                upload or the attach was refused (for example an unknown
                category), or the service stored the image under a category
                other than ``category``. In the last case the image stays
                attached and the error's ``raw`` holds what the service stored.
            DocumentNotFoundError: If the document no longer exists.
        """
        # The name comes from the path or the file object's `name`,
        # so nothing is read here. Reading to find the name once emptied the
        # stream before the upload, and later held the whole image in
        # memory.
        inferred_name = _infer_file_name(file)
        mime_type = _guess_content_type(name or inferred_name, content_type)
        if not _is_image_content_type(mime_type):
            raise DocumentRuntimeError("Image uploads require an image content type")
        if category is None:
            return self.upload_attachment(
                file=file,
                name=name or inferred_name,
                content_type=mime_type,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        # The image went to the attachments route, which ignores the
        # category and stores every file as "Attachment", so VI's image gallery
        # never showed it. The documented files route on the document keeps the
        # category (live, 2026-10-20).
        return self._upload_categorised_file(
            file=file,
            name=name or inferred_name,
            content_type=mime_type,
            category=category,
            description=description,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
            noun="Image",
        )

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
        """Asynchronously upload a new image to the current document.

        See :meth:`upload_image` for the category rules.

        Args:
            file: Image contents as bytes, file path, or file-like object.
            name: Optional display name for the uploaded image.
            content_type: Optional MIME type override.
            category: VI image category of the document's entity type, such as
                ``photo``. Optional, but needed for the image to appear in VI.
            description: Optional image description.
            upload_folder_path: Optional managed-folder path for staged uploads.
            upload_folder_uri: Optional managed-folder URI override.

        Returns:
            The created image payload.

        Raises:
            DocumentOperationError: If the content type is not an image, the
                upload or the attach was refused (for example an unknown
                category), or the service stored the image under a category
                other than ``category``. In the last case the image stays
                attached and the error's ``raw`` holds what the service stored.
            DocumentNotFoundError: If the document no longer exists.
        """
        # The name comes from the path or the file object's `name`,
        # so nothing is read here. Reading to find the name once emptied the
        # stream before the upload, and later held the whole image in
        # memory.
        inferred_name = _infer_file_name(file)
        mime_type = _guess_content_type(name or inferred_name, content_type)
        if not _is_image_content_type(mime_type):
            raise DocumentRuntimeError("Image uploads require an image content type")
        if category is None:
            return await self.upload_attachment_async(
                file=file,
                name=name or inferred_name,
                content_type=mime_type,
                description=description,
                upload_folder_path=upload_folder_path,
                upload_folder_uri=upload_folder_uri,
            )
        # The image went to the attachments route, which ignores the
        # category and stores every file as "Attachment", so VI's image gallery
        # never showed it. The documented files route on the document keeps the
        # category (live, 2026-10-20).
        return await self._upload_categorised_file_async(
            file=file,
            name=name or inferred_name,
            content_type=mime_type,
            category=category,
            description=description,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
            noun="Image",
        )

    def _upload_categorised_file(
        self,
        *,
        file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
        name: str | None,
        content_type: str | None,
        category: str,
        description: str | None,
        upload_folder_path: str | None,
        upload_folder_uri: str | None,
        noun: str,
    ) -> AttachmentFile:
        """Store a file and associate it with the document under ``category``.

        Uses the documented files route (createFileAndAssociateWithObject),
        which keeps the category, then checks the stored category.

        Raises:
            DocumentOperationError: If the attach was refused, the stored
                metadata cannot be read back, or it names another category.
        """
        sent_bytes, upload_metadata, file_name, mime_type = self._upload_file_resource(
            file=file,
            name=name,
            content_type=content_type,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
        )
        file_id = cast(str, upload_metadata.id)
        uploaded_type = getattr(upload_metadata, "content_type", UNSET)
        uploaded_type = uploaded_type if isinstance(uploaded_type, str) else mime_type
        attached = False
        try:
            created = ensure_datahub_success(
                self.datahub_api.create_file_and_associate_with_object(
                    object_type_name=self.document_type,
                    object_id=self.document_id,
                    body=_build_attachment_file(
                        file_id=file_id,
                        name=file_name,
                        content_type=cast(str, uploaded_type),
                        size=sent_bytes,
                        location=_file_content_location(upload_metadata, file_id=file_id),
                        category=category,
                        description=description,
                    ),
                )
            )
            attached = True
        finally:
            # Cleanup runs on any exit before the attach succeeded,
            # including Ctrl-C and a cancelled task.
            if not attached:
                self._cleanup_detached_upload(file_id=file_id)
        stored = cast(AttachmentFile | None, created)
        if stored is None or not isinstance(getattr(stored, "category", UNSET), str):
            # The create answered without a readable body; read what was stored.
            stored = self._file_association(file_id)
        if stored is None:
            raise DocumentRuntimeError(
                f"{noun} {file_id} was attached to {self.document_type}/{self.document_id} "
                "but its metadata could not be read back"
            )
        _require_stored_category(
            stored,
            requested=category,
            target=f"{self.document_type}/{self.document_id}",
            noun=noun,
        )
        return stored

    async def _upload_categorised_file_async(
        self,
        *,
        file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
        name: str | None,
        content_type: str | None,
        category: str,
        description: str | None,
        upload_folder_path: str | None,
        upload_folder_uri: str | None,
        noun: str,
    ) -> AttachmentFile:
        """Asynchronously store a file and associate it with the document under ``category``.

        Raises:
            DocumentOperationError: If the attach was refused, the stored
                metadata cannot be read back, or it names another category.
        """
        sent_bytes, upload_metadata, file_name, mime_type = await self._upload_file_resource_async(
            file=file,
            name=name,
            content_type=content_type,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
        )
        file_id = cast(str, upload_metadata.id)
        uploaded_type = getattr(upload_metadata, "content_type", UNSET)
        uploaded_type = uploaded_type if isinstance(uploaded_type, str) else mime_type
        attached = False
        try:
            created = ensure_datahub_success(
                await self.datahub_api.create_file_and_associate_with_object_async(
                    object_type_name=self.document_type,
                    object_id=self.document_id,
                    body=_build_attachment_file(
                        file_id=file_id,
                        name=file_name,
                        content_type=cast(str, uploaded_type),
                        size=sent_bytes,
                        location=_file_content_location(upload_metadata, file_id=file_id),
                        category=category,
                        description=description,
                    ),
                )
            )
            attached = True
        finally:
            # Cleanup runs on any exit before the attach succeeded,
            # including Ctrl-C and a cancelled task.
            if not attached:
                await self._cleanup_detached_upload_async(file_id=file_id)
        stored = cast(AttachmentFile | None, created)
        if stored is None or not isinstance(getattr(stored, "category", UNSET), str):
            # The create answered without a readable body; read what was stored.
            stored = await self._file_association_async(file_id)
        if stored is None:
            raise DocumentRuntimeError(
                f"{noun} {file_id} was attached to {self.document_type}/{self.document_id} "
                "but its metadata could not be read back"
            )
        _require_stored_category(
            stored,
            requested=category,
            target=f"{self.document_type}/{self.document_id}",
            noun=noun,
        )
        return stored

    def _file_association(self, file_id: str) -> AttachmentFile | None:
        """Read one file's metadata from the document's files, any category."""
        result = ensure_datahub_success(
            self.datahub_api.get_file_association(
                object_type_name=self.document_type,
                object_id=self.document_id,
                file_id=file_id,
            ),
            missing_is_none=True,
        )
        return cast(AttachmentFile | None, result)

    def _list_files_page(self, start: int, limit: int) -> Page[AttachmentFile]:
        result = ensure_datahub_success(
            self.datahub_api.get_files(
                object_type_name=self.document_type,
                object_id=self.document_id,
                start=start,
                limit=limit,
            )
        )
        raw = cast(list[AttachmentFile], collection_items(result))
        return Page(items=raw, total=server_count(result), consumed=len(raw))

    async def _file_association_async(self, file_id: str) -> AttachmentFile | None:
        """Asynchronously read one file's metadata from the document's files."""
        result = ensure_datahub_success(
            await self.datahub_api.get_file_association_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                file_id=file_id,
            ),
            missing_is_none=True,
        )
        return cast(AttachmentFile | None, result)

    async def _list_files_page_async(self, start: int, limit: int) -> Page[AttachmentFile]:
        result = ensure_datahub_success(
            await self.datahub_api.get_files_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                start=start,
                limit=limit,
            )
        )
        raw = cast(list[AttachmentFile], collection_items(result))
        return Page(items=raw, total=server_count(result), consumed=len(raw))

    def _list_files(self) -> list[AttachmentFile]:
        """List every file associated with the document, whatever its category."""
        return [
            item
            for item in paginate(
                self._list_files_page,
                page_size=_FILE_PAGE_SIZE,
                id_of=_file_identity,
                label=f"Files of {self.document_type}/{self.document_id}",
            )
        ]

    async def _list_files_async(self) -> list[AttachmentFile]:
        """Asynchronously list every file associated with the document."""
        return [
            item
            async for item in paginate_async(
                self._list_files_page_async,
                page_size=_FILE_PAGE_SIZE,
                id_of=_file_identity,
                label=f"Files of {self.document_type}/{self.document_id}",
            )
        ]

    def list_images(self) -> list[AttachmentFile]:
        """List the document's image files, whatever their category.

        An image is a file whose content type is ``image/*``. Both images filed
        under an image category (the ones VI's image gallery shows) and image
        files stored as attachments are returned.

        Returns:
            The document's image files.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        # This filtered the attachments listing, which returns only
        # category "Attachment", so an image filed under an image category (every
        # image VI's UI uploads) was never listed. The files listing has every
        # category; the attachments listing is kept for any tenant whose files
        # listing leaves attachments out.
        return cast(
            list[AttachmentFile],
            _image_files([*self._list_files(), *self.list_attachments()]),
        )

    async def list_images_async(self) -> list[AttachmentFile]:
        """Asynchronously list the document's image files, whatever their category.

        Returns:
            The document's image files.

        Raises:
            IncompleteListingError: If the service stopped advancing while the
                files were being listed.
        """
        # See ``list_images``.
        return cast(
            list[AttachmentFile],
            _image_files([*await self._list_files_async(), *await self.list_attachments_async()]),
        )

    def get_image(self, *, attachment_id: AttachmentId) -> AttachmentFile | None:
        """Fetch one image by id, whatever its category.

        Args:
            attachment_id: Image identifier or UUID.

        Returns:
            The matching image payload, or ``None`` when not found or not an image.
        """
        # Read through the files route, which serves every category; the
        # attachments route answered "not found" for an image-category file.
        image = self._file_association(_attachment_id_value(attachment_id))
        if image is None:
            return None
        if not _is_image_content_type(cast(str | None, getattr(image, "type_", None))):
            return None
        return image

    async def get_image_async(self, *, attachment_id: AttachmentId) -> AttachmentFile | None:
        """Asynchronously fetch one image by id, whatever its category.

        Args:
            attachment_id: Image identifier or UUID.

        Returns:
            The matching image payload, or ``None`` when not found or not an image.
        """
        # See ``get_image``.
        image = await self._file_association_async(_attachment_id_value(attachment_id))
        if image is None:
            return None
        if not _is_image_content_type(cast(str | None, getattr(image, "type_", None))):
            return None
        return image

    def delete_image(self, *, attachment_id: AttachmentId) -> None:
        """Delete one image attachment by id.

        Performs one GET to verify the target is an image, then issues the
        DELETE. Previously this method called both ``get_image`` and
        ``delete_attachment``, each of which performed its own GET, doubling
        the latency of a single delete.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
            DocumentConflictError: If the image changed since its ETag was
                read (HTTP 412). The delete is not resent without ``If-Match``.
            DocumentOperationError: If the service refused the delete.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = self.get_image(attachment_id=attachment_key)
        if image is None:
            # A missing image raised the base operation error, so a
            # caller could not tell "gone" from a server failure.
            raise _missing_error(
                f"Image {attachment_key} was not found on {self.document_type}/{self.document_id}"
            )
        # An image-category file is never in the attachments listing, so
        # checking that listing would call the delete done before it was.
        self._delete_attachment_known(
            attachment_id=attachment_key, attachment=image, is_gone=self._image_file_is_gone
        )

    async def delete_image_async(self, *, attachment_id: AttachmentId) -> None:
        """Asynchronously delete one image attachment by id.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
            DocumentConflictError: If the image changed since its ETag was
                read (HTTP 412). The delete is not resent without ``If-Match``.
            DocumentOperationError: If the service refused the delete.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = await self.get_image_async(attachment_id=attachment_key)
        if image is None:
            # A missing image raised the base operation error, so a
            # caller could not tell "gone" from a server failure.
            raise _missing_error(
                f"Image {attachment_key} was not found on {self.document_type}/{self.document_id}"
            )
        # An image-category file is never in the attachments listing, so
        # checking that listing would call the delete done before it was.
        await self._delete_attachment_known_async(
            attachment_id=attachment_key, attachment=image, is_gone=self._image_file_is_gone_async
        )

    def _delete_routes(self, attachment_id: str) -> tuple[tuple[str, Any], ...]:
        """Return each delete route's path, for messages, with its generated operation."""
        document = (
            f"/documents/{quote(self.document_type, safe='')}/{quote(self.document_id, safe='')}"
        )
        key = quote(attachment_id, safe="")
        return (
            (f"{document}/files/{key}", _delete_file_op),
            (f"{document}/attachments/{key}", _delete_attachment_op),
        )

    def _delete_attachment_known(
        self,
        *,
        attachment_id: str,
        attachment: object,
        is_gone: Callable[..., bool] | None = None,
    ) -> None:
        """Internal: delete an attachment whose existence was already verified.

        Splits out the wire-level delete logic so callers like ``delete_image``
        do not re-issue a GET that ``delete_attachment`` would issue again.

        Raises:
            DocumentConflictError: If a route answers 412: the file changed
                since its ETag was read. Nothing else is sent.
            DocumentOperationError: If every route refused the delete, or the
                file is still listed after it.
        """
        # Attach If-Match (when available) so the server can refuse to
        # delete an attachment whose metadata changed since we read it.
        if_match = self._current_attachment_if_match(attachment_id=attachment_id)
        wait_options: dict[str, Any] = {} if is_gone is None else {"is_gone": is_gone}
        errors: list[str] = []
        # Tenants expose both the /files/{id} and the legacy /attachments/{id}
        # delete route. A 2xx is not enough on its own, because some servers
        # acknowledge the request without removing the attachment metadata.
        # Both routes are generated operations; the generator declares
        # the If-Match the spec omits, and the reply's status is read directly.
        for delete_path, operation in self._delete_routes(attachment_id):
            response = generated_reply(
                partial(
                    operation.sync_detailed,
                    self.document_type,
                    self.document_id,
                    attachment_id,
                    client=self._generated_client(),
                    if_match=if_match if if_match is not None else UNSET,
                ),
                _datahub_errors,
            ).as_response()
            if response.status_code == 412:
                # A 412 was answered by resending the DELETE without
                # If-Match and logging a WARNING, so a stale handle
                # still removed a file another writer had just changed. The ETag
                # comes from a HEAD on the same route moments earlier, so the
                # route accepts the header; a 412 means the file changed. Fail
                # closed, as the child image delete does, and send nothing else.
                raise DocumentConflictError(
                    f"Attachment {attachment_id} on {self.document_type}/{self.document_id} "
                    f"changed since its ETag was read ({delete_path} answered 412). "
                    "Read it again and retry the delete.",
                    status_code=412,
                    raw=response.content,
                )
            if response.status_code in {200, 204, 404}:
                if self._wait_for_attachment_absent(attachment_id=attachment_id, **wait_options):
                    return
                errors.append(
                    f"{delete_path} returned {response.status_code} but attachment remained visible"
                )
                continue
            errors.append(
                f"{delete_path} returned {response.status_code}: "
                f"{_response_error_message(response, 'Attachment delete failed')}"
            )
        raise DocumentRuntimeError("; ".join(errors) or "Attachment delete failed")

    async def _delete_attachment_known_async(
        self,
        *,
        attachment_id: str,
        attachment: object,
        is_gone: Callable[..., Awaitable[bool]] | None = None,
    ) -> None:
        """Internal: asynchronously delete an attachment whose existence was verified.

        Raises:
            DocumentConflictError: If a route answers 412: the file changed
                since its ETag was read. Nothing else is sent.
            DocumentOperationError: If every route refused the delete, or the
                file is still listed after it.
        """
        # Attach If-Match (when available) so the server can refuse to
        # delete an attachment whose metadata changed since we read it.
        if_match = await self._current_attachment_if_match_async(attachment_id=attachment_id)
        wait_options: dict[str, Any] = {} if is_gone is None else {"is_gone": is_gone}
        errors: list[str] = []
        # See ``_delete_attachment_known``.
        for delete_path, operation in self._delete_routes(attachment_id):
            response = (
                await generated_reply_async(
                    partial(
                        operation.asyncio_detailed,
                        self.document_type,
                        self.document_id,
                        attachment_id,
                        client=self._generated_client(),
                        if_match=if_match if if_match is not None else UNSET,
                    ),
                    _datahub_errors,
                )
            ).as_response()
            if response.status_code == 412:
                # Fail closed on a 412 and send nothing else.
                raise DocumentConflictError(
                    f"Attachment {attachment_id} on {self.document_type}/{self.document_id} "
                    f"changed since its ETag was read ({delete_path} answered 412). "
                    "Read it again and retry the delete.",
                    status_code=412,
                    raw=response.content,
                )
            if response.status_code in {200, 204, 404}:
                if await self._wait_for_attachment_absent_async(
                    attachment_id=attachment_id, **wait_options
                ):
                    return
                errors.append(
                    f"{delete_path} returned {response.status_code} but attachment remained visible"
                )
                continue
            errors.append(
                f"{delete_path} returned {response.status_code}: "
                f"{_response_error_message(response, 'Attachment delete failed')}"
            )
        raise DocumentRuntimeError("; ".join(errors) or "Attachment delete failed")

    def download_image(self, *, attachment_id: AttachmentId) -> bytes:
        """Download one image attachment's binary content.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = self.get_image(attachment_id=attachment_key)
        if image is None:
            # See ``delete_image``.
            raise _missing_error(
                f"Image {attachment_key} was not found on {self.document_type}/{self.document_id}"
            )
        return self.download_attachment(attachment_id=attachment_key)

    async def download_image_async(self, *, attachment_id: AttachmentId) -> bytes:
        """Asynchronously download one image attachment's binary content.

        Args:
            attachment_id: Image attachment identifier or UUID.

        Returns:
            Raw image bytes.

        Raises:
            DocumentNotFoundError: If no image attachment has that id.
        """
        attachment_key = _attachment_id_value(attachment_id)
        image = await self.get_image_async(attachment_id=attachment_key)
        if image is None:
            # See ``delete_image``.
            raise _missing_error(
                f"Image {attachment_key} was not found on {self.document_type}/{self.document_id}"
            )
        return await self.download_attachment_async(attachment_id=attachment_key)

    def delete_attachment(self, *, attachment_id: AttachmentId) -> None:
        """Delete one attachment by id.

        Args:
            attachment_id: Attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no attachment has that id.
            DocumentConflictError: If the attachment changed since its ETag was
                read (HTTP 412). The delete is not resent without ``If-Match``.
            DocumentOperationError: If the service refused the delete.
        """
        attachment_key = _attachment_id_value(attachment_id)
        attachment = self.get_attachment(attachment_id=attachment_key)
        if attachment is None:
            # See ``delete_image``.
            raise _missing_error(
                f"Attachment {attachment_key} was not found on "
                f"{self.document_type}/{self.document_id}"
            )
        # One copy of the delete policy; ``delete_image`` takes the same path.
        self._delete_attachment_known(attachment_id=attachment_key, attachment=attachment)

    async def delete_attachment_async(self, *, attachment_id: AttachmentId) -> None:
        """Asynchronously delete one attachment by id.

        Args:
            attachment_id: Attachment identifier or UUID.

        Raises:
            DocumentNotFoundError: If no attachment has that id.
            DocumentConflictError: If the attachment changed since its ETag was
                read (HTTP 412). The delete is not resent without ``If-Match``.
            DocumentOperationError: If the service refused the delete.
        """
        attachment_key = _attachment_id_value(attachment_id)
        attachment = await self.get_attachment_async(attachment_id=attachment_key)
        if attachment is None:
            # See ``delete_image``.
            raise _missing_error(
                f"Attachment {attachment_key} was not found on "
                f"{self.document_type}/{self.document_id}"
            )
        # One copy of the delete policy; ``delete_image`` takes the same path.
        await self._delete_attachment_known_async(
            attachment_id=attachment_key, attachment=attachment
        )

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""File- and attachment-handling helpers for the document runtime.

Resolves upload folder URIs, reads and content-type-detects file inputs, and
supports uploading and linking file/image attachments to VI documents.
"""

from __future__ import annotations

import io
import logging
import mimetypes
import os
import stat
import threading
from collections.abc import AsyncIterator, Iterable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any, BinaryIO, TypeAlias, cast
from uuid import UUID, uuid4

import httpx2

from ._document_runtime_metadata import DocumentRuntimeError
from ._errors_build import http_status_error as _http_status_error
from ._generated.datahub.models.file import File as AttachmentFile
from ._generated.datahub.models.sas_error import SasError
from ._generated.datahub.types import UNSET
from ._generated.files import errors as _files_errors
from ._generated.files.models.file_resource import FileResource
from ._generated.files.types import UNSET as _FILES_UNSET
from ._generated.files.types import File as _FilesFile
from ._generated.folders.models.folder import Folder
from ._generated_reply import generated_reply, generated_reply_async
from ._streaming import STREAM_CHUNK_BYTES
from .api import FoldersAPI
from .api._namespace import _LazyOp

if TYPE_CHECKING:
    from ._generated.files.api.files import create_new_file as _create_file_op
else:
    # Imported on first use, so building a client loads none of them.
    _create_file_op = _LazyOp("sasvi._generated.files.api.files.create_new_file")

AttachmentId: TypeAlias = str | UUID

logger = logging.getLogger(__name__)

# The statuses the Files service answers when `parentFolderUri` names a
# folder that is gone (404) or can no longer take members (409).
_STALE_FOLDER_STATUSES = frozenset({404, 409})

# Guards every shared upload-folder-URI cache dict. The cache dicts are
# shared across DocumentRuntime instances (documents/alerts collections hand
# the same dict to every runtime), so a per-instance lock would not help. A
# single module-level lock is cheap: it is held only for dict reads/writes,
# never across the folder-lookup network call.
_UPLOAD_FOLDER_CACHE_LOCK = threading.Lock()


def invalidate_upload_folder_cache(
    cache: dict[tuple[str | None, str | None], str] | None,
    *,
    upload_folder_path: str | None = None,
) -> None:
    """Drop cached upload-folder URIs so the next upload re-resolves them.

    The cache has no eviction and no TTL, so a folder moved or recreated on the
    tenant keeps resolving to the old URI until its entry is dropped. Call this
    after a folder change, or with no path to clear every entry.

    Args:
        cache: The shared cache dict, or ``None`` when caching is disabled.
        upload_folder_path: Drop only this path's entry; omit to clear all.
    """
    # The cache could not be cleared, so the only recovery from a moved folder was a new
    # client.
    if cache is None:
        return
    with _UPLOAD_FOLDER_CACHE_LOCK:
        if upload_folder_path is None:
            cache.clear()
            return
        for key in [key for key in cache if key[0] == upload_folder_path]:
            del cache[key]


# One chunk of a streamed upload or download (STREAM_CHUNK_BYTES, from
# _streaming). Peak memory for a transfer is a few of these, whatever the file size.


def _infer_file_name(file: object) -> str | None:
    """Return the base name a path or a named file object carries, without reading it."""
    if isinstance(file, bytes | bytearray):
        return None
    if isinstance(file, str | os.PathLike):
        return Path(file).name
    inferred = getattr(file, "name", None)
    return Path(inferred).name if isinstance(inferred, str) else None


def _remaining_bytes(file: Any) -> int | None:
    """Return how many bytes a binary file object still holds, or ``None`` when unknown."""
    if isinstance(file, io.TextIOBase):
        # Characters, not bytes: the encoded length is unknown until it is read.
        return None
    try:
        position = file.tell()
    except (AttributeError, OSError, ValueError):
        return None
    try:
        status = os.fstat(file.fileno())
    except (AttributeError, OSError, ValueError):
        status = None
    if status is not None and stat.S_ISREG(status.st_mode):
        return max(int(status.st_size) - int(position), 0)
    try:
        if not file.seekable():
            return None
        end = file.seek(0, os.SEEK_END)
        file.seek(position)
    except (AttributeError, OSError, ValueError):
        return None
    return max(int(end) - int(position), 0)


class _UploadBody:
    """Request body that reads a path or a file object one chunk at a time.

    The upload read the whole input into ``bytes`` and kept that copy
    for ``len()``, so a file cost two to three times its size in memory. HTTPX
    iterates this object instead. It is a plain iterable, not a generator, so
    HTTPX can iterate it again: a path is reopened and a seekable file object
    is rewound, which is what the single 401 re-authentication and the
    stale-folder retry need. A stream that cannot seek can be sent once.

    Args:
        file: A path, or an open file object positioned where the upload starts.
    """

    def __init__(self, file: str | os.PathLike[str] | BinaryIO) -> None:
        self.sent = 0
        self._sends = 0
        self._path: Path | None = None
        self._file: Any = None
        self._start: Any = None
        if isinstance(file, str | os.PathLike):
            self._path = Path(file)
            self.size: int | None = self._path.stat().st_size
            return
        self._file = file
        self.size = _remaining_bytes(file)
        try:
            if file.seekable():
                self._start = file.tell()
        except (AttributeError, OSError, ValueError):
            self._start = None

    @property
    def replayable(self) -> bool:
        """Whether a second send would carry the same bytes as the first."""
        return self._path is not None or self._start is not None

    def _chunks(self, handle: Any) -> Iterator[bytes]:
        while True:
            chunk = handle.read(STREAM_CHUNK_BYTES)
            if not chunk:
                return
            if isinstance(chunk, str):
                chunk = chunk.encode()
            self.sent += len(chunk)
            yield bytes(chunk)

    def __iter__(self) -> Iterator[bytes]:
        # Loops rather than ``yield from`` so that ``__aiter__``, which cannot
        # delegate, stays a line-for-line twin.
        self.sent = 0
        self._sends += 1
        if self._path is not None:
            with self._path.open("rb") as handle:
                for chunk in self._chunks(handle):
                    yield chunk
            return
        if self._sends > 1:
            if self._start is None:
                raise DocumentRuntimeError(
                    "The upload stream cannot seek, so its body cannot be sent a second "
                    "time. Pass a path, a seekable file object, or bytes."
                )
            self._file.seek(self._start)
        for chunk in self._chunks(self._file):
            yield chunk


class _AsyncUploadBody(_UploadBody):
    """The streamed upload body an ``httpx2.AsyncClient`` sends.

    HTTPX treats any iterable ``content`` as a sync stream, which an async
    client refuses to send, so this subclass is async-iterable only. Like
    :class:`_UploadBody` it can be iterated again for a resend.

    Args:
        file: A path, or an open file object positioned where the upload starts.
    """

    __iter__ = None  # type: ignore[assignment]

    async def __aiter__(self) -> AsyncIterator[bytes]:
        # Each chunk is a read of at most STREAM_CHUNK_BYTES from a local file,
        # the same reads the sync body makes; no network I/O blocks the loop.
        self.sent = 0
        self._sends += 1
        if self._path is not None:
            with self._path.open("rb") as handle:
                for chunk in self._chunks(handle):
                    yield chunk
            return
        if self._sends > 1:
            if self._start is None:
                raise DocumentRuntimeError(
                    "The upload stream cannot seek, so its body cannot be sent a second "
                    "time. Pass a path, a seekable file object, or bytes."
                )
            self._file.seek(self._start)
        for chunk in self._chunks(self._file):
            yield chunk


def _upload_file_body(payload: bytes | _UploadBody) -> _FilesFile:
    """Wrap an upload body as the generated ``File`` the raw upload takes.

    ``File.payload`` is typed as a binary file, but the generated request sends
    it as ``content=`` unchanged: bytes as they are, and an ``_UploadBody``
    through its sync or async iterator, never as a synchronous file object
    that the async client would refuse.
    """
    return _FilesFile(payload=cast(BinaryIO, payload))


def _guess_content_type(name: str | None, provided: str | None) -> str:
    if provided:
        return provided
    if name:
        guessed, _encoding = mimetypes.guess_type(name)
        if guessed:
            return guessed
    return "application/octet-stream"


def _is_image_content_type(value: str | None) -> bool:
    return bool(value and value.startswith("image/"))


#: Rows requested per page when listing the files of a document or a child.
_FILE_PAGE_SIZE = 100


def _file_identity(item: object) -> str:
    return str(getattr(item, "id", ""))


def _image_files(items: Iterable[Any]) -> list[Any]:
    """Keep the files whose content type is an image, dropping repeated ids."""
    seen: set[str] = set()
    images: list[Any] = []
    for item in items:
        key = _file_identity(item)
        if key in seen or not _is_image_content_type(
            cast(str | None, getattr(item, "type_", None))
        ):
            continue
        seen.add(key)
        images.append(item)
    return images


def _require_stored_category(
    stored: object, *, requested: str, target: str, noun: str = "Image"
) -> None:
    """Raise when the service stored a file under another category.

    Args:
        stored: The file metadata the service returned after the attach.
        requested: The category the caller asked for.
        target: The document or child the file was attached to, for the message.
        noun: What the file is, for the message: ``"Image"`` or ``"File"``.

    Raises:
        DocumentOperationError: If the stored category differs from ``requested``.
    """
    # The attachments route stored every image as category
    # "Attachment" whatever was asked, and the SDK accepted it, so VI's image
    # gallery never showed an SDK-uploaded image. A category the service did not
    # keep is a failed upload, not a detail to log.
    category = getattr(stored, "category", UNSET)
    if isinstance(category, str) and category == requested:
        return
    file_id = _file_identity(stored)
    shown = f"category {category!r}" if isinstance(category, str) else "no category"
    raise DocumentRuntimeError(
        f"{noun} {file_id} on {target} was stored with {shown}, not the requested "
        f"category {requested!r}. The file is attached; delete it with "
        "images.delete or attachments.delete before retrying.",
        raw=stored,
    )


#: The category the Data Hub attachments route stores every file under.
_ATTACHMENT_CATEGORY = "Attachment"


def _is_attachment_file(item: object) -> bool:
    """Return whether a file belongs in ``attachments.list()``.

    A file filed under ``Attachment`` belongs there whatever its content type,
    as before. A file filed under any other category belongs there unless it is
    an image: an image filed under a category is what VI's image gallery shows
    and what ``images.list()`` returns.
    """
    category = getattr(item, "category", UNSET)
    if category == _ATTACHMENT_CATEGORY:
        return True
    return not _is_image_content_type(cast(str | None, getattr(item, "type_", None)))


def _attachment_files(items: Iterable[Any]) -> list[Any]:
    """Keep the files ``attachments.list()`` returns, dropping repeated ids."""
    seen: set[str] = set()
    kept: list[Any] = []
    for item in items:
        key = _file_identity(item)
        if key in seen or not _is_attachment_file(item):
            continue
        seen.add(key)
        kept.append(item)
    return kept


def _attachment_or_none(item: Any) -> Any:
    """Return ``item`` when it belongs in ``attachments.list()``, else ``None``."""
    if item is None or not _is_attachment_file(item):
        return None
    return item


def _attachment_id_value(value: AttachmentId) -> str:
    return str(value)


def _response_error_message(response: httpx2.Response, fallback: str) -> str:
    try:
        error = SasError.from_dict(response.json())
    except Exception:
        return fallback
    message = getattr(error, "message", UNSET)
    if message is not UNSET and isinstance(message, str) and message:
        return message
    return fallback


def _error_message(error: Any, fallback: str) -> str:
    message = getattr(error, "message", UNSET)
    if message is not UNSET and isinstance(message, str) and message:
        return message
    return fallback


def _folder_uri(folder: Folder) -> str | None:
    links = getattr(folder, "links", UNSET)
    if not isinstance(links, list):
        return None
    for link in cast(list[Any], links):
        if getattr(link, "rel", UNSET) != "self":
            continue
        uri = getattr(link, "uri", UNSET)
        if uri is not UNSET and isinstance(uri, str) and uri:
            return uri
    return None


def _folder_uri_from_reference(folder: Folder) -> str | None:
    uri = _folder_uri(folder)
    if uri:
        return uri
    folder_id = getattr(folder, "id", UNSET)
    if folder_id is not UNSET and isinstance(folder_id, str) and folder_id:
        return f"/folders/folders/{folder_id}"
    return None


def _file_content_location(uploaded: FileResource, *, file_id: str) -> str:
    links = getattr(uploaded, "links", UNSET)
    # The Files models carry their own `Unset` class, so a check against the
    # Data Hub one let an absent `links` through to the loop and raised TypeError.
    if isinstance(links, list):
        for link in cast(list[Any], links):
            if getattr(link, "rel", UNSET) != "content":
                continue
            uri = getattr(link, "uri", UNSET)
            if uri is not UNSET and isinstance(uri, str) and uri:
                return uri
    return f"/files/files/{file_id}/content"


def _build_attachment_file(
    *,
    file_id: str,
    name: str,
    content_type: str,
    size: int,
    location: str | None = None,
    category: str | None = None,
    description: str | None = None,
) -> AttachmentFile:
    """Build the attachment record that links a stored file to a document.

    Args:
        file_id: Identifier the Files service gave the stored file.
        name: Display and original name of the file.
        content_type: MIME type of the stored content.
        size: Number of bytes stored.
        location: Content URL; the Files service content route when omitted.
        category: File category, left unset when omitted.
        description: File description, left unset when omitted.

    Returns:
        The generated attachment payload.
    """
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


def _resolve_managed_upload_folder_uri(
    *,
    folders_api: FoldersAPI,
    upload_folder_path: str | None,
    upload_folder_uri: str | None,
    cache: dict[tuple[str | None, str | None], str] | None,
    context: str,
) -> str:
    return _resolve_upload_folder(
        folders_api=folders_api,
        upload_folder_path=upload_folder_path,
        upload_folder_uri=upload_folder_uri,
        cache=cache,
        context=context,
    )[0]


def _resolve_upload_folder(
    *,
    folders_api: FoldersAPI,
    upload_folder_path: str | None,
    upload_folder_uri: str | None,
    cache: dict[tuple[str | None, str | None], str] | None,
    context: str,
) -> tuple[str, bool]:
    """Resolve the upload folder URI and say whether it came from the cache."""
    if upload_folder_uri:
        return upload_folder_uri, False
    cache_key = (upload_folder_path, upload_folder_uri)
    if cache is not None:
        # Read under the lock; the unlocked check-then-set used to race
        # concurrent uploads into stale overwrites.
        with _UPLOAD_FOLDER_CACHE_LOCK:
            cached = cache.get(cache_key)
        if cached is not None:
            return cached, True
    if not upload_folder_path:
        raise DocumentRuntimeError(f"{context} requires an upload folder path or URI")
    # The network lookup deliberately happens outside the lock — duplicate
    # concurrent lookups are idempotent and preferable to holding a lock
    # across I/O.
    result = folders_api.get_folder_item(path=upload_folder_path)
    if not isinstance(result, Folder):
        raise DocumentRuntimeError(
            _error_message(result, f"Upload folder lookup failed for {context}")
        )
    folder_uri = _folder_uri_from_reference(result)
    if folder_uri is None:
        raise DocumentRuntimeError(
            f"Upload folder lookup for {context} did not return a folder URI"
        )
    if cache is not None:
        # First-writer-wins so concurrent resolvers agree on one URI.
        with _UPLOAD_FOLDER_CACHE_LOCK:
            return cache.setdefault(cache_key, folder_uri), False
    return folder_uri, False


async def _resolve_upload_folder_async(
    *,
    folders_api: FoldersAPI,
    upload_folder_path: str | None,
    upload_folder_uri: str | None,
    cache: dict[tuple[str | None, str | None], str] | None,
    context: str,
) -> tuple[str, bool]:
    """Asynchronously resolve the upload folder URI; see :func:`_resolve_upload_folder`."""
    if upload_folder_uri:
        return upload_folder_uri, False
    cache_key = (upload_folder_path, upload_folder_uri)
    if cache is not None:
        # Read under the lock; the unlocked check-then-set used to race
        # concurrent uploads into stale overwrites.
        with _UPLOAD_FOLDER_CACHE_LOCK:
            cached = cache.get(cache_key)
        if cached is not None:
            return cached, True
    if not upload_folder_path:
        raise DocumentRuntimeError(f"{context} requires an upload folder path or URI")
    # The network lookup deliberately happens outside the lock — duplicate
    # concurrent lookups are idempotent and preferable to holding a lock
    # across I/O.
    result = await folders_api.get_folder_item_async(path=upload_folder_path)
    if not isinstance(result, Folder):
        raise DocumentRuntimeError(
            _error_message(result, f"Upload folder lookup failed for {context}")
        )
    folder_uri = _folder_uri_from_reference(result)
    if folder_uri is None:
        raise DocumentRuntimeError(
            f"Upload folder lookup for {context} did not return a folder URI"
        )
    if cache is not None:
        # First-writer-wins so concurrent resolvers agree on one URI.
        with _UPLOAD_FOLDER_CACHE_LOCK:
            return cache.setdefault(cache_key, folder_uri), False
    return folder_uri, False


def _upload_file_resource_managed(
    *,
    files_client: Any,
    folders_api: FoldersAPI,
    file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
    name: str | None,
    content_type: str | None,
    upload_folder_path: str | None,
    upload_folder_uri: str | None,
    upload_folder_uri_cache: dict[tuple[str | None, str | None], str] | None,
    context: str,
) -> tuple[int, FileResource, str, str]:
    """Store one file in the upload folder and return its size, resource, name and type.

    The ``POST`` is not in the default ``retry_methods``, so a transport failure
    mid-body is raised, not resent.
    """
    payload: bytes | _UploadBody
    if isinstance(file, bytes | bytearray):
        payload = bytes(file)
        declared_size: int | None = len(payload)
    else:
        payload = _UploadBody(file)
        declared_size = payload.size
    file_name = name or _infer_file_name(file) or f"{uuid4()}"
    mime_type = _guess_content_type(file_name, content_type)
    storage_name = str(uuid4())
    parent_folder_uri, from_cache = _resolve_upload_folder(
        folders_api=folders_api,
        upload_folder_path=upload_folder_path,
        upload_folder_uri=upload_folder_uri,
        cache=upload_folder_uri_cache,
        context=context,
    )

    # HTTPX sends an iterable body chunked unless it is told the length.
    content_length = (
        str(declared_size)
        if declared_size is not None and not isinstance(payload, bytes)
        else _FILES_UNSET
    )

    def _post(folder_uri: str) -> httpx2.Response:
        # The upload went around the generated createNewFile by hand: it
        # overwrote the file's Content-Type with */* and could neither take a
        # binary body nor a Content-Length. The generator now fixes all three
        # (P-62 and fix_raw_upload_operation), and the reply's status is read
        # directly.
        return generated_reply(
            lambda: _create_file_op.sync_detailed(
                client=files_client,
                body=_upload_file_body(payload),
                parent_folder_uri=folder_uri,
                searchable=False,
                content_type=mime_type,
                content_disposition=f'attachment; filename="{storage_name}"',
                content_length=content_length,
            ),
            _files_errors,
        ).as_response()

    response = _post(parent_folder_uri)
    stale = from_cache and response.status_code in _STALE_FOLDER_STATUSES
    if stale and not (isinstance(payload, bytes) or payload.replayable):
        # The stream is spent and cannot rewind, so there is nothing to resend.
        # Dropping the entry still lets the caller's next upload find the folder.
        logger.warning(
            "%s: cached upload folder %s answered %s and the upload stream cannot "
            "be sent again; dropping the cache entry without a retry.",
            context,
            parent_folder_uri,
            response.status_code,
        )
        invalidate_upload_folder_cache(
            upload_folder_uri_cache, upload_folder_path=upload_folder_path
        )
    elif stale:
        # A folder moved or recreated on the tenant kept its old URI in
        # the cache, so every upload failed until the caller found
        # `forget_upload_folders()`. The service stored nothing on this 4xx, so
        # one resend to the re-resolved folder cannot duplicate the file. A URI
        # the lookup just returned, or one the caller passed, is not retried.
        logger.warning(
            "%s: cached upload folder %s answered %s; dropping the cache entry "
            "and resolving %r again (one retry).",
            context,
            parent_folder_uri,
            response.status_code,
            upload_folder_path,
        )
        invalidate_upload_folder_cache(
            upload_folder_uri_cache, upload_folder_path=upload_folder_path
        )
        parent_folder_uri, _ = _resolve_upload_folder(
            folders_api=folders_api,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
            cache=upload_folder_uri_cache,
            context=context,
        )
        response = _post(parent_folder_uri)
    if response.status_code != 201:
        # Carry the status and the server's fields instead of a bare message.
        raise _http_status_error(
            "document",
            f"{context} upload",
            status_code=response.status_code,
            content=response.content,
        )
    uploaded = FileResource.from_dict(response.json())
    uploaded_id = getattr(uploaded, "id", UNSET)
    if uploaded_id is UNSET or not isinstance(uploaded_id, str) or not uploaded_id:
        raise DocumentRuntimeError(f"{context} upload did not include a file id")
    if getattr(uploaded, "content_type", UNSET) is UNSET:
        uploaded.content_type = mime_type
    sent = len(payload) if isinstance(payload, bytes) else payload.sent
    if getattr(uploaded, "size", UNSET) is UNSET:
        uploaded.size = sent
    return sent, uploaded, file_name, mime_type


async def _upload_file_resource_managed_async(
    *,
    files_client: Any,
    folders_api: FoldersAPI,
    file: bytes | bytearray | str | os.PathLike[str] | BinaryIO,
    name: str | None,
    content_type: str | None,
    upload_folder_path: str | None,
    upload_folder_uri: str | None,
    upload_folder_uri_cache: dict[tuple[str | None, str | None], str] | None,
    context: str,
) -> tuple[int, FileResource, str, str]:
    """Asynchronously store one file; see :func:`_upload_file_resource_managed`.

    The ``POST`` is not in the default ``retry_methods``, so a transport failure
    mid-body is raised, not resent.
    """
    payload: bytes | _UploadBody
    if isinstance(file, bytes | bytearray):
        payload = bytes(file)
        declared_size: int | None = len(payload)
    else:
        payload = _AsyncUploadBody(file)
        declared_size = payload.size
    file_name = name or _infer_file_name(file) or f"{uuid4()}"
    mime_type = _guess_content_type(file_name, content_type)
    storage_name = str(uuid4())
    parent_folder_uri, from_cache = await _resolve_upload_folder_async(
        folders_api=folders_api,
        upload_folder_path=upload_folder_path,
        upload_folder_uri=upload_folder_uri,
        cache=upload_folder_uri_cache,
        context=context,
    )

    # HTTPX sends an iterable body chunked unless it is told the length.
    content_length = (
        str(declared_size)
        if declared_size is not None and not isinstance(payload, bytes)
        else _FILES_UNSET
    )

    async def _post(folder_uri: str) -> httpx2.Response:
        return (
            await generated_reply_async(
                lambda: _create_file_op.asyncio_detailed(
                    client=files_client,
                    body=_upload_file_body(payload),
                    parent_folder_uri=folder_uri,
                    searchable=False,
                    content_type=mime_type,
                    content_disposition=f'attachment; filename="{storage_name}"',
                    content_length=content_length,
                ),
                _files_errors,
            )
        ).as_response()

    response = await _post(parent_folder_uri)
    stale = from_cache and response.status_code in _STALE_FOLDER_STATUSES
    if stale and not (isinstance(payload, bytes) or payload.replayable):
        # The stream is spent and cannot rewind, so there is nothing to resend.
        # Dropping the entry still lets the caller's next upload find the folder.
        logger.warning(
            "%s: cached upload folder %s answered %s and the upload stream cannot "
            "be sent again; dropping the cache entry without a retry.",
            context,
            parent_folder_uri,
            response.status_code,
        )
        invalidate_upload_folder_cache(
            upload_folder_uri_cache, upload_folder_path=upload_folder_path
        )
    elif stale:
        # A folder moved or recreated on the tenant kept its old URI in
        # the cache, so every upload failed until the caller found
        # `forget_upload_folders()`. The service stored nothing on this 4xx, so
        # one resend to the re-resolved folder cannot duplicate the file. A URI
        # the lookup just returned, or one the caller passed, is not retried.
        logger.warning(
            "%s: cached upload folder %s answered %s; dropping the cache entry "
            "and resolving %r again (one retry).",
            context,
            parent_folder_uri,
            response.status_code,
            upload_folder_path,
        )
        invalidate_upload_folder_cache(
            upload_folder_uri_cache, upload_folder_path=upload_folder_path
        )
        parent_folder_uri, _ = await _resolve_upload_folder_async(
            folders_api=folders_api,
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
            cache=upload_folder_uri_cache,
            context=context,
        )
        response = await _post(parent_folder_uri)
    if response.status_code != 201:
        # Carry the status and the server's fields instead of a bare message.
        raise _http_status_error(
            "document",
            f"{context} upload",
            status_code=response.status_code,
            content=response.content,
        )
    uploaded = FileResource.from_dict(response.json())
    uploaded_id = getattr(uploaded, "id", UNSET)
    if uploaded_id is UNSET or not isinstance(uploaded_id, str) or not uploaded_id:
        raise DocumentRuntimeError(f"{context} upload did not include a file id")
    if getattr(uploaded, "content_type", UNSET) is UNSET:
        uploaded.content_type = mime_type
    sent = len(payload) if isinstance(payload, bytes) else payload.sent
    if getattr(uploaded, "size", UNSET) is UNSET:
        uploaded.size = sent
    return sent, uploaded, file_name, mime_type


__all__ = [
    "_error_message",
    "_folder_uri",
    "_guess_content_type",
    "_is_image_content_type",
]

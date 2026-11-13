# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: attachments stream in both directions.

An upload read the whole file into memory, even from an open file object, and
kept the copy for ``len()``. A download came back as one ``bytes`` from a fully
buffered response. Peak memory was two to three times the file, the ceiling was
the 1 GiB response budget, and N concurrent uploads held N full copies.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import os
import stat
import tracemalloc
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any, cast

import httpx2
import pytest

from sasvi._document_runtime_core import DocumentRuntime
from sasvi._document_runtime_metadata import DocumentRuntimeError
from sasvi._fsutil import POSIX_MODES
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.folders.models.folder import Folder
from sasvi._runtime import RetryingAsyncClient, RetryingClient
from sasvi.documents._managers import AttachmentsManager
from sasvi.errors import ResponseTooLargeError

FILE_ID = "11111111-2222-3333-4444-555555555555"
MIB = 1024 * 1024
PAYLOAD_BYTES = 5 * MIB
_BLOCK = bytes(range(256)) * 256  # 64 KiB
# A buffered transfer holds at least one full copy (5 MiB). A streamed one holds
# a few 256 KiB chunks plus the interpreter's noise.
PEAK_LIMIT = PAYLOAD_BYTES // 3

MODES = ["sync", "async"]


def _expected_digest(total: int = PAYLOAD_BYTES) -> str:
    digest = hashlib.sha256()
    for _ in range(total // len(_BLOCK)):
        digest.update(_BLOCK)
    return digest.hexdigest()


def _write_payload(path: Path) -> Path:
    with path.open("wb") as handle:
        for _ in range(PAYLOAD_BYTES // len(_BLOCK)):
            handle.write(_BLOCK)
    return path


class _CountingFilesTransport(httpx2.BaseTransport, httpx2.AsyncBaseTransport):
    """Reads the request body chunk by chunk. ``MockTransport`` would buffer it first."""

    def __init__(self) -> None:
        self.headers: list[httpx2.Headers] = []
        self.urls: list[httpx2.URL] = []
        self.received: list[int] = []
        self.digests: list[str] = []
        self.statuses: list[int] = []

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        digest = hashlib.sha256()
        received = 0
        for chunk in cast(Any, request.stream):
            received += len(chunk)
            digest.update(chunk)
        return self._answer(request, received, digest)

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        # The async upload sends an async body; reading it here, chunk by
        # chunk, is what proves it was streamed rather than buffered.
        digest = hashlib.sha256()
        received = 0
        async for chunk in cast(Any, request.stream):
            received += len(chunk)
            digest.update(chunk)
        return self._answer(request, received, digest)

    def _answer(self, request: httpx2.Request, received: int, digest: Any) -> httpx2.Response:
        self.headers.append(request.headers)
        self.urls.append(request.url)
        self.received.append(received)
        self.digests.append(digest.hexdigest())
        status = self.statuses.pop(0) if self.statuses else 201
        if status != 201:
            return httpx2.Response(status, json={"message": "folder not found"})
        return httpx2.Response(201, json={"id": FILE_ID, "name": "stored"})


class _LazyBody(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    """A response body that exists one block at a time."""

    def __init__(self, total: int) -> None:
        self._blocks = total // len(_BLOCK)

    def __iter__(self) -> Iterator[bytes]:
        for _ in range(self._blocks):
            yield _BLOCK

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for _ in range(self._blocks):
            yield _BLOCK


class _DownloadTransport(httpx2.BaseTransport, httpx2.AsyncBaseTransport):
    def __init__(self, *, status: int = 200, declare_length: bool = False) -> None:
        self.status = status
        self.declare_length = declare_length
        self.paths: list[str] = []
        self.requests: list[httpx2.Request] = []

    def _response(self, request: httpx2.Request) -> httpx2.Response:
        self.paths.append(request.url.path)
        self.requests.append(request)
        if self.status != 200:
            return httpx2.Response(self.status, json={"message": "no such file"})
        headers = {"Content-Type": "application/octet-stream"}
        if self.declare_length:
            headers["Content-Length"] = str(PAYLOAD_BYTES)
        return httpx2.Response(200, headers=headers, stream=_LazyBody(PAYLOAD_BYTES))

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        return self._response(request)

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        return self._response(request)


_POLICY: dict[str, Any] = {
    "max_retries": 0,
    "retry_statuses": frozenset({503}),
    "retry_methods": frozenset({"GET"}),
    "retry_backoff_seconds": 0.0,
}


class _GeneratedClient:
    def __init__(self, transport: Any, *, max_response_bytes: int | None = None) -> None:
        self._transport = transport
        self._max = max_response_bytes

    def get_httpx_client(self) -> httpx2.Client:
        return RetryingClient(
            transport=self._transport,
            base_url="https://t.example/svc",
            max_response_bytes=self._max,
            **_POLICY,
        )

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return RetryingAsyncClient(
            transport=self._transport,
            base_url="https://t.example/svc",
            max_response_bytes=self._max,
            **_POLICY,
        )


class _API:
    def __init__(self, transport: Any, *, max_response_bytes: int | None = None) -> None:
        self._client = _GeneratedClient(transport, max_response_bytes=max_response_bytes)

    def create_document_attachment(self, **kwargs: Any) -> Any:
        return kwargs["body"]

    def get_folder_item(self, **kwargs: Any) -> Folder:
        return Folder(id="folder-1")

    async def create_document_attachment_async(self, **kwargs: Any) -> Any:
        return self.create_document_attachment(**kwargs)

    async def get_folder_item_async(self, **kwargs: Any) -> Folder:
        return self.get_folder_item(**kwargs)


def _manager(
    *,
    files: Any = None,
    datahub: Any = None,
    max_response_bytes: int | None = None,
) -> AttachmentsManager:
    runtime = DocumentRuntime(
        datahub_api=cast(Any, _API(datahub, max_response_bytes=max_response_bytes)),
        document_type="case",
        document_id="c-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "c-1",
            "objectTypeName": "case",
            "fieldValues": {},
        }),
        files_api=cast(Any, _API(files)),
        folders_api=cast(Any, _API(None)),
    )
    return AttachmentsManager(runtime)


def _upload(mode: str, manager: AttachmentsManager, **kwargs: Any) -> Any:
    if mode == "async":
        return asyncio.run(manager.upload_async(**kwargs))
    return manager.upload(**kwargs)


def _peak(action: Any) -> tuple[Any, int]:
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        before = tracemalloc.get_traced_memory()[0]
        result = action()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return result, peak - before


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("source", ["path", "file-object"])
def test_upload_streams_a_file_without_holding_it(mode: str, source: str, tmp_path: Path) -> None:
    """A 5 MiB upload from disk peaks far below 5 MiB and arrives byte for byte."""
    path = _write_payload(tmp_path / "evidence.bin")
    transport = _CountingFilesTransport()
    manager = _manager(files=transport)

    def action() -> Any:
        if source == "path":
            return _upload(mode, manager, file=path)
        with path.open("rb") as handle:
            return _upload(mode, manager, file=handle)

    record, peak = _peak(action)

    assert peak < PEAK_LIMIT, f"upload peaked at {peak} bytes"
    assert transport.received == [PAYLOAD_BYTES]
    assert transport.digests == [_expected_digest()]
    assert transport.headers[0]["content-length"] == str(PAYLOAD_BYTES)
    assert "transfer-encoding" not in transport.headers[0]
    assert record.size == PAYLOAD_BYTES
    assert record.name == "evidence.bin"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("source", ["bytes", "path"])
def test_the_upload_is_the_generated_create_new_file_with_its_media_type(
    mode: str, source: str, tmp_path: Path
) -> None:
    """createNewFile overwrote the file's Content-Type with */* (patch P-62).

    The upload now runs through the generated operation, so this pins what
    reaches the wire: the file's own media type, the storage name, the folder,
    the searchable flag, and the bare path the spec writes as /files#rawUpload.
    """
    path = tmp_path / "scan.pdf"
    path.write_bytes(b"%PDF-1.7 tiny")
    transport = _CountingFilesTransport()

    _upload(
        mode,
        _manager(files=transport),
        file=path if source == "path" else path.read_bytes(),
        name="scan.pdf",
    )

    (headers,) = transport.headers
    (url,) = transport.urls
    assert headers["content-type"] == "application/pdf"
    assert headers["content-disposition"].startswith('attachment; filename="')
    assert headers["content-length"] == str(len(b"%PDF-1.7 tiny"))
    assert "transfer-encoding" not in headers
    assert url.path == "/svc/files"
    assert url.fragment == ""
    assert url.params["searchable"] == "false"
    assert url.params["parentFolderUri"]


@pytest.mark.parametrize("mode", MODES)
def test_upload_from_a_file_object_starts_at_its_position(mode: str, tmp_path: Path) -> None:
    """The bytes before the current position are not part of the upload."""
    path = tmp_path / "log.txt"
    path.write_bytes(b"skip-this|keep-this")
    transport = _CountingFilesTransport()
    with path.open("rb") as handle:
        handle.seek(10)
        record = _upload(mode, _manager(files=transport), file=handle)

    assert transport.received == [9]
    assert transport.headers[0]["content-length"] == "9"
    assert record.size == 9


class _Pipe(io.RawIOBase):
    """A readable that cannot seek and has no descriptor, like a socket wrapper."""

    def __init__(self, payload: bytes) -> None:
        self._inner = io.BytesIO(payload)

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return False

    def read(self, size: int = -1) -> bytes:
        return self._inner.read(size)


@pytest.mark.parametrize("mode", MODES)
def test_upload_from_an_unseekable_stream_counts_what_it_sent(mode: str) -> None:
    """With no size up front the body goes out chunked, and the record carries the count."""
    transport = _CountingFilesTransport()
    record = _upload(mode, _manager(files=transport), file=_Pipe(b"x" * 700_000), name="pipe.bin")

    assert transport.received == [700_000]
    assert "content-length" not in transport.headers[0]
    assert record.size == 700_000


@pytest.mark.parametrize("mode", MODES)
def test_upload_still_accepts_bytes(mode: str) -> None:
    transport = _CountingFilesTransport()
    record = _upload(mode, _manager(files=transport), file=b"plain bytes", name="a.txt")

    assert transport.received == [11]
    assert record.size == 11


@pytest.mark.parametrize("mode", MODES)
def test_stale_folder_retry_rewinds_a_seekable_upload(mode: str, tmp_path: Path) -> None:
    """The resend sends the whole file again, not the empty tail of a spent stream."""
    path = _write_payload(tmp_path / "evidence.bin")
    transport = _CountingFilesTransport()
    transport.statuses = [404, 201]
    manager = _manager(files=transport)
    manager._runtime.upload_folder_uri_cache[("/visual-investigator", None)] = "/folders/old"

    with path.open("rb") as handle:
        _upload(mode, manager, file=handle)

    assert transport.received == [PAYLOAD_BYTES, PAYLOAD_BYTES]
    assert transport.digests == [_expected_digest(), _expected_digest()]


@pytest.mark.parametrize("mode", MODES)
def test_stale_folder_retry_is_skipped_for_a_stream_that_cannot_rewind(mode: str) -> None:
    """A spent stream cannot be sent twice, so the 404 is raised and the cache still heals."""
    from sasvi.errors import SVIError

    transport = _CountingFilesTransport()
    transport.statuses = [404, 201]
    manager = _manager(files=transport)
    cache = manager._runtime.upload_folder_uri_cache
    cache[("/visual-investigator", None)] = "/folders/old"

    with pytest.raises(SVIError) as raised:
        _upload(mode, manager, file=_Pipe(b"x" * 1000), name="pipe.bin")

    assert getattr(raised.value, "status_code", None) == 404
    assert transport.received == [1000]
    assert cache == {}


def _collect(mode: str, manager: AttachmentsManager, **kwargs: Any) -> tuple[int, str, int]:
    """Drain ``iter_bytes`` and return (total, digest, largest chunk)."""
    digest = hashlib.sha256()
    total = 0
    largest = 0

    if mode == "async":

        async def drain() -> None:
            nonlocal total, largest
            async for chunk in manager.iter_bytes_async(attachment_id=FILE_ID, **kwargs):
                total += len(chunk)
                largest = max(largest, len(chunk))
                digest.update(chunk)

        asyncio.run(drain())
    else:
        for chunk in manager.iter_bytes(attachment_id=FILE_ID, **kwargs):
            total += len(chunk)
            largest = max(largest, len(chunk))
            digest.update(chunk)
    return total, digest.hexdigest(), largest


def _download_to(mode: str, manager: AttachmentsManager, path: Path, **kwargs: Any) -> Path:
    if mode == "async":
        return asyncio.run(manager.download_to_async(path, attachment_id=FILE_ID, **kwargs))
    return manager.download_to(path, attachment_id=FILE_ID, **kwargs)


@pytest.mark.parametrize("mode", MODES)
def test_iter_bytes_streams_the_attachment(mode: str) -> None:
    transport = _DownloadTransport()
    manager = _manager(datahub=transport)

    (total, digest, largest), peak = _peak(lambda: _collect(mode, manager, chunk_size=128 * 1024))

    assert peak < PEAK_LIMIT, f"download peaked at {peak} bytes"
    assert total == PAYLOAD_BYTES
    assert digest == _expected_digest()
    assert largest <= 128 * 1024
    assert transport.paths == [f"/svc/documents/case/c-1/files/{FILE_ID}/content"]


@pytest.mark.parametrize("mode", MODES)
def test_the_download_is_the_generated_operation_without_range_headers(mode: str) -> None:
    """The download streams through the generated getFileAssociatedWithObject.

    The spec gives its Range and If-Range header parameters the placeholder
    defaults "Range" and "If-Range", so the call passes UNSET for both.
    """
    transport = _DownloadTransport()
    _collect(mode, _manager(datahub=transport))

    (request,) = transport.requests
    assert request.method == "GET"
    assert "range" not in request.headers
    assert "ifrange" not in request.headers
    assert request.url.params.get("changeContentDisposition") == "false"


@pytest.mark.parametrize("mode", MODES)
def test_iter_bytes_enforces_the_response_budget_on_an_undeclared_body(mode: str) -> None:
    """A caller-side stream bypasses the counting loop in ``send``, so the iterator counts."""
    manager = _manager(datahub=_DownloadTransport(), max_response_bytes=MIB)
    seen = 0

    def drain() -> None:
        nonlocal seen
        if mode == "async":

            async def run() -> None:
                nonlocal seen
                async for chunk in manager.iter_bytes_async(attachment_id=FILE_ID):
                    seen += len(chunk)

            asyncio.run(run())
        else:
            for chunk in manager.iter_bytes(attachment_id=FILE_ID):
                seen += len(chunk)

    with pytest.raises(ResponseTooLargeError):
        drain()
    assert seen <= MIB


@pytest.mark.parametrize("mode", MODES)
def test_iter_bytes_rejects_a_declared_oversize_body_before_reading_it(mode: str) -> None:
    manager = _manager(datahub=_DownloadTransport(declare_length=True), max_response_bytes=MIB)

    with pytest.raises(ResponseTooLargeError, match="Content-Length"):
        _collect(mode, manager)


@pytest.mark.parametrize("mode", MODES)
def test_iter_bytes_reports_a_missing_attachment(mode: str) -> None:
    manager = _manager(datahub=_DownloadTransport(status=404))

    with pytest.raises(DocumentRuntimeError, match="was not found"):
        _collect(mode, manager)


@pytest.mark.parametrize("mode", MODES)
def test_download_to_writes_a_private_file_without_holding_it(mode: str, tmp_path: Path) -> None:
    target = tmp_path / "out.bin"
    target.write_bytes(b"old")
    os.chmod(target, 0o644)
    manager = _manager(datahub=_DownloadTransport())

    returned, peak = _peak(lambda: _download_to(mode, manager, target))

    assert returned == target
    assert peak < PEAK_LIMIT, f"download peaked at {peak} bytes"
    assert target.stat().st_size == PAYLOAD_BYTES
    assert hashlib.sha256(target.read_bytes()).hexdigest() == _expected_digest()
    if POSIX_MODES:
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out.bin"]


@pytest.mark.parametrize("mode", MODES)
def test_download_to_leaves_the_old_file_when_the_stream_fails(mode: str, tmp_path: Path) -> None:
    """The destination changes only after the last byte, and no temporary file stays behind."""
    target = tmp_path / "out.bin"
    target.write_bytes(b"complete earlier download")
    manager = _manager(datahub=_DownloadTransport(), max_response_bytes=MIB)

    with pytest.raises(ResponseTooLargeError):
        _download_to(mode, manager, target)

    assert target.read_bytes() == b"complete earlier download"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out.bin"]


@pytest.mark.parametrize("mode", MODES)
def test_download_to_replaces_the_name_not_a_hard_linked_inode(mode: str, tmp_path: Path) -> None:
    """The streamed writer replaces the name too: a planted hard link keeps its old content."""
    target = tmp_path / "out.bin"
    target.write_bytes(b"old")
    other_name = tmp_path / "planted"
    os.link(target, other_name)

    _download_to(mode, _manager(datahub=_DownloadTransport()), target)

    assert other_name.read_bytes() == b"old"
    assert target.stat().st_size == PAYLOAD_BYTES


@pytest.mark.parametrize("mode", MODES)
def test_download_to_refuses_a_symlink_and_an_existing_file_without_overwrite(
    mode: str, tmp_path: Path
) -> None:
    real = tmp_path / "real.bin"
    real.write_bytes(b"keep")
    link = tmp_path / "link.bin"
    link.symlink_to(real)
    manager = _manager(datahub=_DownloadTransport())

    with pytest.raises(OSError, match="symbolic link"):
        _download_to(mode, manager, link)
    with pytest.raises(FileExistsError):
        _download_to(mode, manager, real, overwrite=False)

    assert real.read_bytes() == b"keep"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["link.bin", "real.bin"]

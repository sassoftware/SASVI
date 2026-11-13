# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: upload cleanup on any exit, and a self-healing folder cache.

An upload stores the file first and attaches it to the document second. The
cleanup of the stored file sat in ``except Exception``, so Ctrl-C or a task
cancel between the two steps left the file in the managed folder with nothing
pointing at it. The upload-folder URI cache had no recovery either: once the
folder moved on the tenant, every upload answered 404 until the caller cleared
the cache by hand.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, cast

import httpx2
import pytest

from sasvi._document_runtime_children import ChildDocumentRuntime
from sasvi._document_runtime_core import DocumentRuntime
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.folders.models.folder import Folder
from sasvi.documents._managers import AttachmentsManager, ChildImagesManager
from sasvi.errors import SVIError

FILE_ID = "11111111-2222-3333-4444-555555555555"


class _Interrupt(BaseException):
    """Stands in for ``KeyboardInterrupt`` where the event loop would swallow the real one."""


class _FoldersAPI:
    def __init__(self, folder_ids: list[str] | None = None) -> None:
        self.calls = 0
        self._folder_ids = folder_ids or ["folder-1"]

    def get_folder_item(self, **kwargs: Any) -> Folder:
        folder_id = self._folder_ids[min(self.calls, len(self._folder_ids) - 1)]
        self.calls += 1
        return Folder(id=folder_id)

    async def get_folder_item_async(self, **kwargs: Any) -> Folder:
        return self.get_folder_item(**kwargs)


class _GeneratedClient:
    def __init__(self, handler: Any, base_url: str) -> None:
        transport = httpx2.MockTransport(handler)
        self._client = httpx2.Client(transport=transport, base_url=base_url)
        self._async_client = httpx2.AsyncClient(transport=transport, base_url=base_url)

    def get_httpx_client(self) -> httpx2.Client:
        return self._client

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return self._async_client


class _FilesAPI:
    def __init__(self, handler: Any) -> None:
        self._client = _GeneratedClient(handler, "https://t.example/files")


class _DatahubAPI:
    def __init__(self, *, attach_error: BaseException, cleanup_error: Exception | None) -> None:
        self.attach_error = attach_error
        self.cleanup_error = cleanup_error
        self.deleted: list[str] = []
        self._client = _GeneratedClient(self._child_attach, "https://t.example/svi-datahub")

    def _child_attach(self, request: httpx2.Request) -> httpx2.Response:
        raise self.attach_error

    def create_document_attachment(self, **kwargs: Any) -> Any:
        raise self.attach_error

    def __getattr__(self, name: str) -> Any:
        # A child attach is a parent write, so it fails on the first
        # Data Hub call the locked write makes, whichever that is.
        def fail(*args: Any, **kwargs: Any) -> Any:
            raise self.attach_error

        return fail

    def delete_detached_file(self, *, file_id: str) -> None:
        self.deleted.append(file_id)
        if self.cleanup_error is not None:
            raise self.cleanup_error

    async def delete_detached_file_async(self, *, file_id: str) -> None:
        self.delete_detached_file(file_id=file_id)


def _stored(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(201, json={"id": FILE_ID, "name": "stored"})


def _runtime(kind: str, datahub: _DatahubAPI, files: _FilesAPI, folders: _FoldersAPI) -> Any:
    if kind == "child":
        return ChildDocumentRuntime(
            datahub_api=cast(Any, datahub),
            parent_type="case",
            parent_id="c-1",
            child_type="note",
            child_id="n-1",
            snapshot=PlainDocument.from_dict({"id": "n-1", "fieldValues": {}}),
            files_api=cast(Any, files),
            folders_api=cast(Any, folders),
        )
    return DocumentRuntime(
        datahub_api=cast(Any, datahub),
        document_type="case",
        document_id="c-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "c-1",
            "objectTypeName": "case",
            "fieldValues": {},
        }),
        files_api=cast(Any, files),
        folders_api=cast(Any, folders),
    )


def _upload(kind: str, mode: str, runtime: Any, **kwargs: Any) -> Any:
    if kind == "child":
        if mode == "async":
            manager = ChildImagesManager(runtime)
            return asyncio.run(manager.upload_async(file=b"png", name="a.png", **kwargs))
        return runtime.upload_image(file=b"png", name="a.png", **kwargs)
    manager = AttachmentsManager(runtime)
    if mode == "async":
        return asyncio.run(manager.upload_async(file=b"data", name="a.txt", **kwargs))
    return manager.upload(file=b"data", name="a.txt", **kwargs)


_CASES = [("document", "sync"), ("document", "async"), ("child", "sync"), ("child", "async")]


@pytest.mark.parametrize(("kind", "mode"), _CASES)
@pytest.mark.parametrize("interrupt", [KeyboardInterrupt, asyncio.CancelledError, _Interrupt])
def test_interrupted_attach_still_deletes_the_stored_file(
    kind: str, mode: str, interrupt: type[BaseException]
) -> None:
    """A non-``Exception`` exit from the attach step must not leave the file behind."""
    if mode == "async" and interrupt is not _Interrupt:
        pytest.skip("the event loop intercepts this type before the caller sees it")
    datahub = _DatahubAPI(attach_error=interrupt(), cleanup_error=None)
    runtime = _runtime(kind, datahub, _FilesAPI(_stored), _FoldersAPI())

    with pytest.raises(interrupt):
        _upload(kind, mode, runtime)

    assert datahub.deleted == [FILE_ID]


@pytest.mark.parametrize(("kind", "mode"), _CASES)
def test_cleanup_failure_does_not_mask_the_attach_error(
    kind: str, mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """The caller sees the attach error; the cleanup error goes to a WARNING with the file id."""
    attach_error = _Interrupt("attach interrupted")
    datahub = _DatahubAPI(attach_error=attach_error, cleanup_error=RuntimeError("cleanup down"))
    runtime = _runtime(kind, datahub, _FilesAPI(_stored), _FoldersAPI())

    with caplog.at_level(logging.WARNING), pytest.raises(_Interrupt) as raised:
        _upload(kind, mode, runtime)

    assert raised.value is attach_error
    assert datahub.deleted == [FILE_ID]
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any(FILE_ID in message and "cleanup down" in message for message in warnings)


class _FolderMoved:
    """Files service that rejects the old folder URI and accepts the new one."""

    def __init__(self, *, status: int, accept: str | None) -> None:
        self.status = status
        self.accept = accept
        self.seen: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        folder = request.url.params["parentFolderUri"]
        self.seen.append(folder)
        if folder == self.accept:
            return httpx2.Response(201, json={"id": FILE_ID, "name": "stored"})
        return httpx2.Response(self.status, json={"message": "folder not found"})


class _AttachOK(_DatahubAPI):
    def __init__(self) -> None:
        super().__init__(attach_error=_Interrupt(), cleanup_error=None)

    def create_document_attachment(self, **kwargs: Any) -> Any:
        return kwargs["body"]

    async def create_document_attachment_async(self, **kwargs: Any) -> Any:
        return kwargs["body"]


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("status", [404, 409])
def test_stale_cached_folder_is_re_resolved_once(
    mode: str, status: int, caplog: pytest.LogCaptureFixture
) -> None:
    """Cached URI answers 4xx, the cache entry drops, the lookup runs again, the POST succeeds."""
    files = _FolderMoved(status=status, accept="/folders/folders/new")
    folders = _FoldersAPI(["new"])
    runtime = _runtime("document", _AttachOK(), _FilesAPI(files), folders)
    runtime.upload_folder_uri_cache[("/visual-investigator", None)] = "/folders/folders/old"

    with caplog.at_level(logging.WARNING):
        _upload("document", mode, runtime)

    assert files.seen == ["/folders/folders/old", "/folders/folders/new"]
    assert folders.calls == 1
    assert runtime.upload_folder_uri_cache == {
        ("/visual-investigator", None): "/folders/folders/new"
    }
    assert any("/folders/folders/old" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_second_folder_failure_raises_after_one_retry(mode: str) -> None:
    """The retry happens at most once, then the typed error carries the status."""
    files = _FolderMoved(status=404, accept=None)
    folders = _FoldersAPI(["new"])
    runtime = _runtime("document", _AttachOK(), _FilesAPI(files), folders)
    runtime.upload_folder_uri_cache[("/visual-investigator", None)] = "/folders/folders/old"

    with pytest.raises(SVIError) as raised:
        _upload("document", mode, runtime)

    assert getattr(raised.value, "status_code", None) == 404
    assert files.seen == ["/folders/folders/old", "/folders/folders/new"]
    assert folders.calls == 1


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_freshly_resolved_folder_is_not_retried(mode: str) -> None:
    """A 404 on a URI the lookup just returned is the real answer, so there is no retry."""
    files = _FolderMoved(status=404, accept=None)
    folders = _FoldersAPI(["new"])
    runtime = _runtime("document", _AttachOK(), _FilesAPI(files), folders)

    with pytest.raises(SVIError):
        _upload("document", mode, runtime)

    assert files.seen == ["/folders/folders/new"]
    assert folders.calls == 1


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_explicit_folder_uri_is_never_retried(mode: str) -> None:
    """The caller chose the URI, so the SDK does not swap it for another folder."""
    files = _FolderMoved(status=404, accept="/folders/folders/new")
    folders = _FoldersAPI(["new"])
    runtime = _runtime("document", _AttachOK(), _FilesAPI(files), folders)

    with pytest.raises(SVIError):
        _upload("document", mode, runtime, upload_folder_uri="/folders/folders/explicit")

    assert files.seen == ["/folders/folders/explicit"]
    assert folders.calls == 0

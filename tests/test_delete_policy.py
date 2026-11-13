# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: one fail-closed delete policy for files.

An attachment or image delete on a document answered a 412 by resending the
DELETE without ``If-Match`` and logging a WARNING, so a stale
handle still removed a file another writer had just changed. A child image
delete raised ``DocumentConflictError`` on the same 412. Every file
delete now sends the ETag it read, raises ``DocumentConflictError`` on a 412,
and never sends a second DELETE without ``If-Match``.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx2
import pytest

from sasvi.documents import ChildDocument
from sasvi.errors import DocumentConflictError
from tests.test_document_runtime import _child_delete_runtime
from tests.test_image_categories import (
    DOC,
    IMAGE_ATTACHMENT,
    TEXT_ATTACHMENT,
    UI_PHOTO,
    _file,
    _Tenant,
)

MODES = ["sync", "async"]
CHILD_IMAGE = "66666666-6666-6666-6666-666666666666"


class _StaleTenant(_Tenant):
    """Answers every guarded DELETE with 412, as a tenant does for a stale ETag."""

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "DELETE" and "If-Match" in request.headers:
            self.requests.append(request)
            return httpx2.Response(412, json={"httpStatusCode": 412, "message": "stale"})
        return super().handler(request)


def _deletes(tenant: _Tenant) -> list[httpx2.Request]:
    return [request for request in tenant.requests if request.method == "DELETE"]


def _delete(manager: Any, mode: str, file_id: str) -> None:
    if mode == "sync":
        manager.delete(attachment_id=file_id)
    else:
        asyncio.run(manager.delete_async(attachment_id=file_id))


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("manager", "file_id"),
    [
        ("attachments", TEXT_ATTACHMENT),
        ("images", IMAGE_ATTACHMENT),
        ("images", UI_PHOTO),
    ],
    ids=["attachment", "image-attachment", "gallery-image"],
)
def test_a_412_on_a_document_file_delete_raises_and_is_not_resent(
    mode: str, manager: str, file_id: str, caplog: pytest.LogCaptureFixture
) -> None:
    tenant = _StaleTenant()
    tenant.seed(_file(TEXT_ATTACHMENT, category="Attachment", type_="text/plain"), b"notes")
    tenant.seed(_file(IMAGE_ATTACHMENT, category="Attachment", type_="image/png"))
    tenant.seed(_file(UI_PHOTO, category="photo", type_="image/jpeg"))
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    with caplog.at_level(logging.WARNING), pytest.raises(DocumentConflictError) as raised:
        _delete(getattr(document, manager), mode, file_id)

    assert raised.value.status_code == 412
    (delete,) = _deletes(tenant)
    assert delete.url.path == f"{DOC}/files/{file_id}"
    assert delete.headers["If-Match"] == '"e1"'
    assert file_id in tenant.files
    assert not any("without If-Match" in record.message for record in caplog.records)


@pytest.mark.parametrize("mode", MODES)
def test_a_document_file_delete_sends_the_etag_it_read(mode: str) -> None:
    tenant = _Tenant()
    tenant.seed(_file(TEXT_ATTACHMENT, category="Attachment", type_="text/plain"), b"notes")
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    _delete(document.attachments, mode, TEXT_ATTACHMENT)

    (delete,) = _deletes(tenant)
    assert delete.headers["If-Match"] == '"e1"'
    assert TEXT_ATTACHMENT not in tenant.files


def test_a_412_on_a_child_image_delete_raises_and_is_not_resent(
    caplog: pytest.LogCaptureFixture,
) -> None:
    runtime, client = _child_delete_runtime(lambda api: httpx2.Response(412))
    child = ChildDocument(runtime)

    with caplog.at_level(logging.WARNING), pytest.raises(DocumentConflictError) as raised:
        child.images.delete(attachment_id=CHILD_IMAGE)

    assert raised.value.status_code == 412
    deletes = [call for call in client.calls if call[0] == "delete"]
    assert [headers for _, _, headers in deletes] == [{"If-Match": '"3"'}]
    assert not any("without If-Match" in record.message for record in caplog.records)


def test_a_child_image_delete_without_an_etag_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def remove(api: Any) -> httpx2.Response:
        api.child_attachments[("note type", "child/1")] = []
        return httpx2.Response(204)

    runtime, client = _child_delete_runtime(remove)
    original = client.request

    def no_etag(method: str, url: str, **kwargs: Any) -> httpx2.Response:
        if method == "head":
            client.calls.append((method, url, {}))
            return httpx2.Response(200)
        return original(method, url, **kwargs)

    client.request = no_etag  # type: ignore[method-assign]
    with caplog.at_level(logging.WARNING, logger="sasvi._document_runtime_children"):
        runtime.delete_image(attachment_id=CHILD_IMAGE)

    deletes = [call for call in client.calls if call[0] == "delete"]
    assert [headers for _, _, headers in deletes] == [{}]
    assert any("without If-Match" in record.message for record in caplog.records)


# The HEAD and both DELETE routes run through the generated operations.


class _FailingTenant(_Tenant):
    """Answers every DELETE with 500, on both routes."""

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "DELETE":
            self.requests.append(request)
            return httpx2.Response(500, json={"httpStatusCode": 500, "message": "boom"})
        return super().handler(request)


@pytest.mark.parametrize("mode", MODES)
def test_the_etag_head_sends_no_extracted_content_flag(mode: str) -> None:
    """The generated HEAD defaults includeExtractedContent to false; the SDK leaves it out."""
    tenant = _Tenant()
    tenant.seed(_file(TEXT_ATTACHMENT, category="Attachment", type_="text/plain"), b"notes")
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    _delete(document.attachments, mode, TEXT_ATTACHMENT)

    (head,) = [request for request in tenant.requests if request.method == "HEAD"]
    assert head.url.path == f"{DOC}/files/{TEXT_ATTACHMENT}"
    assert "includeExtractedContent" not in head.url.params


@pytest.mark.parametrize("mode", MODES)
def test_a_server_error_is_not_a_delete_with_unexpected_statuses_off(mode: str) -> None:
    """With the flag off an undocumented 500 parses to None; the status is read instead."""
    from sasvi import SVIClient
    from sasvi.auth import StaticTokenProvider
    from sasvi.errors import DocumentOperationError

    tenant = _FailingTenant()
    tenant.seed(_file(TEXT_ATTACHMENT, category="Attachment", type_="text/plain"), b"notes")
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        max_retries=0,
        raise_on_unexpected_status=False,
        sync_httpx_args={"transport": httpx2.MockTransport(tenant.handler)},
        async_httpx_args={"transport": httpx2.MockTransport(tenant.handler)},
    )
    document = client.documents.get(entity_type_name="person", document_id="p1")

    with pytest.raises(DocumentOperationError, match="returned 500"):
        _delete(document.attachments, mode, TEXT_ATTACHMENT)

    assert [request.url.path.rsplit("/", 2)[-2] for request in _deletes(tenant)] == [
        "files",
        "attachments",
    ]
    assert all(request.headers["If-Match"] == '"e1"' for request in _deletes(tenant))
    assert TEXT_ATTACHMENT in tenant.files

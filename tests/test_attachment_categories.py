# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: an attachment keeps the category it was uploaded with.

``attachments.upload(category="evidence")`` posted to the Data Hub attachments
route, which ignores the category and stores every file as ``Attachment``, so
the category was lost without a word. A category other than ``Attachment`` now
goes through the documented files route, as image uploads do, and the
stored category is checked. ``attachments.list()`` and ``get()`` see such a
file, so the upload's own record can be listed, read and deleted.

The fake tenant is the one ``test_image_categories`` uses: the attachments route forces
category ``Attachment`` and lists only those files; the files route keeps the
category and lists every file.
"""

from __future__ import annotations

import asyncio
import io
import json
from typing import Any

import httpx2
import pytest

from sasvi.errors import DocumentOperationError
from tests.test_image_categories import (
    DOC,
    IMAGE_ATTACHMENT,
    NEW_ID,
    TEXT_ATTACHMENT,
    UI_PHOTO,
    _file,
    _Tenant,
)

MODES = ["sync", "async"]
PDF_EVIDENCE = "22222222-0000-0000-0000-000000000004"


class _TextTenant(_Tenant):
    """The tenant, but the Files service stores a text file, not an image."""

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        response = super().handler(request)
        if request.url.path == "/files/files" and request.method == "POST":
            return httpx2.Response(
                201,
                json={"id": NEW_ID, "name": "notes.txt", "contentType": "text/plain", "size": 5},
            )
        return response


def _document(tenant: _Tenant) -> Any:
    return tenant.client().documents.get(entity_type_name="person", document_id="p1")


def _upload(document: Any, mode: str, file: Any = b"notes", **kwargs: Any) -> Any:
    kwargs.setdefault("name", "notes.txt")
    if mode == "sync":
        return document.attachments.upload(file=file, **kwargs)
    return asyncio.run(document.attachments.upload_async(file=file, **kwargs))


def _listed(document: Any, mode: str) -> set[str]:
    if mode == "sync":
        return {str(item.id) for item in document.attachments.list()}
    return {str(item.id) for item in asyncio.run(document.attachments.list_async())}


@pytest.mark.parametrize("mode", MODES)
def test_an_attachment_category_is_kept(mode: str) -> None:
    tenant = _Tenant()
    document = _document(tenant)

    record = _upload(document, mode, category="evidence")

    (create,) = tenant.sent("POST", f"{DOC}/files")
    body = json.loads(create.content)
    assert body["category"] == "evidence"
    assert body["id"] == NEW_ID
    assert tenant.sent("POST", f"{DOC}/attachments") == []
    assert record.category == "evidence"
    assert tenant.detached_deletes == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("category", [None, "Attachment"])
def test_no_category_or_attachment_keeps_the_attachments_route(
    mode: str, category: str | None
) -> None:
    tenant = _Tenant()
    document = _document(tenant)

    record = _upload(document, mode, category=category)

    assert len(tenant.sent("POST", f"{DOC}/attachments")) == 1
    assert tenant.sent("POST", f"{DOC}/files") == []
    assert record.category == "Attachment"


@pytest.mark.parametrize("mode", MODES)
def test_a_category_the_service_did_not_keep_fails_the_upload(mode: str) -> None:
    tenant = _Tenant(keep_category=False)
    document = _document(tenant)

    with pytest.raises(DocumentOperationError, match="'Attachment', not the requested") as raised:
        _upload(document, mode, category="evidence")

    assert str(raised.value).startswith(f"File {NEW_ID}")
    assert getattr(raised.value.raw, "category", None) == "Attachment"
    # The file is attached; the stored file is not deleted from under it.
    assert NEW_ID in tenant.files
    assert tenant.detached_deletes == []


@pytest.mark.parametrize("mode", MODES)
def test_a_refused_category_deletes_the_stored_file(mode: str) -> None:
    tenant = _Tenant(refuse_category=True)
    document = _document(tenant)

    with pytest.raises(DocumentOperationError, match="does not exist"):
        _upload(document, mode, category="nope")

    # The stored file is cleaned up when the attach fails.
    assert tenant.detached_deletes == [NEW_ID]


@pytest.mark.parametrize("mode", MODES)
def test_a_file_object_is_streamed_with_a_category(mode: str) -> None:
    tenant = _Tenant()
    document = _document(tenant)
    stream = io.BytesIO(b"streamed evidence")

    record = _upload(document, mode, file=stream, category="evidence")

    # The stream reaches the Files service intact.
    assert b"streamed evidence" in tenant.contents[NEW_ID]
    assert record.category == "evidence"


@pytest.mark.parametrize("mode", MODES)
def test_attachments_list_includes_other_categories_but_not_gallery_images(
    mode: str,
) -> None:
    tenant = _Tenant()
    tenant.seed(_file(UI_PHOTO, category="photo", type_="image/jpeg"))
    tenant.seed(_file(IMAGE_ATTACHMENT, category="Attachment", type_="image/png"))
    tenant.seed(_file(TEXT_ATTACHMENT, category="Attachment", type_="text/plain"), b"notes")
    tenant.seed(_file(PDF_EVIDENCE, category="evidence", type_="application/pdf"), b"%PDF")
    document = _document(tenant)

    assert _listed(document, mode) == {IMAGE_ATTACHMENT, TEXT_ATTACHMENT, PDF_EVIDENCE}
    # images.list keeps its own rule: every image, whatever its category.
    assert {str(item.id) for item in document.images.list()} == {UI_PHOTO, IMAGE_ATTACHMENT}


@pytest.mark.parametrize("mode", MODES)
def test_an_uploaded_categorised_attachment_can_be_listed_read_and_deleted(
    mode: str,
) -> None:
    tenant = _TextTenant()
    document = _document(tenant)

    if mode == "sync":
        _upload(document, mode, category="evidence")
        listed = {str(item.id) for item in document.attachments.list()}
        found = document.attachments.get(attachment_id=NEW_ID)
        document.attachments.delete(attachment_id=NEW_ID)
        gone = document.attachments.get(attachment_id=NEW_ID)
    else:

        async def run() -> tuple[Any, ...]:
            # One event loop: the async client's connections belong to it.
            await document.attachments.upload_async(
                file=b"notes", name="notes.txt", category="evidence"
            )
            rows = await document.attachments.list_async()
            before = await document.attachments.get_async(attachment_id=NEW_ID)
            await document.attachments.delete_async(attachment_id=NEW_ID)
            after = await document.attachments.get_async(attachment_id=NEW_ID)
            return {str(item.id) for item in rows}, before, after

        listed, found, gone = asyncio.run(run())
    assert listed == {NEW_ID}
    assert found is not None and found.category == "evidence"
    assert NEW_ID not in tenant.files
    assert gone is None


@pytest.mark.parametrize("mode", MODES)
def test_attachments_get_does_not_return_a_gallery_image(mode: str) -> None:
    tenant = _Tenant()
    tenant.seed(_file(UI_PHOTO, category="photo", type_="image/jpeg"))
    document = _document(tenant)

    if mode == "sync":
        assert document.attachments.get(attachment_id=UI_PHOTO) is None
    else:
        assert asyncio.run(document.attachments.get_async(attachment_id=UI_PHOTO)) is None
    assert document.images.get(attachment_id=UI_PHOTO) is not None

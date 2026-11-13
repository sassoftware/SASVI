# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: images keep their image category.

``images.upload(category="photo")`` attached the file through the Data Hub
attachments route. The service ignores the category there and stores every file
as category ``Attachment``, and the SDK accepted that, so VI's image gallery
never showed an SDK-uploaded image. ``images.list()`` filtered the attachments
listing, which leaves out every image filed under an image category, so an
image uploaded by VI's UI was never listed either.

The fake service here behaves like the live one did on 2026-10-20: the
attachments route forces category ``Attachment`` and lists only those files;
the documented files route keeps the category and lists every file.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._document_runtime_children import ChildDocumentRuntime
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.file import File as AttachmentFile
from sasvi.auth import StaticTokenProvider
from sasvi.documents import ChildDocument
from sasvi.errors import DocumentOperationError
from tests.test_insights import FakeDatahubAPI, FakeFilesAPI, FakeFoldersAPI

PNG = b"\x89PNG\r\n\x1a\nimage"
NEW_ID = "11111111-2222-3333-4444-555555555555"
UI_PHOTO = "22222222-0000-0000-0000-000000000001"
IMAGE_ATTACHMENT = "22222222-0000-0000-0000-000000000002"
TEXT_ATTACHMENT = "22222222-0000-0000-0000-000000000003"
DOC = "/svi-datahub/documents/person/p1"

MODES = ["sync", "async"]


def _file(file_id: str, *, category: str, type_: str, name: str = "f") -> dict[str, Any]:
    return {
        "id": file_id,
        "name": name,
        "originalName": name,
        "category": category,
        "type": type_,
        "size": 5,
        "location": f"/files/files/{file_id}/content",
    }


class _Tenant:
    """A Data Hub that files attachments and image-category files the way VI does."""

    def __init__(self, *, keep_category: bool = True, refuse_category: bool = False) -> None:
        self.keep_category = keep_category
        self.refuse_category = refuse_category
        self.files: dict[str, dict[str, Any]] = {}
        self.contents: dict[str, bytes] = {}
        self.requests: list[httpx2.Request] = []
        self.detached_deletes: list[str] = []

    def seed(self, record: dict[str, Any], content: bytes = PNG) -> None:
        self.files[record["id"]] = record
        self.contents[record["id"]] = content

    def _page(self, request: httpx2.Request, rows: list[dict[str, Any]]) -> httpx2.Response:
        start = int(request.url.params.get("start", "0"))
        limit = int(request.url.params.get("limit", "10"))
        return httpx2.Response(200, json={"items": rows[start : start + limit], "count": len(rows)})

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        path, method = request.url.path, request.method
        if path == DOC and method == "GET":
            return httpx2.Response(
                200, json={"objectTypeName": "person", "id": "p1", "fieldValues": {}}
            )
        if path.startswith("/folders/"):
            return httpx2.Response(
                200,
                json={
                    "id": "f1",
                    "name": "upload",
                    "links": [{"rel": "self", "uri": "/folders/folders/f1", "method": "GET"}],
                },
            )
        if path == "/files/files" and method == "POST":
            self.contents[NEW_ID] = request.content
            return httpx2.Response(
                201, json={"id": NEW_ID, "name": "a.png", "contentType": "image/png", "size": 5}
            )
        if path == f"/svi-datahub/files/{NEW_ID}" and method == "DELETE":
            self.detached_deletes.append(NEW_ID)
            return httpx2.Response(204)
        if path == f"{DOC}/files" and method == "POST":
            body = json.loads(request.content)
            if self.refuse_category:
                return httpx2.Response(
                    400,
                    json={
                        "httpStatusCode": 400,
                        "message": f'The file category "{body["category"]}" does not exist.',
                    },
                )
            if not self.keep_category:
                body["category"] = "Attachment"
            self.files[body["id"]] = body
            return httpx2.Response(201, json=body)
        if path == f"{DOC}/attachments" and method == "POST":
            body = json.loads(request.content)
            body["category"] = "Attachment"
            self.files[body["id"]] = body
            return httpx2.Response(201, json=body)
        if path == f"{DOC}/files" and method == "GET":
            return self._page(request, list(self.files.values()))
        if path == f"{DOC}/attachments" and method == "GET":
            rows = [row for row in self.files.values() if row["category"] == "Attachment"]
            return httpx2.Response(200, json={"items": rows, "count": len(rows)})
        if path.startswith(f"{DOC}/files/"):
            parts = path[len(f"{DOC}/files/") :].split("/")
            file_id = parts[0]
            if file_id not in self.files:
                return httpx2.Response(404, json={"httpStatusCode": 404, "message": "not found"})
            if parts[1:] == ["content"]:
                return httpx2.Response(
                    200,
                    content=self.contents[file_id],
                    headers={"Content-Type": "application/octet-stream"},
                )
            if method == "HEAD":
                return httpx2.Response(200, headers={"ETag": '"e1"'})
            if method == "DELETE":
                del self.files[file_id]
                return httpx2.Response(204)
            return httpx2.Response(200, json=self.files[file_id])
        return httpx2.Response(404, json={"httpStatusCode": 404, "message": f"no route {path}"})

    def client(self) -> SVIClient:
        return SVIClient(
            base_url="https://viya.example.test",
            auth=StaticTokenProvider("token"),
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(self.handler)},
            async_httpx_args={"transport": httpx2.MockTransport(self.handler)},
        )

    def sent(self, method: str, path: str) -> list[httpx2.Request]:
        return [r for r in self.requests if r.method == method and r.url.path == path]


def _upload(document: Any, mode: str, **kwargs: Any) -> Any:
    if mode == "sync":
        return document.images.upload(file=PNG, name="a.png", **kwargs)
    return asyncio.run(document.images.upload_async(file=PNG, name="a.png", **kwargs))


@pytest.mark.parametrize("mode", MODES)
def test_an_image_upload_files_the_image_under_its_category(mode: str) -> None:
    tenant = _Tenant()
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    image = _upload(document, mode, category="photo")

    (create,) = tenant.sent("POST", f"{DOC}/files")
    body = json.loads(create.content)
    assert body["category"] == "photo"
    assert body["id"] == NEW_ID
    assert body["type"] == "image/png"
    assert tenant.sent("POST", f"{DOC}/attachments") == []
    assert image.category == "photo"
    assert tenant.detached_deletes == []


def test_an_image_from_vi_and_one_from_the_sdk_are_both_listed() -> None:
    tenant = _Tenant()
    tenant.seed(_file(UI_PHOTO, category="photo", type_="image/jpeg", name="ui.jpg"))
    tenant.seed(_file(IMAGE_ATTACHMENT, category="Attachment", type_="image/png"))
    tenant.seed(_file(TEXT_ATTACHMENT, category="Attachment", type_="text/plain"), b"notes")
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")
    _upload(document, "sync", category="photo")

    listed = {str(image.id): image.category for image in document.images.list()}
    assert listed == {
        UI_PHOTO: "photo",
        NEW_ID: "photo",
        IMAGE_ATTACHMENT: "Attachment",
    }
    # Attachments keep their behaviour: only category "Attachment", any content type.
    attachments = {str(item.id) for item in document.attachments.list()}
    assert attachments == {IMAGE_ATTACHMENT, TEXT_ATTACHMENT}


@pytest.mark.parametrize("mode", MODES)
def test_an_image_category_file_can_be_read_downloaded_and_deleted(mode: str) -> None:
    tenant = _Tenant()
    tenant.seed(_file(UI_PHOTO, category="photo", type_="image/jpeg"))
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    found = document.images.get(attachment_id=UI_PHOTO)
    assert found is not None and found.category == "photo"
    if mode == "sync":
        assert document.images.download(attachment_id=UI_PHOTO) == PNG
        document.images.delete(attachment_id=UI_PHOTO)
    else:

        async def run() -> bytes:
            # One event loop: the async client's connections belong to it.
            downloaded = await document.images.download_async(attachment_id=UI_PHOTO)
            await document.images.delete_async(attachment_id=UI_PHOTO)
            return downloaded

        assert asyncio.run(run()) == PNG

    (delete,) = tenant.sent("DELETE", f"{DOC}/files/{UI_PHOTO}")
    assert delete.headers["If-Match"] == '"e1"'
    assert UI_PHOTO not in tenant.files
    assert document.images.get(attachment_id=UI_PHOTO) is None


def test_the_files_listing_is_walked_past_the_first_page() -> None:
    tenant = _Tenant()
    for index in range(130):
        file_id = f"33333333-0000-0000-0000-{index:012d}"
        tenant.seed(_file(file_id, category="photo", type_="image/png"))
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    assert len(document.images.list()) == 130
    pages = tenant.sent("GET", f"{DOC}/files")
    assert [r.url.params["start"] for r in pages] == ["0", "100"]


@pytest.mark.parametrize("mode", MODES)
def test_a_category_the_service_did_not_keep_fails_the_upload(mode: str) -> None:
    tenant = _Tenant(keep_category=False)
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    with pytest.raises(DocumentOperationError, match="'Attachment', not the requested") as raised:
        _upload(document, mode, category="photo")

    assert "'photo'" in str(raised.value)
    assert getattr(raised.value.raw, "category", None) == "Attachment"
    # The image is attached; the stored file is not deleted from under it.
    assert NEW_ID in tenant.files
    assert tenant.detached_deletes == []


@pytest.mark.parametrize("mode", MODES)
def test_a_refused_category_deletes_the_stored_file(mode: str) -> None:
    tenant = _Tenant(refuse_category=True)
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    with pytest.raises(DocumentOperationError, match="does not exist"):
        _upload(document, mode, category="nope")

    # The stored file is cleaned up when the attach fails.
    assert tenant.detached_deletes == [NEW_ID]


def test_an_image_without_a_category_is_still_an_attachment() -> None:
    tenant = _Tenant()
    document = tenant.client().documents.get(entity_type_name="person", document_id="p1")

    image = _upload(document, "sync")

    assert len(tenant.sent("POST", f"{DOC}/attachments")) == 1
    assert tenant.sent("POST", f"{DOC}/files") == []
    assert image.category == "Attachment"
    assert [str(item.id) for item in document.images.list()] == [NEW_ID]


# --- child documents -------------------------------------------------------


def _child(api: FakeDatahubAPI) -> ChildDocument:
    api.field_values["person_address"] = [{"id": "child-1", "fieldValues": {}}]
    runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="child-1",
        snapshot=PlainDocument.from_dict({"id": "child-1", "fieldValues": {}}),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    return ChildDocument(runtime)


def test_a_child_image_keeps_its_category_and_is_listed() -> None:
    api = FakeDatahubAPI()
    child = _child(api)

    image = child.images.upload(file=PNG, name="a.png", content_type="image/png", category="photo")

    assert image.category == "photo"
    assert [item.category for item in child.images.list()] == ["photo"]


def test_a_child_image_stored_under_another_category_fails_the_upload() -> None:
    api = FakeDatahubAPI()
    original = api._apply_child_file_operations

    def downgrade() -> None:
        original()
        for files in api.child_attachments.values():
            for item in files:
                item.category = "Attachment"

    api._apply_child_file_operations = downgrade  # type: ignore[method-assign]
    child = _child(api)

    with pytest.raises(DocumentOperationError, match="not the requested category 'photo'"):
        child.images.upload(file=PNG, name="a.png", content_type="image/png", category="photo")
    # The image is attached, so its stored file is kept.
    assert not any(name == "delete_detached_file" for name, _ in api.calls)


def test_the_child_files_listing_is_walked_past_the_first_page() -> None:
    api = FakeDatahubAPI()
    api.child_attachments[("person_address", "child-1")] = [
        AttachmentFile.from_dict(
            _file(f"44444444-0000-0000-0000-{index:012d}", category="photo", type_="image/png")
        )
        for index in range(105)
    ]
    child = _child(api)

    assert len(child.images.list()) == 105
    starts = [kw["start"] for name, kw in api.calls if name == "get_child_document_files"]
    assert starts == [0, 100]

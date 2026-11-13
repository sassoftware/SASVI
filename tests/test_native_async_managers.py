# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The document managers' async methods are native and keep the sync wire contract.

``comments.create_async``, the attachment and image writes, the condition and
relationship reads, every insight and workspace call and the sheet copy used to
run the sync method in a worker thread. A cancelled task could not stop the
request, and every call held a thread. They now await the async runtime. Each
test here runs the same scenario through the sync method and its async twin and
checks the requests both send: the lock window and ``If-Match`` of a sheet
write, the ETag guard of an attachment delete, and the error paths.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import httpx2
import pytest

from sasvi._document_runtime_children import ChildDocumentRuntime
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.file import File as AttachmentFile
from sasvi._generated.datahub.types import Response
from sasvi._generated.sand.models.graph import Graph
from sasvi._relationship_types import RelationshipTypesService
from sasvi.documents import ChildDocument
from sasvi.errors import (
    AdminNotFoundError,
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
)
from sasvi.insights import InsightUpdate
from tests.test_document_sheet_copy import _CopyAPI
from tests.test_insights import (
    FakeDatahubAPI,
    FakeFilesAPI,
    FakeFoldersAPI,
    FakeHTTPXClient,
    FakeSandAPI,
    _make_sheet,
    client_document,
)

MODES = ["sync", "async"]
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8


def _run(mode: str, sync_call: Callable[[], Any], async_call: Callable[[], Awaitable[Any]]) -> Any:
    if mode == "sync":
        return sync_call()
    return asyncio.run(cast(Any, async_call)())


def _suffix(mode: str) -> str:
    return "_async" if mode == "async" else ""


@pytest.fixture
def no_threads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any call that would bridge to a worker thread."""

    def refuse(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError(f"asyncio.to_thread was called with {args[:1]}")

    monkeypatch.setattr(asyncio, "to_thread", refuse)


class _Wire:
    """Records the raw requests the runtime sends; a test can queue answers per method."""

    def __init__(self, api: FakeDatahubAPI) -> None:
        self.api = api
        self.sent: list[tuple[str, str, dict[str, str]]] = []
        self.answers: dict[str, list[httpx2.Response]] = {}
        self.base_url = httpx2.URL("https://viya.example.test/svi-datahub")

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        method = method.lower()
        headers = dict(kwargs.get("headers") or {})
        self.sent.append((method, url, headers))
        if method == "patch":
            self.api.calls.append(("patch", headers))
        queued = self.answers.get(method)
        if queued:
            return queued.pop(0)
        recorded = len(self.api.calls)
        response = FakeHTTPXClient(self.api).request(method, url, **kwargs)
        # The fake builds its answer from its own reads; they are not requests.
        del self.api.calls[recorded:]
        return response

    def of(self, method: str) -> list[tuple[str, dict[str, str]]]:
        return [(url, headers) for sent, url, headers in self.sent if sent == method]


class _AsyncWire:
    def __init__(self, wire: _Wire) -> None:
        self._wire = wire
        self.base_url = wire.base_url

    async def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        content = kwargs.get("content")
        if content is not None and hasattr(content, "__aiter__"):
            kwargs["content"] = b"".join([chunk async for chunk in content])
        return self._wire.request(method, url, **kwargs)


def _wired(api: FakeDatahubAPI) -> _Wire:
    wire = _Wire(api)
    api._client = type(
        "GeneratedClient",
        (),
        {
            "raise_on_unexpected_status": False,
            "get_httpx_client": lambda _self: wire,
            "get_async_httpx_client": lambda _self: _AsyncWire(wire),
        },
    )()
    return wire


def _lock_window(api: FakeDatahubAPI, mode: str) -> list[str]:
    """The lock-protocol calls in order; the async fakes also record the sync name they reuse."""
    s = _suffix(mode)
    wanted = {
        f"create_document_lock{s}",
        f"headers_for_document_detailed{s}",
        f"get_document{s}",
        "patch",
        f"delete_document_lock{s}",
    }
    return [name for name, _ in api.calls if name in wanted]


def _expected_window(mode: str, *, patches: int = 1) -> list[str]:
    s = _suffix(mode)
    return [
        f"create_document_lock{s}",
        f"headers_for_document_detailed{s}",
        f"get_document{s}",
        *(["patch"] * patches),
        f"delete_document_lock{s}",
    ]


def _sheet_api() -> FakeDatahubAPI:
    return FakeDatahubAPI(
        sheets=[
            _make_sheet(sheet_id=11, name="Notes", type_="NOTESHEET", tab_order=0),
            _make_sheet(sheet_id=12, name="Canvas", type_="WORKSHEET", tab_order=1),
        ]
    )


SHEET_WRITES: dict[str, tuple[Callable[[Any], Any], Callable[[Any], Awaitable[Any]]]] = {
    "insights.create": (
        lambda doc: doc.insights.create(name="New"),
        lambda doc: doc.insights.create_async(name="New"),
    ),
    "insights.update": (
        lambda doc: doc.insights.update(insight_id=11, insight=InsightUpdate(name="Renamed")),
        lambda doc: doc.insights.update_async(insight_id=11, insight=InsightUpdate(name="Renamed")),
    ),
    "insights.delete": (
        lambda doc: doc.insights.delete(insight_id=11),
        lambda doc: doc.insights.delete_async(insight_id=11),
    ),
    "workspaces.create": (
        lambda doc: doc.workspaces.create(name="Board"),
        lambda doc: doc.workspaces.create_async(name="Board"),
    ),
    "workspaces.delete": (
        lambda doc: doc.workspaces.delete(workspace_id=12),
        lambda doc: doc.workspaces.delete_async(workspace_id=12),
    ),
}


def _sheet_write(mode: str, name: str, document: Any) -> Any:
    sync_call, async_call = SHEET_WRITES[name]
    return _run(mode, lambda: sync_call(document), lambda: async_call(document))


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("write", SHEET_WRITES, ids=list(SHEET_WRITES))
def test_a_sheet_write_runs_inside_one_lock_window_with_if_match(write: str, mode: str) -> None:
    api = _sheet_api()
    document = client_document(api)
    wire = _wired(api)
    api.calls.clear()

    _sheet_write(mode, write, document)

    assert _lock_window(api, mode) == _expected_window(mode)
    ((_url, headers),) = wire.of("patch")
    assert headers.get("If-Match") == '"etag-1"'


@pytest.mark.parametrize("mode", MODES)
def test_the_sheet_writes_land_as_the_sync_ones_do(mode: str) -> None:
    api = _sheet_api()
    document = client_document(api)

    created = _sheet_write(mode, "insights.create", document)
    _sheet_write(mode, "insights.update", document)
    board = _sheet_write(mode, "workspaces.create", document)
    _sheet_write(mode, "workspaces.delete", document)

    assert created.name == "New" and board.name == "Board"
    names = {str(sheet.name) for sheet in api.sheets}
    # workspaces.delete removed the original canvas (12); the new board stays.
    assert names == {"Renamed", "New", "Board"}
    listed = _run(
        mode,
        lambda: (document.insights.list(), document.workspaces.list()),
        lambda: _both(document.insights.list_async(), document.workspaces.list_async()),
    )
    assert sorted(item.name for item in listed[0]) == ["New", "Renamed"]
    assert [item.name for item in listed[1]] == ["Board"]
    fetched = _run(
        mode,
        lambda: document.insights.get(insight_id=11),
        lambda: document.insights.get_async(insight_id=11),
    )
    assert fetched is not None and fetched.name == "Renamed"
    missing = _run(
        mode,
        lambda: document.workspaces.get(workspace_id=12),
        lambda: document.workspaces.get_async(workspace_id=12),
    )
    assert missing is None


async def _both(first: Awaitable[Any], second: Awaitable[Any]) -> tuple[Any, Any]:
    return await first, await second


@pytest.mark.parametrize("mode", MODES)
def test_a_412_on_a_sheet_write_retries_once_without_if_match_inside_the_lock(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    api = _sheet_api()
    document = client_document(api)
    wire = _wired(api)
    wire.answers["patch"] = [httpx2.Response(412, json={"message": "stale"})]
    api.calls.clear()

    with caplog.at_level(logging.WARNING):
        _sheet_write(mode, "insights.create", document)

    assert _lock_window(api, mode) == _expected_window(mode, patches=2)
    assert [headers.get("If-Match") for _url, headers in wire.of("patch")] == ['"etag-1"', None]
    assert any("without" in record.getMessage() for record in caplog.records)


@pytest.mark.parametrize("mode", MODES)
def test_a_failed_sheet_write_releases_the_lock_and_keeps_its_own_error(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    api = _sheet_api()
    document = client_document(api)
    wire = _wired(api)
    wire.answers["patch"] = [httpx2.Response(500, json={"message": "boom"})]

    def unlock_fails(**kwargs: Any) -> None:
        api.calls.append(("delete_document_lock", kwargs))
        raise RuntimeError("unlock down")

    async def unlock_fails_async(**kwargs: Any) -> None:
        api.calls.append(("delete_document_lock_async", kwargs))
        raise RuntimeError("unlock down")

    api.delete_document_lock = unlock_fails  # type: ignore[method-assign]
    api.delete_document_lock_async = unlock_fails_async  # type: ignore[method-assign]
    api.calls.clear()

    with caplog.at_level(logging.WARNING), pytest.raises(DocumentOperationError) as raised:
        _sheet_write(mode, "insights.delete", document)

    assert raised.value.status_code == 500
    assert _lock_window(api, mode) == _expected_window(mode)
    assert any("unlock down" in record.getMessage() for record in caplog.records)
    assert {str(sheet.name) for sheet in api.sheets} == {"Notes", "Canvas"}


@pytest.mark.parametrize("mode", MODES)
def test_a_colleagues_sheet_saved_before_the_lock_survives_the_write(mode: str) -> None:
    """The async path reads the sheets under the lock too, not before it."""
    api = _sheet_api()
    document = client_document(api)
    colleague = _make_sheet(sheet_id=99, name="COLLEAGUE", type_="NOTESHEET", tab_order=2)
    take_lock = api.create_document_lock
    take_lock_async = api.create_document_lock_async

    def lock(**kwargs: Any) -> Any:
        api.sheets.insert(0, colleague)
        return take_lock(**kwargs)

    async def lock_async(**kwargs: Any) -> Any:
        api.sheets.insert(0, colleague)
        return await take_lock_async(**kwargs)

    api.create_document_lock = lock  # type: ignore[method-assign]
    api.create_document_lock_async = lock_async  # type: ignore[method-assign]

    _sheet_write(mode, "insights.delete", document)

    assert [str(sheet.name) for sheet in api.sheets] == ["COLLEAGUE", "Canvas"]


@pytest.mark.parametrize("mode", MODES)
def test_a_missing_sheet_is_refused_before_anything_is_written(mode: str) -> None:
    api = _sheet_api()
    document = client_document(api)
    wire = _wired(api)

    with pytest.raises(DocumentOperationError):
        _run(
            mode,
            lambda: document.insights.delete(insight_id=404),
            lambda: document.insights.delete_async(insight_id=404),
        )

    assert wire.of("patch") == []


def _workspace_api() -> tuple[FakeDatahubAPI, FakeSandAPI]:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=51,
                name="Workspace",
                type_="WORKSHEET",
                cells=[
                    {
                        "id": 52,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [
                            {"type": "alerts", "id": "alert-1", "uniqueId": "alerts#alert-1"},
                            {"type": "supplier", "id": "S-1", "uniqueId": "supplier#S-1"},
                        ],
                    }
                ],
            )
        ]
    )
    sand = FakeSandAPI(
        Graph.from_dict({
            "vertices": [
                {"id": "alert-1", "type": "alerts", "label": "Alert 1"},
                {"id": "S-1", "type": "supplier", "label": "Supplier 1"},
            ],
            "edges": [
                {
                    "id": "edge-1",
                    "type": "social_link",
                    "label": "Related",
                    "endpoints": [
                        {"id": "alert-1", "type": "alerts"},
                        {"id": "S-1", "type": "supplier"},
                    ],
                }
            ],
        })
    )
    return api, sand


@pytest.mark.parametrize("mode", MODES)
def test_a_workspace_read_hydrates_its_graph_through_the_matching_search(mode: str) -> None:
    api, sand = _workspace_api()
    document = client_document(api, sand_api=sand)

    workspace = _run(
        mode,
        lambda: document.workspaces.get(workspace_id=51),
        lambda: document.workspaces.get_async(workspace_id=51),
    )

    assert workspace is not None
    assert len(workspace.nodes.list()) == 2
    assert len(workspace.relationships.list()) == 1
    assert [name for name, _ in sand.calls] == [f"graph_search{_suffix(mode)}"]


@pytest.mark.parametrize("mode", MODES)
def test_a_failed_graph_search_returns_the_workspace_without_its_graph(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    from sasvi.errors import SearchOperationError

    api, sand = _workspace_api()

    def fail(**kwargs: Any) -> Any:
        raise SearchOperationError("search down")

    async def fail_async(**kwargs: Any) -> Any:
        raise SearchOperationError("search down")

    sand.graph_search = fail  # type: ignore[method-assign]
    sand.graph_search_async = fail_async  # type: ignore[method-assign]
    document = client_document(api, sand_api=sand)

    with caplog.at_level(logging.WARNING):
        listed = _run(
            mode, lambda: document.workspaces.list(), lambda: document.workspaces.list_async()
        )

    assert [item.name for item in listed] == ["Workspace"]
    assert any("search down" in record.getMessage() for record in caplog.records)


@pytest.mark.parametrize("mode", MODES)
def test_copy_from_reads_and_copies_without_a_thread(mode: str, no_threads: None) -> None:
    api = _CopyAPI()
    document = client_document(api)

    copied = _run(
        mode,
        lambda: document.insights.copy_from(("investigation", "source-1"), insight_ids=[10]),
        lambda: document.insights.copy_from_async(("investigation", "source-1"), insight_ids=[10]),
    )

    assert [item.name for item in copied] == ["Src Notes"]
    s = _suffix(mode)
    names = [name for name, _ in api.calls]
    assert f"create_sheets_copies{s}" in names
    # Source check, before and after listings: three sheet reads either way.
    assert names.count(f"get_sheets{s}") == 3


# -- attachments, images ---------------------------------------------------


def _seeded_attachment(api: FakeDatahubAPI, *, image: bool = False) -> str:
    file_id = str(uuid4())
    api.attachments.append(
        AttachmentFile.from_dict({
            "id": file_id,
            "name": "a.png" if image else "a.txt",
            "category": "Attachment",
            "type": "image/png" if image else "text/plain",
            "size": 4,
            "location": f"/files/files/{file_id}/content",
        })
    )
    api.attachment_contents[file_id] = PNG if image else b"data"
    return file_id


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("source", ["bytes", "path"])
def test_an_attachment_upload_stores_and_attaches_the_file(
    mode: str, source: str, tmp_path: Path
) -> None:
    api = FakeDatahubAPI()
    document = client_document(api)
    file: Any = b"evidence"
    if source == "path":
        file = tmp_path / "evidence.txt"
        file.write_bytes(b"evidence")

    record = _run(
        mode,
        lambda: document.attachments.upload(file=file, name="evidence.txt"),
        lambda: document.attachments.upload_async(file=file, name="evidence.txt"),
    )

    assert record.name == "evidence.txt"
    assert api.attachment_contents[str(record.id)] == b"evidence"
    assert [name for name, _ in api.calls if name.startswith("create_document_attachment")][0] == (
        f"create_document_attachment{_suffix(mode)}"
    )


@pytest.mark.parametrize("mode", MODES)
def test_an_attachment_delete_carries_the_etag(mode: str) -> None:
    api = FakeDatahubAPI()
    file_id = _seeded_attachment(api)
    document = client_document(api)
    wire = _wired(api)

    _run(
        mode,
        lambda: document.attachments.delete(attachment_id=file_id),
        lambda: document.attachments.delete_async(attachment_id=file_id),
    )

    ((url, headers),) = wire.of("delete")
    assert url.endswith(f"/files/{file_id}")
    assert headers == {"If-Match": '"file-etag-1"'}
    assert api.attachments == []


@pytest.mark.parametrize("mode", MODES)
def test_an_attachment_delete_fails_closed_on_412(mode: str) -> None:
    api = FakeDatahubAPI()
    file_id = _seeded_attachment(api)
    document = client_document(api)
    wire = _wired(api)
    wire.answers["delete"] = [httpx2.Response(412, json={"message": "changed"})]

    with pytest.raises(DocumentConflictError):
        _run(
            mode,
            lambda: document.attachments.delete(attachment_id=file_id),
            lambda: document.attachments.delete_async(attachment_id=file_id),
        )

    assert len(wire.of("delete")) == 1
    assert len(api.attachments) == 1


@pytest.mark.parametrize("mode", MODES)
def test_an_attachment_that_stays_listed_is_reported(mode: str) -> None:
    api = FakeDatahubAPI()
    file_id = _seeded_attachment(api)
    document = client_document(api)
    wire = _wired(api)
    # Both routes acknowledge the delete, but the file never goes away.
    wire.answers["delete"] = [httpx2.Response(204), httpx2.Response(204)]
    runtime = document._runtime
    original = runtime._wait_for_attachment_absent
    original_async = runtime._wait_for_attachment_absent_async
    runtime._wait_for_attachment_absent = lambda **kwargs: original(
        **kwargs, timeout_seconds=0.0, interval_seconds=0.0
    )

    async def wait_async(**kwargs: Any) -> bool:
        return await original_async(**kwargs, timeout_seconds=0.0, interval_seconds=0.0)

    runtime._wait_for_attachment_absent_async = wait_async

    with pytest.raises(DocumentOperationError, match="remained visible"):
        _run(
            mode,
            lambda: document.attachments.delete(attachment_id=file_id),
            lambda: document.attachments.delete_async(attachment_id=file_id),
        )

    assert len(wire.of("delete")) == 2


@pytest.mark.parametrize("mode", MODES)
def test_the_image_round_trip_matches_the_sync_one(mode: str) -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    async def flow_async() -> tuple[Any, ...]:
        image = await document.images.upload_async(file=PNG, name="a.png", category="photo")
        listed = await document.images.list_async()
        found = await document.images.get_async(attachment_id=image.id)
        content = await document.images.download_async(attachment_id=image.id)
        await document.images.delete_async(attachment_id=image.id)
        gone = await document.images.get_async(attachment_id=image.id)
        return image, listed, found, content, gone

    def flow() -> tuple[Any, ...]:
        image = document.images.upload(file=PNG, name="a.png", category="photo")
        listed = document.images.list()
        found = document.images.get(attachment_id=image.id)
        content = document.images.download(attachment_id=image.id)
        document.images.delete(attachment_id=image.id)
        gone = document.images.get(attachment_id=image.id)
        return image, listed, found, content, gone

    image, listed, found, content, gone = _run(mode, flow, flow_async)

    assert image.category == "photo"
    assert [str(item.id) for item in listed] == [str(image.id)]
    assert found is not None and found.category == "photo"
    assert content == PNG
    assert gone is None
    assert f"create_file_and_associate_with_object{_suffix(mode)}" in [n for n, _ in api.calls]


@pytest.mark.parametrize("mode", MODES)
def test_a_missing_image_is_reported_as_not_found(mode: str) -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    for sync_call, async_call in (
        (
            lambda: document.images.download(attachment_id="nope"),
            lambda: document.images.download_async(attachment_id="nope"),
        ),
        (
            lambda: document.images.delete(attachment_id="nope"),
            lambda: document.images.delete_async(attachment_id="nope"),
        ),
    ):
        with pytest.raises(DocumentNotFoundError):
            _run(mode, sync_call, async_call)
    assert (
        _run(
            mode,
            lambda: document.images.get(attachment_id="nope"),
            lambda: document.images.get_async(attachment_id="nope"),
        )
        is None
    )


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


@pytest.mark.parametrize("mode", MODES)
def test_the_child_image_round_trip_matches_the_sync_one(mode: str) -> None:
    api = FakeDatahubAPI()
    child = _child(api)

    async def flow_async() -> tuple[Any, ...]:
        image = await child.images.upload_async(file=PNG, name="a.png", category="photo")
        listed = await child.images.list_async()
        found = await child.images.get_async(attachment_id=image.id)
        content = await child.images.download_async(attachment_id=image.id)
        await child.images.delete_async(attachment_id=image.id)
        gone = await child.images.get_async(attachment_id=image.id)
        return image, listed, found, content, gone

    def flow() -> tuple[Any, ...]:
        image = child.images.upload(file=PNG, name="a.png", category="photo")
        listed = child.images.list()
        found = child.images.get(attachment_id=image.id)
        content = child.images.download(attachment_id=image.id)
        child.images.delete(attachment_id=image.id)
        gone = child.images.get(attachment_id=image.id)
        return image, listed, found, content, gone

    image, listed, found, content, gone = _run(mode, flow, flow_async)

    assert image.category == "photo"
    assert [str(item.id) for item in listed] == [str(image.id)]
    assert found is not None
    assert content == PNG
    assert gone is None
    s = _suffix(mode)
    names = [name for name, _ in api.calls]
    # The attach is a locked write of the parent.
    assert f"create_document_lock{s}" in names and f"delete_document_lock{s}" in names


@pytest.mark.parametrize("mode", MODES)
def test_a_child_image_delete_fails_closed_on_412(mode: str) -> None:
    api = FakeDatahubAPI()
    child = _child(api)
    image = child.images.upload(file=PNG, name="a.png", category="photo")
    wire = _wired(api)
    wire.answers["delete"] = [httpx2.Response(412, json={"message": "changed"})]

    with pytest.raises(DocumentConflictError):
        _run(
            mode,
            lambda: child.images.delete(attachment_id=image.id),
            lambda: child.images.delete_async(attachment_id=image.id),
        )

    ((_url, headers),) = wire.of("delete")
    assert headers == {"If-Match": '"file-etag-1"'}


@pytest.mark.parametrize("mode", MODES)
def test_a_child_image_upload_refuses_a_non_image_before_storing(mode: str) -> None:
    api = FakeDatahubAPI()
    child = _child(api)

    with pytest.raises(DocumentOperationError, match="image content type"):
        _run(
            mode,
            lambda: child.images.upload(file=b"x", name="a.txt", content_type="text/plain"),
            lambda: child.images.upload_async(file=b"x", name="a.txt", content_type="text/plain"),
        )

    assert not [name for name, _ in api.calls if name.startswith("get_folder_item")]


# -- comments, conditions, relationships -----------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_a_comment_create_returns_the_refreshed_list(mode: str) -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    comments = _run(
        mode,
        lambda: document.comments.create(text="Looked at it", category="GENERAL"),
        lambda: document.comments.create_async(text="Looked at it", category="GENERAL"),
    )

    assert [comment.detail for comment in comments] == ["Looked at it"]
    assert f"create_document_comment{_suffix(mode)}" in [name for name, _ in api.calls]


def _condition_api() -> FakeDatahubAPI:
    api = FakeDatahubAPI()

    def stored_object(**kwargs: Any) -> EntityType:
        return EntityType.from_dict({
            "name": kwargs["name"],
            "type": "MANAGED",
            "fields": [],
            "styles": [
                {"id": "style-1", "conditionId": "cond-1", "evaluationOrder": 0},
                {"id": "style-2", "conditionId": "cond-2", "evaluationOrder": 1},
            ],
        })

    async def stored_object_async(**kwargs: Any) -> EntityType:
        return stored_object(**kwargs)

    def evaluations(**kwargs: Any) -> dict[str, Any]:
        api.calls.append(("create_condition_evaluations", kwargs))
        requests = kwargs["body"].to_dict()["requests"]
        return {
            "responses": [
                {"requested": request, "result": request["conditionId"] == "cond-1"}
                for request in requests
            ]
        }

    async def evaluations_async(**kwargs: Any) -> dict[str, Any]:
        api.calls.append(("create_condition_evaluations_async", kwargs))
        return evaluations(**kwargs)

    api.get_stored_object_by_name = stored_object  # type: ignore[method-assign]
    api.get_stored_object_by_name_async = stored_object_async  # type: ignore[method-assign]
    api.create_condition_evaluations = evaluations  # type: ignore[attr-defined]
    api.create_condition_evaluations_async = evaluations_async  # type: ignore[attr-defined]
    return api


@pytest.mark.parametrize("mode", MODES)
def test_conditions_are_listed_and_evaluated(mode: str) -> None:
    api = _condition_api()
    document = client_document(api)

    listed = _run(mode, lambda: document.conditions.list(), document.conditions.list_async)
    every = _run(mode, lambda: document.conditions.evaluate(), document.conditions.evaluate_async)
    some = _run(
        mode,
        lambda: document.conditions.evaluate(condition_ids=["cond-2"]),
        lambda: document.conditions.evaluate_async(condition_ids=["cond-2"]),
    )
    none = _run(
        mode,
        lambda: document.conditions.evaluate(condition_ids=["other"]),
        lambda: document.conditions.evaluate_async(condition_ids=["other"]),
    )

    assert [item.condition_id for item in listed] == ["cond-1", "cond-2"]
    assert [(item.condition_id, item.result) for item in every] == [
        ("cond-1", True),
        ("cond-2", False),
    ]
    assert [item.condition_id for item in some] == ["cond-2"]
    assert none == []
    s = _suffix(mode)
    assert len([n for n, _ in api.calls if n == f"create_condition_evaluations{s}"]) == 2


def _relationship_api() -> FakeDatahubAPI:
    api = FakeDatahubAPI()
    counts = SimpleNamespace(
        items=[
            SimpleNamespace(
                relationship_name="email",
                from_entity_type_name="alerts",
                relationship_qualified_name="alerts__email",
                link_count=2,
            ),
            SimpleNamespace(
                relationship_name="ignored",
                from_entity_type_name="alerts",
                relationship_qualified_name="alerts__ignored",
                link_count=0,
            ),
        ]
    )

    def links(**kwargs: Any) -> Response[Any]:
        api.calls.append(("get_relationship_link_or_links_detailed", kwargs))
        return Response(
            status_code=200,
            content=json.dumps({"items": [{"id": "rel-1"}, {"id": "rel-2"}]}).encode("utf-8"),
            headers={},
            parsed=None,
        )

    async def links_async(**kwargs: Any) -> Response[Any]:
        api.calls.append(("get_relationship_link_or_links_detailed_async", kwargs))
        return links(**kwargs)

    async def counts_async(**kwargs: Any) -> Any:
        return counts

    api.get_count_links = lambda **kwargs: counts  # type: ignore[attr-defined]
    api.get_count_links_async = counts_async  # type: ignore[attr-defined]
    api.get_relationship_link_or_links_detailed = links  # type: ignore[attr-defined]
    api.get_relationship_link_or_links_detailed_async = links_async  # type: ignore[attr-defined]
    return api


@pytest.mark.parametrize("mode", MODES)
def test_relationship_links_are_listed_and_sliced(mode: str) -> None:
    api = _relationship_api()
    document = client_document(api)

    listed = _run(mode, lambda: document.relationships.list(), document.relationships.list_async)
    sliced = _run(
        mode,
        lambda: document.relationships.list(start=1, limit=1),
        lambda: document.relationships.list_async(start=1, limit=1),
    )

    assert [item.id for item in listed] == ["rel-1", "rel-2"]
    assert [item.id for item in sliced] == ["rel-2"]
    s = _suffix(mode)
    assert f"get_relationship_link_or_links_detailed{s}" in [n for n, _ in api.calls]


@pytest.mark.parametrize("mode", MODES)
def test_a_relationship_create_with_body_and_target_is_refused(mode: str) -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    with pytest.raises(DocumentOperationError, match="Use either body"):
        _run(
            mode,
            lambda: document.relationships.create(("person", "p-1"), body={"a": 1}),
            lambda: document.relationships.create_async(("person", "p-1"), body={"a": 1}),
        )
    with pytest.raises(DocumentOperationError, match="requires either body"):
        _run(mode, lambda: document.relationships.create(), document.relationships.create_async)


class _CatalogClient:
    def __init__(self, response: httpx2.Response, *, raise_on_unexpected_status: bool) -> None:
        self._response = response
        self.raise_on_unexpected_status = raise_on_unexpected_status

    def _handler(self, request: httpx2.Request) -> httpx2.Response:
        assert (request.method, request.url.path) == ("GET", "/admin/relationships")
        return self._response

    def get_httpx_client(self) -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(self._handler), base_url="https://t")

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(
            transport=httpx2.MockTransport(self._handler), base_url="https://t"
        )


def _catalog(response: httpx2.Response, *, raise_on_unexpected_status: bool = True) -> Any:
    api = SimpleNamespace(
        _client=_CatalogClient(response, raise_on_unexpected_status=raise_on_unexpected_status)
    )
    return RelationshipTypesService(datahub_api=cast(Any, api))


@pytest.mark.parametrize("mode", MODES)
def test_the_relationship_type_catalogue_reads_through_both_clients(mode: str) -> None:
    service = _catalog(
        httpx2.Response(200, json=[{"name": "knows", "fromObjectName": "a", "toObjectName": "b"}])
    )

    records = _run(mode, lambda: service.list(), service.list_async)

    assert [record.name for record in records] == ["knows"]


@pytest.mark.parametrize("mode", MODES)
def test_the_relationship_type_catalogue_raises_404_and_logs_a_soft_failure(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    missing = _catalog(httpx2.Response(404, json={"message": "gone"}))
    with pytest.raises(AdminNotFoundError):
        _run(mode, lambda: missing.list(), missing.list_async)

    forbidden = _catalog(
        httpx2.Response(403, json={"message": "no"}), raise_on_unexpected_status=False
    )
    with caplog.at_level(logging.WARNING):
        assert _run(mode, lambda: forbidden.list(), forbidden.list_async) == []
    assert any("empty catalogue" in record.getMessage() for record in caplog.records)


# -- no thread bridges -------------------------------------------------------


def test_the_converted_async_methods_never_start_a_thread(no_threads: None, tmp_path: Path) -> None:
    """Every method this change made native runs with ``asyncio.to_thread`` disabled."""
    api = _condition_api()
    relationship_api = _relationship_api()
    api.get_count_links = relationship_api.get_count_links  # type: ignore[attr-defined]
    api.get_count_links_async = relationship_api.get_count_links_async  # type: ignore[attr-defined]
    api.get_relationship_link_or_links_detailed_async = (  # type: ignore[attr-defined]
        relationship_api.get_relationship_link_or_links_detailed_async
    )
    api.get_relationship_link_or_links_detailed = (  # type: ignore[attr-defined]
        relationship_api.get_relationship_link_or_links_detailed
    )
    api.sheets = [_make_sheet(sheet_id=11, name="Notes", type_="NOTESHEET", tab_order=0)]
    document = client_document(api)
    child = _child(api)
    path = tmp_path / "upload.txt"
    path.write_bytes(b"streamed")

    async def scenario() -> None:
        await document.comments.create_async(text="note")
        uploaded = await document.attachments.upload_async(file=path)
        await document.attachments.delete_async(attachment_id=uploaded.id)
        image = await document.images.upload_async(file=PNG, name="a.png", category="photo")
        await document.images.list_async()
        await document.images.get_async(attachment_id=image.id)
        await document.images.download_async(attachment_id=image.id)
        await document.images.delete_async(attachment_id=image.id)
        await document.conditions.list_async()
        await document.conditions.evaluate_async()
        await document.relationships.list_async()
        created = await document.insights.create_async(name="New")
        await document.insights.list_async()
        await document.insights.get_async(insight_id=11)
        await document.insights.update_async(insight_id=11, insight=InsightUpdate(name="R"))
        await document.insights.delete_async(insight_id=created.id or 0)
        board = await document.workspaces.create_async(name="Board")
        await document.workspaces.list_async()
        await document.workspaces.get_async(workspace_id=board.id or 0)
        await document.workspaces.delete_async(workspace_id=board.id or 0)
        child_image = await child.images.upload_async(file=PNG, name="c.png", category="photo")
        await child.images.list_async()
        await child.images.get_async(attachment_id=child_image.id)
        await child.images.download_async(attachment_id=child_image.id)
        await child.images.delete_async(attachment_id=child_image.id)

    asyncio.run(scenario())


def test_the_relationship_create_and_type_lookup_never_start_a_thread(no_threads: None) -> None:
    from tests.test_document_links import _bound, _LinkAPI

    api = _LinkAPI()
    document = _bound(api)

    async def scenario() -> Any:
        return await document.relationships.create_async(("person", "p-2"), relationship="knows")

    created = asyncio.run(scenario())
    assert created.id is not None

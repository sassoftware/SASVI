# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import copy
import io
import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi._document_runtime import ChildDocumentRuntime, DocumentRuntime, DocumentRuntimeError
from sasvi._document_runtime_core import _field_patch_operations
from sasvi._document_runtime_files import _build_attachment_file
from sasvi._document_runtime_relationships import _normalize_relationship_link
from sasvi._document_runtime_sheet_builders import (
    _new_insight_payload,
    _new_workspace_payload,
    find_created_sheet,
)
from sasvi._document_runtime_workspace_graph import (
    _graph_endpoint_node_id,
    hydrate_workspace_graph,
    workspace_graph_from_documents,
)
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.document_field_values import DocumentFieldValues
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.datahub.models.file import File as AttachmentFile
from sasvi._generated.datahub.models.relationship_link import RelationshipLink
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.models.sheet import Sheet
from sasvi._generated.datahub.types import Response
from sasvi._generated.files.models.file_resource import FileResource
from sasvi._generated.folders.models.folder import Folder
from sasvi._generated.sand.models.graph import Graph
from sasvi.documents.helpers import (
    _image_name_from_contents,
    _is_document_image_location,
    _is_file_like_image_input,
    _is_local_path_string,
    _is_url_like_image_source,
    _looks_like_local_image_path,
    _sniff_image_bytes,
)
from sasvi.documents.insights import _SheetHandle
from sasvi.errors import (
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
    SearchOperationError,
)
from tests.test_insights import FakeDatahubAPI, FakeFilesAPI, FakeFoldersAPI, client_document


def _hydrate(runtime: Any, sheet: Sheet) -> Sheet:
    """Hydrate ``sheet`` the way the runtime does when it reads a document's sheets."""
    return hydrate_workspace_graph(
        sheet,
        sand_api=runtime.sand_api,
        document_type=runtime.document_type,
        document_id=runtime.document_id,
    )


def _snapshot(*, field_values: dict[str, Any] | None = None) -> EnrichedDocument:
    return EnrichedDocument.from_dict({
        "id": "alert-1",
        "objectTypeName": "alerts",
        "fieldValues": field_values or {},
        "sheets": [],
    })


class _HTTPXSequenceClient:
    def __init__(self, *responses: httpx2.Response) -> None:
        self._responses = list(responses)
        self.base_url = httpx2.URL("https://viya.example.test/svi-datahub")

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        if self._responses:
            return self._responses.pop(0)
        return httpx2.Response(404, json={"message": f"Unhandled {method.upper()} {url}"})


class _GeneratedClient:
    def __init__(self, httpx_client: _HTTPXSequenceClient) -> None:
        self._httpx_client = httpx_client

    def get_httpx_client(self) -> _HTTPXSequenceClient:
        return self._httpx_client


class _FoldersAPI:
    def __init__(self, result: Any) -> None:
        self._result = result
        self.calls: list[dict[str, Any]] = []

    def get_folder_item(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self._result


class _FilesAPI:
    def __init__(
        self,
        *,
        create_result: Any = None,
        headers: Response[Any] | None = None,
        update_result: Any = None,
        httpx_client: _HTTPXSequenceClient | None = None,
    ) -> None:
        self._create_result = create_result
        self._headers = headers or Response(
            status_code=200,
            content=b"",
            headers={},
            parsed=None,
        )
        self._update_result = update_result
        if httpx_client is None and create_result is not None:
            if isinstance(create_result, FileResource):
                httpx_client = _HTTPXSequenceClient(
                    httpx2.Response(201, json=create_result.to_dict())
                )
            else:
                status_code = int(getattr(create_result, "http_status_code", 500) or 500)
                payload = create_result.to_dict() if hasattr(create_result, "to_dict") else {}
                httpx_client = _HTTPXSequenceClient(httpx2.Response(status_code, json=payload))
        if httpx_client is not None:
            self._client = _GeneratedClient(httpx_client)

    def headers_for_file_detailed(self, **kwargs: Any) -> Response[Any]:
        return self._headers

    def updated_file_content(self, **kwargs: Any) -> Any:
        return self._update_result


class _SheetRuntimeStub:
    def __init__(self, uploaded: Any) -> None:
        self.uploaded = uploaded
        self.calls: list[dict[str, Any]] = []

    def upload_image(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self.uploaded

    def document_file_location(self, *, attachment_id: str) -> str:
        return f"/documents/alerts/alert-1/files/{attachment_id}/content"


class _SheetRuntimeOpsStub:
    def __init__(self) -> None:
        self.datahub_api = SimpleNamespace()
        self.deleted: list[tuple[int, str | None]] = []
        self.updated_payloads: list[dict[str, Any]] = []
        self.sheet = {
            "id": 1,
            "name": "Sheet",
            "type": "WORKSHEET",
            "cells": [{"id": 2, "type": "TEXT", "contents": "before", "position": 0}],
        }

    def get_sheet(self, *, sheet_id: int, sheet_type: str | None = None) -> Any:
        if self.sheet is None:
            return None
        if self.sheet["id"] != sheet_id:
            return None
        return self.sheet

    def update_sheet_payload(
        self,
        *,
        sheet_id: int,
        sheet_type: str | None,
        payload: dict[str, Any] | None = None,
        merge: Any = None,
    ) -> Any:
        if merge is not None:
            payload = merge(copy.deepcopy(self.sheet))
        normalized = dict(payload or {})
        normalized.setdefault("id", sheet_id)
        normalized.setdefault("name", self.sheet.get("name"))
        normalized.setdefault("type", self.sheet.get("type"))
        self.sheet = normalized
        self.updated_payloads.append(normalized)
        return normalized

    def delete_sheet(self, *, sheet_id: int, sheet_type: str | None = None) -> None:
        self.deleted.append((sheet_id, sheet_type))


class _DictModel:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def to_dict(self) -> dict[str, Any]:
        return dict(self._payload)


class _VIDictModel:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def to_vi_dict(self) -> dict[str, Any]:
        return dict(self._payload)


class _RecordingHTTPXClient:
    def __init__(self, *responses: httpx2.Response) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self.base_url = httpx2.URL("https://viya.example.test/svi-datahub")

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        self.calls.append((method, url, kwargs))
        if self._responses:
            return self._responses.pop(0)
        return httpx2.Response(404, json={"message": f"Unhandled {method} {url}"})


def test_document_runtime_collection_helpers_and_requirements_cover_edge_cases() -> None:
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime
    attachment = AttachmentFile.from_dict({"id": "11111111-1111-1111-1111-111111111111"})

    api.get_record_comments = lambda **kwargs: None  # type: ignore[assignment]
    assert runtime.list_comments() == []

    api.get_record_comments = lambda **kwargs: object()  # type: ignore[assignment]
    assert runtime.list_comments() == []

    api.get_document_attachments = lambda **kwargs: None  # type: ignore[assignment]
    assert runtime.list_attachments() == []

    api.get_document_attachments = lambda **kwargs: [attachment]  # type: ignore[assignment]
    assert runtime.list_attachments() == [attachment]

    async def _attachments_async(**kwargs: Any) -> object:
        return object()

    api.get_document_attachments_async = _attachments_async  # type: ignore[assignment]
    assert asyncio.run(runtime.list_attachments_async()) == []

    bare = DocumentRuntime(
        datahub_api=cast(Any, SimpleNamespace()),
        document_type="alerts",
        document_id="alert-1",
        snapshot=_snapshot(),
    )

    with pytest.raises(DocumentRuntimeError, match="underlying generated client"):
        bare._generated_client()

    with pytest.raises(DocumentRuntimeError, match="Files API"):
        bare._files_api_required()

    with pytest.raises(DocumentRuntimeError, match="Folders API"):
        bare._folders_api_required()

    with pytest.raises(DocumentRuntimeError, match="Files client"):
        DocumentRuntime(
            datahub_api=cast(
                Any,
                SimpleNamespace(_client=_GeneratedClient(_HTTPXSequenceClient())),
            ),
            document_type="alerts",
            document_id="alert-1",
            snapshot=_snapshot(),
            files_api=cast(Any, SimpleNamespace()),
        )._files_generated_client()


def test_document_runtime_validates_unknown_and_non_writable_fields_before_patch() -> None:
    api = FakeDatahubAPI(
        entity_fields=[
            EntityTypeField(name="title", data_type="STRING"),
            EntityTypeField(name="created_by", data_type="STRING", read_only=True),
        ]
    )
    runtime = cast(Any, client_document(api))._runtime

    runtime.update_field_values({"title": "After"})

    with pytest.raises(DocumentRuntimeError, match="Unknown field 'missing_field' for 'alerts'"):
        runtime.update_field_values({"missing_field": "nope"})

    with pytest.raises(
        DocumentRuntimeError,
        match="Cannot update field 'created_by' on 'alerts': it is read-only",
    ):
        runtime.update_field_values({"created_by": "analyst"})

    assert [name for name, _kwargs in api.calls].count("patch_document") == 1


def test_document_runtime_requires_resolvable_entity_metadata_for_validated_updates() -> None:
    datahub_api = SimpleNamespace(
        get_stored_object_by_name=lambda **kwargs: None,
    )
    runtime = DocumentRuntime(
        datahub_api=cast(Any, datahub_api),
        document_type="alerts",
        document_id="alert-1",
        snapshot=_snapshot(field_values={"title": "Before"}),
    )

    with pytest.raises(
        DocumentRuntimeError,
        match="Validated updates to 'alerts' require resolvable entity metadata",
    ):
        runtime.update_field_values({"title": "After"})


def test_document_runtime_attachment_head_build_and_collection_helpers_cover_remaining_paths() -> (
    None
):
    attachment = AttachmentFile.from_dict({
        "id": "77777777-7777-7777-7777-777777777777",
        "name": "evidence.txt",
        "type": "text/plain",
    })
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime
    httpx_client = _RecordingHTTPXClient(httpx2.Response(200, headers={"ETag": '"file-etag-9"'}))
    api._client = _GeneratedClient(httpx_client)

    assert runtime._current_attachment_if_match(attachment_id=str(attachment.id)) == '"file-etag-9"'
    assert httpx_client.calls == [
        # The generated HEAD, which sends its (empty) query parameters.
        (
            "head",
            "/documents/alerts/alert-1/files/77777777-7777-7777-7777-777777777777",
            {"params": {}},
        )
    ]

    built = _build_attachment_file(
        file_id="88888888-8888-8888-8888-888888888888",
        name="photo.png",
        content_type="image/png",
        size=42,
        category="evidence",
        description="Scene image",
    )
    assert str(built.id) == "88888888-8888-8888-8888-888888888888"
    assert built.location == "/files/files/88888888-8888-8888-8888-888888888888/content"
    assert built.category == "evidence"
    assert built.description == "Scene image"


def test_document_runtime_upload_file_resource_reports_folder_and_upload_failures() -> None:
    runtime = DocumentRuntime(
        datahub_api=cast(Any, SimpleNamespace(_client=_GeneratedClient(_HTTPXSequenceClient()))),
        document_type="alerts",
        document_id="alert-1",
        snapshot=_snapshot(),
        files_api=cast(Any, _FilesAPI(create_result=FileResource.from_dict({"name": "ignored"}))),
        folders_api=cast(
            Any,
            _FoldersAPI(SasError(message="folder nope", http_status_code=500)),
        ),
    )

    with pytest.raises(DocumentRuntimeError, match="folder nope"):
        runtime._upload_file_resource(file=b"payload", name="note.txt", content_type="text/plain")

    runtime.folders_api = cast(
        Any,
        _FoldersAPI(Folder.from_dict({"name": "x"})),
    )
    with pytest.raises(DocumentRuntimeError, match="folder URI"):
        runtime._upload_file_resource(file=b"payload", name="note.txt", content_type="text/plain")

    runtime.folders_api = cast(
        Any,
        _FoldersAPI(
            Folder.from_dict({
                "id": "folder-1",
                "name": "x",
                "links": [{"rel": "self", "uri": "/folders/folders/folder-1"}],
            })
        ),
    )
    runtime.files_api = cast(
        Any,
        _FilesAPI(create_result=SasError(message="upload nope", http_status_code=500)),
    )
    with pytest.raises(DocumentRuntimeError, match="upload nope"):
        runtime._upload_file_resource(file=b"payload", name="note.txt", content_type="text/plain")

    runtime.files_api = cast(
        Any,
        _FilesAPI(create_result=FileResource.from_dict({"name": "note.txt"})),
    )
    with pytest.raises(DocumentRuntimeError, match="did not include a file id"):
        runtime._upload_file_resource(file=b"payload", name="note.txt", content_type="text/plain")


def test_document_runtime_upload_file_resource_uses_managed_folder_cache_and_exact_headers() -> (
    None
):
    folders_api = _FoldersAPI(Folder.from_dict({"id": "folder-1", "name": "visual-investigator"}))
    httpx_client = _RecordingHTTPXClient(
        httpx2.Response(
            201,
            json={
                "id": "file-1",
                "contentType": "text/plain",
                "size": 7,
                "links": [{"rel": "content", "uri": "/files/files/file-1/content"}],
            },
        ),
        httpx2.Response(
            201,
            json={
                "id": "file-2",
                "contentType": "text/plain",
                "size": 7,
                "links": [{"rel": "content", "uri": "/files/files/file-2/content"}],
            },
        ),
    )
    runtime = DocumentRuntime(
        datahub_api=cast(Any, SimpleNamespace(_client=_GeneratedClient(_HTTPXSequenceClient()))),
        document_type="alerts",
        document_id="alert-1",
        snapshot=_snapshot(),
        files_api=cast(Any, _FilesAPI(httpx_client=httpx_client)),
        folders_api=cast(Any, folders_api),
    )

    first = runtime._upload_file_resource(
        file=b"payload", name="note.txt", content_type="text/plain"
    )
    second = runtime._upload_file_resource(
        file=b"payload", name="note.txt", content_type="text/plain"
    )

    assert first[2] == "note.txt"
    assert second[2] == "note.txt"
    assert folders_api.calls == [{"path": "/visual-investigator"}]
    assert httpx_client.calls[0][0:2] == ("post", "/files")
    # The generated createNewFile passes the flag as a bool, which httpx2
    # sends as "false".
    assert httpx_client.calls[0][2]["params"] == {
        "parentFolderUri": "/folders/folders/folder-1",
        "searchable": False,
    }
    assert httpx_client.calls[0][2]["headers"]["Content-Type"] == "text/plain"
    assert httpx_client.calls[0][2]["headers"]["Content-Disposition"].startswith(
        'attachment; filename="'
    )


def test_document_runtime_upload_attachment_cleans_up_detached_file_after_association_failure() -> (
    None
):
    class _FailingDatahubAPI(SimpleNamespace):
        def __init__(self) -> None:
            self.deleted: list[str] = []

        def create_document_attachment(self, **kwargs: Any) -> SasError:
            return SasError(message="attach nope", http_status_code=500)

        def delete_detached_file(self, **kwargs: Any) -> None:
            self.deleted.append(kwargs["file_id"])
            return None

    datahub_api = _FailingDatahubAPI()
    runtime = DocumentRuntime(
        datahub_api=cast(Any, datahub_api),
        document_type="alerts",
        document_id="alert-1",
        snapshot=_snapshot(),
        files_api=cast(
            Any,
            _FilesAPI(
                httpx_client=_HTTPXSequenceClient(
                    httpx2.Response(
                        201,
                        json={
                            "id": "11111111-1111-1111-1111-111111111111",
                            "contentType": "text/plain",
                            "size": 7,
                            "links": [
                                {
                                    "rel": "content",
                                    "uri": (
                                        "/files/files/11111111-1111-1111-1111-111111111111/content"
                                    ),
                                }
                            ],
                        },
                    )
                )
            ),
        ),
        folders_api=cast(
            Any,
            _FoldersAPI(Folder.from_dict({"id": "folder-1", "name": "visual-investigator"})),
        ),
    )

    with pytest.raises(DocumentRuntimeError, match="attach nope"):
        runtime.upload_attachment(file=b"payload", name="note.txt", content_type="text/plain")

    assert datahub_api.deleted == ["11111111-1111-1111-1111-111111111111"]


def test_document_runtime_workspace_graph_sheet_payload_and_patch_helpers_cover_remaining_paths() -> (
    None
):
    graph = Graph.from_dict({
        "vertices": [
            {"id": "alert-1", "type": "alerts", "label": "Alert One"},
            {"id": "case-1", "type": "cases"},
        ],
        "edges": [
            {
                "id": "edge-1",
                "type": "related",
                "label": "Related",
                "endpoints": [
                    {"id": "alert-1", "type": "alerts"},
                    {"id": "case-1", "type": "cases"},
                ],
            },
            {"endpoints": [{"id": "only-one", "type": "alerts"}]},
        ],
    })
    sand_api = SimpleNamespace(graph=graph, calls=[])

    def _graph_search(**kwargs: Any) -> Graph:
        sand_api.calls.append(("graph_search", kwargs))
        return graph

    sand_api.graph_search = _graph_search
    api = FakeDatahubAPI(
        sheets=[
            Sheet.from_dict({
                "id": 10,
                "name": "Workspace",
                "type": "WORKSHEET",
                "tabOrder": 2,
                "cells": [
                    {
                        "id": 11,
                        "type": "Live",
                        "visualizationType": "Network",
                        "documents": [
                            {"type": "alerts", "id": "alert-1"},
                            {"type": "cases", "id": "case-1"},
                            {"type": "alerts", "id": "alert-1"},
                            {"type": "bad"},
                        ],
                        "networkData": {},
                    }
                ],
            })
        ],
        field_values={"title": "Before", "version": 7},
    )
    runtime = cast(
        Any,
        client_document(api, sand_api=cast(Any, sand_api)),
    )._runtime

    hydrated_sheet = _hydrate(runtime, api.sheets[0])
    network_data = hydrated_sheet.to_dict()["cells"][0]["networkData"]
    assert set(network_data["nodes"]) == {"alerts~alert-1", "cases~case-1"}
    assert network_data["nodes"]["alerts~alert-1"]["label"] == "Alert One"
    assert network_data["links"] == [
        {
            "id": "edge-1",
            "source": "alerts~alert-1",
            "target": "cases~case-1",
            "label": "Related",
            "type": "related",
        }
    ]
    assert network_data["numNodes"] == 2
    request_payload = sand_api.calls[0][1]["body"].to_dict()
    assert request_payload["query"]["objectIds"] == [
        {"type": "alerts", "id": "alert-1"},
        {"type": "cases", "id": "case-1"},
    ]
    assert request_payload["vertexTypes"] == ["alerts", "cases"]
    assert _graph_endpoint_node_id(SimpleNamespace(id="alert-1")) is None

    sand_api.graph_search = lambda **kwargs: (_ for _ in ()).throw(SearchOperationError("boom"))
    assert (
        workspace_graph_from_documents(
            [{"type": "alerts", "id": "alert-1"}],
            sand_api=runtime.sand_api,
            document_type=runtime.document_type,
            document_id=runtime.document_id,
        )
        is None
    )

    insight_payload = _new_insight_payload(
        name="New Insight",
        cells=None,
        ux_state=None,
    )
    assert insight_payload["type"] == "NOTESHEET"
    assert insight_payload["cells"][0]["row"] == 0
    assert insight_payload["cells"][0]["position"] == 0
    assert insight_payload["uxState"]["cellLayout"][0]["width"] == 960
    # The server picks the tab order unless the caller asks for one.
    assert "tabOrder" not in insight_payload
    ordered = _new_insight_payload(name="Ordered", cells=None, ux_state=None, tab_order=3)
    assert ordered["tabOrder"] == 3

    workspace_payload = _new_workspace_payload(
        name="Workspace 2",
        cells=[{"type": "LIVE", "visualizationType": "Network", "id": 99}],
        extra={"uxState": {"keep": True}},
    )
    assert workspace_payload["type"] == "WORKSHEET"
    assert workspace_payload["cells"][0]["type"] == "Live"
    assert "id" not in workspace_payload["cells"][0]
    assert workspace_payload["uxState"] == {"keep": True}

    result = api.get_document(entity_type_name="alerts", document_id="alert-1")
    assert (
        find_created_sheet(
            result=result,
            existing_ids={10},
            sheet_type="NOTESHEET",
        )
        is None
    )
    result.sheets.append(Sheet.from_dict({"id": 25, "name": "Created", "type": "NOTESHEET"}))
    created = find_created_sheet(
        result=result,
        existing_ids={10},
        sheet_type="NOTESHEET",
    )
    assert created is not None
    assert created.id == 25

    # A 412 on the first PATCH must trigger a retry WITHOUT If-Match when the
    # caller passed ``allow_missing_if_match=True``. This handles tenants that
    # reject the cached version value (e.g. those that don't expose ETag
    # headers and where ``fieldValues.version`` is not the right concurrency
    # token).
    retry_client = _RecordingHTTPXClient(
        httpx2.Response(412, json={"message": "precondition failed"}),
        httpx2.Response(
            200,
            json=api.get_document(entity_type_name="alerts", document_id="alert-1").to_dict(),
        ),
    )
    api._client = _GeneratedClient(retry_client)
    new_sheet = [{"op": "add", "path": "/sheets", "value": [{"id": -1, "type": "NOTESHEET"}]}]
    runtime._write_sheets(operation="Sheet write", build=lambda _sheets: new_sheet)
    assert len(retry_client.calls) == 2
    assert retry_client.calls[0][2]["headers"]["If-Match"] == '"etag-1"'
    assert "If-Match" not in retry_client.calls[1][2]["headers"]

    # When the retry also fails, the SDK must still surface the conflict, typed
    # so that ``except ConflictError`` sees it.
    raise_client = _RecordingHTTPXClient(
        httpx2.Response(412, json={"message": "precondition failed"}),
        httpx2.Response(412, json={"message": "precondition failed"}),
    )
    api._client = _GeneratedClient(raise_client)
    with pytest.raises(DocumentConflictError) as conflict:
        runtime._write_sheets(operation="Sheet write", build=lambda _sheets: new_sheet)
    assert conflict.value.status_code == 412
    assert len(raise_client.calls) == 2

    # An API object with no HTTP client (a test fake) goes through the generated
    # patch binding. A patch answered without a body is a success, not a reason
    # to send it again: the runtime refreshes instead.
    fallback_calls = {"count": 0}

    def _patch_document(**_kwargs: Any) -> Any:
        fallback_calls["count"] += 1
        return None

    api.patch_document = _patch_document  # type: ignore[assignment]
    api._client = None  # type: ignore[assignment]
    runtime._write_sheets(
        operation="Sheet write", build=lambda _sheets: [{"op": "remove", "path": "/sheets/0"}]
    )
    assert fallback_calls["count"] == 1

    with pytest.raises(DocumentOperationError, match="Unsupported JSON Patch operation"):
        runtime._write_sheets(
            operation="Sheet write", build=lambda _sheets: [{"op": "move", "path": "/sheets/0"}]
        )


def test_create_insight_uses_full_sheets_array() -> None:
    # Regression: on the dev tenant the server downgrades NOTESHEET to
    # WORKSHEET when the SDK sends ``op:add path:/sheets/-`` with the single
    # new sheet. The fix is to mirror the SAS Visual Investigator UI shape:
    # ``op:add path:/sheets`` with the FULL sheets array (existing + new).
    from tests.test_insights import _make_sheet

    existing_a = _make_sheet(sheet_id=11, name="Workspace", type_="WORKSHEET", tab_order=0)
    existing_b = _make_sheet(sheet_id=22, name="Other Notes", type_="NOTESHEET", tab_order=1)
    api = FakeDatahubAPI(sheets=[existing_a, existing_b])

    # The runtime uses FakeHTTPXClient (api._client) and bypasses patch_document.
    # Capture per-op by wrapping the fake's _apply.
    captured_ops: list[Any] = []
    original_apply = api._apply

    def _capture_apply(operation: Any) -> Any:
        captured_ops.append(operation)
        return original_apply(operation)

    api._apply = _capture_apply  # type: ignore[method-assign]

    document = client_document(api)
    insight = document.insights.create(name="New Insight")

    assert insight.name == "New Insight"
    assert insight.payload["type"] == "NOTESHEET"
    assert insight.id not in {11, 22}  # server assigned a fresh id

    # Exactly one add op against /sheets with the full array.
    assert len(captured_ops) == 1
    op = captured_ops[0]
    assert op.op == "add"
    assert op.path == "/sheets"
    assert isinstance(op.value, list)
    # Existing sheets + the new one — proves the SDK round-tripped the
    # existing sheets back into the PATCH instead of sending just the new one.
    assert len(op.value) == 3
    assert {s["id"] for s in op.value[:2]} == {11, 22}
    new_payload = op.value[-1]
    assert new_payload["type"] == "NOTESHEET"
    assert new_payload["id"] == -1
    assert isinstance(new_payload["clientId"], str)
    assert len(new_payload["clientId"]) == 36  # UUID


def test_document_runtime_field_patch_apply_and_async_helpers_cover_remaining_paths() -> None:
    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})
    runtime = cast(Any, client_document(api))._runtime

    operations = _field_patch_operations(runtime.snapshot, {"title": "After", "status": "OPEN"})
    assert [operation.op for operation in operations] == ["replace", "add"]
    assert [operation.path for operation in operations] == [
        "/fieldValues/title",
        "/fieldValues/status",
    ]

    api.headers_for_document_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200,
        content=b"",
        headers={},
        parsed=None,
    )

    async def _headers_for_document_detailed_async(**kwargs: Any) -> Response[Any]:
        return Response(
            status_code=200,
            content=b"",
            headers={},
            parsed=None,
        )

    api.headers_for_document_detailed_async = _headers_for_document_detailed_async  # type: ignore[assignment]

    sync_result = runtime._apply_patch_operations(operations=operations)
    assert sync_result.field_values.additional_properties["title"] == "After"
    sync_patch_call = next(kwargs for name, kwargs in api.calls if name == "patch_document")
    assert sync_patch_call["if_match"] == "7"

    async_result = asyncio.run(runtime._apply_patch_operations_async(operations=operations))
    assert async_result.field_values.additional_properties["status"] == "OPEN"
    async_patch_call = next(kwargs for name, kwargs in api.calls if name == "patch_document_async")
    assert async_patch_call["if_match"] == "7"


def test_document_runtime_delete_attachment_and_relationship_helpers_cover_fallbacks() -> None:
    attachment = AttachmentFile.from_dict({
        "id": "33333333-3333-3333-3333-333333333333",
        "name": "evidence.png",
        "type": "image/png",
    })

    api = FakeDatahubAPI()
    # Prefix with an ETag-less HEAD response so the If-Match probe
    # succeeds with no ETag; the DELETE then receives the original 500 mock
    # and the test continues to exercise the "remained visible" fallback.
    api._client = _GeneratedClient(
        _HTTPXSequenceClient(
            httpx2.Response(200, headers={}),
            httpx2.Response(500, json={"message": "delete nope"}),
        )
    )
    api.attachments = [attachment]
    runtime = cast(Any, client_document(api))._runtime
    with pytest.raises(DocumentRuntimeError, match="attachment remained visible"):
        runtime.delete_attachment(attachment_id=str(attachment.id))

    failing_api = FakeDatahubAPI()
    # The delete_attachment flow now starts with a HEAD request to
    # fetch the ETag for the If-Match header. Provide an ETag-less HEAD plus
    # the two DELETE error responses the test exercises.
    failing_api._client = _GeneratedClient(
        _HTTPXSequenceClient(
            httpx2.Response(200, headers={}),
            httpx2.Response(500, json={"message": "delete nope"}),
            httpx2.Response(500, text="boom"),
        )
    )
    failing_api.attachments = [attachment]
    failing_runtime = cast(Any, client_document(failing_api))._runtime
    with pytest.raises(DocumentRuntimeError, match="delete nope"):
        failing_runtime.delete_attachment(attachment_id=str(attachment.id))

    generic_api = FakeDatahubAPI()
    # HEAD ETag probe + DELETE responses for both routes.
    generic_api._client = _GeneratedClient(
        _HTTPXSequenceClient(
            httpx2.Response(200, headers={}),
            httpx2.Response(500, text="boom"),
        )
    )
    generic_api.attachments = [attachment]
    generic_api.delete_document_attachments = (  # type: ignore[assignment]
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("fallback failed"))
    )
    generic_runtime = cast(Any, client_document(generic_api))._runtime
    with pytest.raises(DocumentRuntimeError, match="Attachment delete failed"):
        generic_runtime.delete_attachment(attachment_id=str(attachment.id))

    api = FakeDatahubAPI()
    api.attachments = [
        AttachmentFile.from_dict({
            "id": "44444444-4444-4444-4444-444444444444",
            "type": "text/plain",
        }),
        attachment,
    ]
    api.attachment_contents[str(attachment.id)] = b"\x89PNG"
    runtime = cast(Any, client_document(api))._runtime

    assert runtime.list_images() == [attachment]
    assert runtime.get_image(attachment_id="text-id") is None

    with pytest.raises(DocumentRuntimeError, match="Image text-id was not found"):
        runtime.delete_image(attachment_id="text-id")

    api.get_relationship_link_or_links_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200,
        content=json.dumps({"items": [{"id": "rel-1"}]}).encode("utf-8"),
        headers={},
        parsed=None,
    )
    listed = runtime.list_relationships(relationship_name="related")
    assert listed[0].id == "rel-1"

    api.get_relationship_link_or_links_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200,
        content=json.dumps({"id": "rel-2"}).encode("utf-8"),
        headers={},
        parsed=None,
    )
    assert runtime.list_relationships()[0].id == "rel-2"

    api.get_relationship_link_or_links_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200,
        content=b"[]",
        headers={},
        parsed=None,
    )
    assert runtime.list_relationships() == []

    api.create_new_internal_relationship_link = lambda **kwargs: kwargs["body"]  # type: ignore[assignment]
    created = runtime.create_relationship(body={"id": "rel-3"})
    assert isinstance(created, RelationshipLink)
    assert created.type_ == "DocumentLink"

    link = RelationshipLink()
    normalized = _normalize_relationship_link(link)
    assert normalized.type_ == "DocumentLink"

    with pytest.raises(DocumentRuntimeError, match="Relationship body"):
        runtime.create_relationship(body="invalid")

    deletes: list[dict[str, Any]] = []
    api.delete_relationship_link = lambda **kwargs: deletes.append(kwargs) or None  # type: ignore[assignment]
    api.get_relationship_link = lambda **kwargs: RelationshipLink.from_dict({  # type: ignore[assignment]
        "id": kwargs["field_id"],
        "fromObjectTypeName": "alerts",
        "fromObjectId": "alert-1",
        "toObjectTypeName": "organisation",
        "toObjectId": "org-1",
    })
    runtime.delete_relationship(relationship_link_id="rel-3")
    assert deletes == [{"field_id": "rel-3"}]

    api.get_relationship_link = lambda **kwargs: RelationshipLink.from_dict({  # type: ignore[assignment]
        "id": kwargs["field_id"],
        "fromObjectTypeName": "organisation",
        "fromObjectId": "org-2",
        "toObjectTypeName": "supplier",
        "toObjectId": "supplier-1",
    })
    with pytest.raises(DocumentRuntimeError, match="does not belong"):
        runtime.delete_relationship(relationship_link_id="rel-4")
    assert deletes == [{"field_id": "rel-3"}]


# The attachment delete and image download paths raise the typed
# not-found and conflict errors the rest of the document layer raises.


def _attachment_api(*responses: httpx2.Response) -> FakeDatahubAPI:
    api = FakeDatahubAPI()
    api._client = _GeneratedClient(_HTTPXSequenceClient(*responses))
    api.attachments = [
        AttachmentFile.from_dict({
            "id": "33333333-3333-3333-3333-333333333333",
            "name": "evidence.png",
            "type": "image/png",
        })
    ]
    return api


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_missing_attachment_and_image_raise_not_found(kind: str) -> None:
    api = _attachment_api()
    document = client_document(api)
    calls = {
        "sync": [
            lambda: document.attachments.delete(attachment_id="nope"),
            lambda: document.images.delete(attachment_id="nope"),
            lambda: document.images.download(attachment_id="nope"),
        ],
        "async": [
            lambda: asyncio.run(document.attachments.delete_async(attachment_id="nope")),
            lambda: asyncio.run(document.images.delete_async(attachment_id="nope")),
            lambda: asyncio.run(document.images.download_async(attachment_id="nope")),
        ],
    }[kind]
    for call in calls:
        with pytest.raises(DocumentNotFoundError, match="was not found") as caught:
            call()
        assert caught.value.status_code == 404


def test_document_runtime_lists_relationships_across_all_types_when_no_filter_is_given() -> None:
    api = FakeDatahubAPI()
    api.get_count_links = lambda **kwargs: SimpleNamespace(  # type: ignore[assignment]
        items=[
            SimpleNamespace(
                relationship_name="email",
                from_entity_type_name="organisation",
                relationship_qualified_name="organisation__email",
                link_count=2,
            ),
            SimpleNamespace(
                relationship_name="organisation",
                from_entity_type_name="supplier",
                relationship_qualified_name="supplier__organisation",
                link_count=1,
            ),
            SimpleNamespace(
                relationship_name="ignored",
                from_entity_type_name="account",
                relationship_qualified_name="account__ignored",
                link_count=0,
            ),
        ]
    )
    api.get_relationship_link_or_links_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200,
        content=(
            json.dumps({"items": [{"id": "rel-1"}, {"id": "rel-2"}]}).encode("utf-8")
            if kwargs["field_relationship_name"] == "email"
            else json.dumps({"items": [{"id": "rel-3"}]}).encode("utf-8")
        ),
        headers={},
        parsed=None,
    )
    runtime = DocumentRuntime(
        datahub_api=cast(Any, api),
        document_type="organisation",
        document_id="doc-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "doc-1",
            "objectTypeName": "organisation",
            "fieldValues": {},
        }),
    )

    listed = runtime.list_relationships()

    assert [item.id for item in listed] == ["rel-1", "rel-2", "rel-3"]
    assert [item.id for item in runtime.list_relationships(relationship_name="organisation")] == [
        "rel-3"
    ]


def test_document_runtime_synthesizes_heterogeneous_relationships_when_links_are_missing() -> None:
    api = FakeDatahubAPI()
    api.get_count_links = lambda **kwargs: SimpleNamespace(  # type: ignore[assignment]
        items=[
            SimpleNamespace(
                relationship_name="alert_alertedObject",
                from_entity_type_name="alerts",
                relationship_qualified_name="alerts__alert_alertedObject",
                link_count=1,
            )
        ]
    )
    api.get_relationship_link_or_links_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200,
        content=json.dumps({"items": []}).encode("utf-8"),
        headers={},
        parsed=None,
    )
    api._client = _GeneratedClient(
        _HTTPXSequenceClient(
            httpx2.Response(
                200,
                json=[
                    {
                        "name": "alert_alertedObject",
                        "qualifiedName": "alerts__alert_alertedObject",
                        "label": "Alert to Alerted Object",
                        "fromObjectName": "alerts",
                        "toObjectTypeFieldName": "actionable_entity_type_nm",
                        "joinKeyFieldName": "actionable_entity_id",
                    }
                ],
            )
        )
    )
    runtime = DocumentRuntime(
        datahub_api=cast(Any, api),
        document_type="alerts",
        document_id="alert-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "alert-1",
            "objectTypeName": "alerts",
            "fieldValues": {
                "actionable_entity_id": "supplier-1",
                "actionable_entity_type_nm": "supplier",
                "actionable_entity_nm": "Supplier One",
            },
        }),
    )

    listed = runtime.list_relationships()

    assert len(listed) == 1
    assert listed[0].relationship_type_name == "alert_alertedObject"
    assert listed[0].from_object_type_name == "alerts"
    assert listed[0].from_object_id == "alert-1"
    assert listed[0].to_object_type_name == "supplier"
    assert listed[0].to_object_id == "supplier-1"


def test_hydrate_workspace_graph_backfills_missing_links_without_replacing_nodes() -> None:
    graph = Graph.from_dict({
        "vertices": [
            {"id": "alert-1", "type": "alerts", "label": "Alert One"},
            {"id": "case-1", "type": "cases", "label": "Case One"},
        ],
        "edges": [
            {
                "id": "edge-1",
                "label": "Related",
                "type": "related",
                "endpoints": [
                    {"id": "alert-1", "type": "alerts"},
                    {"id": "case-1", "type": "cases"},
                ],
            }
        ],
    })
    sand_api = SimpleNamespace(graph=graph, calls=[])

    def _graph_search(**kwargs: Any) -> Graph:
        sand_api.calls.append(("graph_search", kwargs))
        return graph

    sand_api.graph_search = _graph_search
    api = FakeDatahubAPI(
        sheets=[
            Sheet.from_dict({
                "id": 10,
                "name": "Workspace",
                "type": "WORKSHEET",
                "tabOrder": 2,
                "cells": [
                    {
                        "id": 11,
                        "type": "Live",
                        "visualizationType": "Network",
                        "documents": [
                            {"type": "alerts", "id": "alert-1"},
                            {"type": "cases", "id": "case-1"},
                        ],
                        "networkData": {
                            "nodes": {
                                "alerts~alert-1": {
                                    "id": "alerts~alert-1",
                                    "type": "alerts",
                                    "userDefinedLabel": "Pinned Alert Label",
                                    "x": 100,
                                    "y": 200,
                                }
                            },
                            "links": [],
                        },
                    }
                ],
            })
        ],
    )
    runtime = cast(
        Any,
        client_document(api, sand_api=cast(Any, sand_api)),
    )._runtime

    hydrated_sheet = _hydrate(runtime, api.sheets[0])
    network_data = hydrated_sheet.to_dict()["cells"][0]["networkData"]

    assert network_data["nodes"]["alerts~alert-1"]["userDefinedLabel"] == "Pinned Alert Label"
    assert network_data["nodes"]["alerts~alert-1"]["x"] == 100
    assert network_data["links"] == [
        {
            "id": "edge-1",
            "source": "alerts~alert-1",
            "target": "cases~case-1",
            "label": "Related",
            "type": "related",
        }
    ]
    assert network_data["numNodes"] == 2


def test_hydrate_workspace_graph_merges_missing_real_links_with_existing_links() -> None:
    graph = Graph.from_dict({
        "vertices": [
            {"id": "alert-1", "type": "alerts", "label": "Alert One"},
            {"id": "supplier-1", "type": "supplier", "label": "Supplier One"},
            {"id": "organisation-1", "type": "organisation", "label": "Org One"},
        ],
        "edges": [
            {
                "id": "edge-1",
                "label": "Alerted Object",
                "type": "alert_alertedObject",
                "endpoints": [
                    {"id": "alert-1", "type": "alerts"},
                    {"id": "supplier-1", "type": "supplier"},
                ],
            },
            {
                "id": "edge-2",
                "label": "Organisation",
                "type": "organisation",
                "endpoints": [
                    {"id": "supplier-1", "type": "supplier"},
                    {"id": "organisation-1", "type": "organisation"},
                ],
            },
        ],
    })
    sand_api = SimpleNamespace(graph=graph, calls=[])

    def _graph_search(**kwargs: Any) -> Graph:
        sand_api.calls.append(("graph_search", kwargs))
        return graph

    sand_api.graph_search = _graph_search
    api = FakeDatahubAPI(
        sheets=[
            Sheet.from_dict({
                "id": 10,
                "name": "Workspace",
                "type": "WORKSHEET",
                "tabOrder": 2,
                "cells": [
                    {
                        "id": 11,
                        "type": "Live",
                        "visualizationType": "Network",
                        "documents": [
                            {"type": "alerts", "id": "alert-1"},
                            {"type": "supplier", "id": "supplier-1"},
                            {"type": "organisation", "id": "organisation-1"},
                        ],
                        "networkData": {
                            "nodes": {
                                "alerts~alert-1": {
                                    "id": "alerts~alert-1",
                                    "type": "alerts",
                                },
                                "supplier~supplier-1": {
                                    "id": "supplier~supplier-1",
                                    "type": "supplier",
                                },
                                "organisation~organisation-1": {
                                    "id": "organisation~organisation-1",
                                    "type": "organisation",
                                },
                            },
                            "links": [
                                {
                                    "id": "edge-1",
                                    "source": "alerts~alert-1",
                                    "target": "supplier~supplier-1",
                                    "type": "alert_alertedObject",
                                },
                                {
                                    "id": "custom-link-1",
                                    "source": "organisation~organisation-1",
                                    "target": "alerts~alert-1",
                                    "isCustom": True,
                                },
                            ],
                        },
                    }
                ],
            })
        ],
    )
    runtime = cast(
        Any,
        client_document(api, sand_api=cast(Any, sand_api)),
    )._runtime

    hydrated_sheet = _hydrate(runtime, api.sheets[0])
    network_data = hydrated_sheet.to_dict()["cells"][0]["networkData"]

    assert [link["id"] for link in network_data["links"]] == [
        "edge-1",
        "custom-link-1",
        "edge-2",
    ]


def test_child_document_runtime_update_delete_and_normalization_cover_edge_cases() -> None:
    api = FakeDatahubAPI(
        field_values={
            "person_address": [
                {"id": "child-1", "city": "Denver"},
                {"id": "child-2", "city": "Boulder"},
            ]
        },
        child_entity_types={
            "person_address": EntityType.from_dict({
                "name": "person_address",
                "type": "MANAGED",
                "parentName": "person",
                "fields": [{"name": "city", "dataType": "STRING"}],
            })
        },
    )
    runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="child-1",
        snapshot=PlainDocument.from_dict({"id": "child-1", "fieldValues": {"city": "Denver"}}),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )

    updated = runtime.update_field_values({"city": "Austin"})
    assert updated.field_values.additional_properties["city"] == "Austin"
    assert cast(list[Any], api.field_values["person_address"])[0]["fieldValues"]["city"] == "Austin"

    runtime.delete()
    assert [child["id"] for child in cast(list[Any], api.field_values["person_address"])] == [
        "child-2"
    ]

    normalized = runtime._normalize_child_payload({"city": "Denver"})
    assert normalized["id"] == "child-1"
    assert normalized["objectTypeName"] == "person_address"
    assert normalized["fieldValues"] == {"city": "Denver"}

    field_values = DocumentFieldValues()
    field_values.additional_properties = {"city": "Dallas"}
    denormalized = runtime._denormalize_child_payload({"fieldValues": field_values})
    assert denormalized["fieldValues"] == {"city": "Dallas"}

    missing_parent = _snapshot(field_values={"person_address": [{"id": "child-2"}]})
    with pytest.raises(DocumentRuntimeError, match="did not include child"):
        runtime._child_from_parent_snapshot(missing_parent)

    # The child is looked up under the lock, so a child that vanished
    # between the handle being bound and the write raises DocumentNotFoundError.
    missing_api = FakeDatahubAPI(
        field_values={"person_address": []},
        child_entity_types={
            "person_address": EntityType.from_dict({
                "name": "person_address",
                "type": "MANAGED",
                "parentName": "person",
                "fields": [{"name": "city", "dataType": "STRING"}],
            })
        },
    )
    missing_runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, missing_api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="missing-child",
        snapshot=PlainDocument.from_dict({"id": "missing-child", "fieldValues": {}}),
        files_api=cast(Any, FakeFilesAPI(missing_api)),
        folders_api=cast(Any, FakeFoldersAPI(missing_api)),
    )
    with pytest.raises(DocumentNotFoundError, match="was not found"):
        missing_runtime.update_field_values({"city": "Nowhere"})


def test_child_document_image_helpers_cover_missing_non_image_and_transport_failures() -> None:
    api = FakeDatahubAPI()
    child_runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id="child-1",
        snapshot=PlainDocument.from_dict({"id": "child-1", "fieldValues": {}}),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )

    assert child_runtime.list_images() == []

    with pytest.raises(DocumentRuntimeError, match="was not found"):
        child_runtime.download_image(attachment_id="missing")

    with pytest.raises(DocumentRuntimeError, match="was not found"):
        child_runtime.delete_image(attachment_id="missing")

    text_attachment = AttachmentFile.from_dict({
        "id": "55555555-5555-5555-5555-555555555555",
        "type": "text/plain",
    })
    key = ("person_address", "child-1")
    api.child_attachments[key] = [text_attachment]
    api.child_attachment_contents[key] = {str(text_attachment.id): {"not": "bytes"}}

    assert child_runtime.get_image(attachment_id=str(text_attachment.id)) is None

    image_attachment = AttachmentFile.from_dict({
        "id": "66666666-6666-6666-6666-666666666666",
        "type": "image/png",
    })
    api.child_attachments[key] = [image_attachment]
    api.child_attachment_contents[key] = {str(image_attachment.id): {"not": "bytes"}}
    with pytest.raises(DocumentRuntimeError, match="did not return binary content"):
        child_runtime.download_image(attachment_id=str(image_attachment.id))

    api._client = _GeneratedClient(
        _HTTPXSequenceClient(
            httpx2.Response(200, headers={"ETag": '"0"'}),
            httpx2.Response(500, json={"message": "child delete nope"}),
        )
    )
    with pytest.raises(DocumentRuntimeError, match="child delete nope"):
        child_runtime.delete_image(attachment_id=str(image_attachment.id))

    # The attach writes the child entry, so a child the parent does not
    # hold is reported as missing (the stored file is cleaned up).
    with pytest.raises(DocumentNotFoundError, match="was not found"):
        child_runtime.upload_image(
            file=b"\x89PNG\r\n\x1a\n",
            name="child.png",
            content_type="image/png",
            category="profile_photo",
        )


def test_sheet_handle_image_helpers_cover_normalization_materialization_and_layout(
    tmp_path: Any,
) -> None:
    runtime = _SheetRuntimeStub(SimpleNamespace(id="img-1"))
    handle = _SheetHandle(cast(Any, runtime), {"id": 1, "cells": []})

    assert handle._image_location_from_contents(" https://cdn.example.test/evidence.png ") == (
        "https://cdn.example.test/evidence.png"
    )
    assert handle._image_location_from_contents({
        "path": "/documents/alerts/alert-1/files/1/content"
    }) == ("/documents/alerts/alert-1/files/1/content")
    assert handle._image_location_from_contents(
        _DictModel({"location": "/documents/alerts/alert-1/files/2/content"})
    ) == ("/documents/alerts/alert-1/files/2/content")
    assert handle._image_location_from_contents(
        _VIDictModel({"href": "data:image/png;base64,AAAA"})
    ) == ("data:image/png;base64,AAAA")
    assert handle._image_annotations_from_contents({"annotations": ("a", "b")}) == ["a", "b"]
    assert handle._image_annotations_from_contents({"annotations": {"label": "x"}}) == {
        "label": "x"
    }
    assert handle._image_annotations_from_contents({"annotations": None}) is None
    assert handle._image_annotations_from_contents({"annotations": "named.png"}) == "named.png"
    assert (
        handle._default_image_annotations(
            original_contents={"label": "Evidence"},
            materialized_contents={},
            explicit_name=None,
        )["imageName"]
        == "Evidence"
    )
    assert (
        handle._default_image_annotations(
            original_contents={},
            materialized_contents={},
            explicit_name=None,
        )
        is None
    )

    assert handle._normalize_document_image_location("/files/files/abc/content") == (
        "/documents/alerts/alert-1/files/abc/content"
    )
    assert handle._normalize_document_image_location("/files/xyz/content") == (
        "/documents/alerts/alert-1/files/xyz/content"
    )
    assert handle._normalize_document_image_location("not-an-image") is None

    assert handle._materialize_image_source("https://cdn.example.test/evidence.png") == (
        "https://cdn.example.test/evidence.png"
    )
    assert handle._materialize_image_source("/files/files/abc/content") == (
        "/documents/alerts/alert-1/files/abc/content"
    )
    assert handle._materialize_image_source(
        io.BytesIO(b"payload"),
        name="diagram.png",
        content_type="image/png",
    ) == ("/documents/alerts/alert-1/files/img-1/content")
    path_image = tmp_path / "path-image.png"
    path_image.write_bytes(b"payload")
    assert handle._materialize_image_source(path_image, content_type="image/png") == (
        "/documents/alerts/alert-1/files/img-1/content"
    )
    named_stream = io.BytesIO(b"payload")
    named_stream.name = "/tmp/named-image.png"  # type: ignore[attr-defined]
    assert handle._materialize_image_source(named_stream, content_type="image/png") == (
        "/documents/alerts/alert-1/files/img-1/content"
    )

    with pytest.raises(DocumentRuntimeError, match="recognizable image format"):
        handle._materialize_image_source(b"plain-bytes")

    location_runtime = _SheetRuntimeStub(
        SimpleNamespace(location="/files/files/from-upload/content")
    )
    location_handle = _SheetHandle(cast(Any, location_runtime), {"id": 2, "cells": []})
    assert (
        location_handle._materialize_image_source(b"\x89PNG\r\n\x1a\npayload")
        == "/documents/alerts/alert-1/files/from-upload/content"
    )

    passthrough_runtime = _SheetRuntimeStub(
        SimpleNamespace(location="https://cdn.example.test/from-upload.png")
    )
    passthrough_handle = _SheetHandle(cast(Any, passthrough_runtime), {"id": 3, "cells": []})
    assert (
        passthrough_handle._materialize_image_source(b"\x89PNG\r\n\x1a\npayload")
        == "https://cdn.example.test/from-upload.png"
    )

    broken_handle = _SheetHandle(
        cast(Any, _SheetRuntimeStub(SimpleNamespace(name="missing"))),
        {"id": 4, "cells": []},
    )
    with pytest.raises(DocumentRuntimeError, match="usable content location"):
        broken_handle._materialize_image_source(b"\x89PNG\r\n\x1a\npayload")

    layout = handle._sync_insight_cell_layout({
        "uxState": {"cellLayout": "invalid"},
        "cells": [
            {"id": 1, "visualizationType": "Map"},
            {"id": 2, "row": 5, "position": 1},
            "skip-me",
        ],
    })
    assert layout["cellLayout"] == [
        {"row": 0, "position": 0, "width": 1050, "height": 650},
        {"row": 5, "position": 1, "width": 960},
    ]


def test_document_image_source_helper_functions_cover_more_formats_and_name_paths(
    tmp_path: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image_path = tmp_path / "diagram.svg"
    image_path.write_text("<svg></svg>")

    assert _is_file_like_image_input(io.BytesIO(b"payload")) is True
    assert _is_local_path_string(str(image_path)) is True
    assert _is_url_like_image_source("data:image/png;base64,AAAA") is True
    assert _is_document_image_location("/documents/alerts/alert-1/files/1/content") is True
    assert _looks_like_local_image_path("images/photo.jpg") is True
    assert _looks_like_local_image_path("/documents/alerts/1/files/1/content") is False

    assert _sniff_image_bytes(b"\xff\xd8\xffpayload") == ("insight-image.jpg", "image/jpeg")
    assert _sniff_image_bytes(b"GIF89apayload") == ("insight-image.gif", "image/gif")
    assert _sniff_image_bytes(b"BMpayload") == ("insight-image.bmp", "image/bmp")
    assert _sniff_image_bytes(b"II*\x00payload") == ("insight-image.tiff", "image/tiff")
    assert _sniff_image_bytes(b"RIFFxxxxWEBPpayload") == ("insight-image.webp", "image/webp")
    assert _sniff_image_bytes(b"<?xml version='1.0'?><svg></svg>") == (
        "insight-image.svg",
        "image/svg+xml",
    )

    assert _image_name_from_contents(image_path) == "diagram.svg"
    assert _image_name_from_contents(str(image_path)) == "diagram.svg"
    assert _image_name_from_contents({"annotations": {"imageName": "from-annotations"}}) == (
        "from-annotations"
    )
    assert _image_name_from_contents(SimpleNamespace(name="/tmp/evidence.png")) == "evidence.png"
    monkeypatch.setattr(Path, "exists", lambda self: (_ for _ in ()).throw(OSError("boom")))
    assert _is_local_path_string("broken-path.png") is False


def test_sheet_handle_crud_and_image_payload_helpers_cover_additional_branches() -> None:
    runtime = _SheetRuntimeOpsStub()
    handle = _SheetHandle(cast(Any, runtime), dict(runtime.sheet))

    assert repr(handle) == "SheetHandle(id=1, name='Sheet')"
    assert handle.to_dict()["id"] == 1
    assert handle.title is None

    handle._scratch = "ok"
    assert handle._scratch == "ok"

    refreshed = handle.refresh()
    assert refreshed is handle

    handle.add_cell({"type": "TEXT", "contents": "after"})
    assert runtime.updated_payloads[-1]["cells"][-1]["id"] == 3

    handle.remove_cell(cell_id=2)
    assert [cell["id"] for cell in runtime.updated_payloads[-1]["cells"]] == [3]

    with pytest.raises(DocumentRuntimeError, match="Cell 99 was not found"):
        handle.move_cell(cell_id=99, position=0)

    handle.delete()
    assert runtime.deleted == [(1, "")]

    missing = _SheetHandle(cast(Any, runtime), {"name": "Missing"})
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        missing.refresh()
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        missing.delete()

    class _NotesHandle(_SheetHandle):
        _sheet_type = "NOTESHEET"

    notes = _NotesHandle(
        cast(Any, _SheetRuntimeStub(SimpleNamespace(id="img-1"))),
        {"id": 5, "name": "Notes", "cells": [{"id": 6, "row": 0, "position": 0}]},
    )
    prepared = notes._place_new_cell(
        {"type": "TEXT", "row": "bad"},
        existing_cells=[{"id": 6, "row": 0, "position": 0}],
    )
    assert prepared["row"] == 1
    assert prepared["position"] == 0
    assert prepared["height"] == 0
    assert prepared["width"] == 0

    assert notes._materialize_image_cell_payload({"type": "TEXT", "contents": "noop"}) == {
        "type": "TEXT",
        "contents": "noop",
    }
    image_payload = notes._materialize_image_cell_payload({
        "type": "IMAGE",
        "contents": {"src": "https://cdn.example.test/image.png"},
    })
    assert image_payload["image"] == "https://cdn.example.test/image.png"

    preserved_payload = notes._materialize_image_cell_payload({
        "type": "IMAGE",
        "contents": {"src": "relative-image-name"},
    })
    assert preserved_payload["contents"] == "relative-image-name"
    assert (
        notes._materialize_image_contents(
            _DictModel({"location": "/documents/alerts/alert-1/files/from-dict/content"})
        )
        == "/documents/alerts/alert-1/files/from-dict/content"
    )
    assert (
        notes._materialize_image_contents(
            _VIDictModel({"location": "https://cdn.example.test/from-vi-dict.png"})
        )
        == "https://cdn.example.test/from-vi-dict.png"
    )
    dict_model = _DictModel({"location": 7})
    vi_dict_model = _VIDictModel({"location": 8})
    assert notes._materialize_image_contents(dict_model) is dict_model
    assert notes._materialize_image_contents(vi_dict_model) is vi_dict_model
    assert notes._materialize_image_contents({"src": 7, "label": "raw"}) == {
        "src": 7,
        "label": "raw",
    }

    class _FallbackNotesHandle(_NotesHandle):
        def _materialize_image_source(self, source: Any, **kwargs: Any) -> Any:
            return object()

    fallback = _FallbackNotesHandle(cast(Any, _SheetRuntimeStub(SimpleNamespace(id="img-2"))), {})
    assert fallback._materialize_image_contents({"src": "preserve-me"}) == "preserve-me"

    runtime.sheet = None
    missing_sheet = _SheetHandle(cast(Any, runtime), {"id": 9, "name": "Gone"})
    with pytest.raises(DocumentRuntimeError, match="9 was not found"):
        missing_sheet.refresh()
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        _SheetHandle(cast(Any, runtime), {"name": "No id"})._merge_payload(lambda fresh: fresh)


# The child image attach was a POST to .../children/{type}/{id}/files,
# which the Data Hub spec does not define and the service answered 405. It is now
# a CREATE file operation on the child entry, written with the parent.
def _child_image_runtime(
    monkeypatch: pytest.MonkeyPatch, write: Callable[[list[Any]], None]
) -> tuple[ChildDocumentRuntime, FakeDatahubAPI, list[str]]:
    import sasvi._document_runtime_children as children_mod

    api = FakeDatahubAPI()
    deleted: list[str] = []
    api.delete_detached_file = lambda **kwargs: deleted.append(kwargs["file_id"])  # type: ignore[assignment]

    def fake_rewrite(**kwargs: Any) -> tuple[Any, list[Any]]:
        assert (kwargs["parent_type"], kwargs["child_type"]) == ("person", "person_address")
        locked = [{"id": "child-1", "fieldValues": {"street": "x"}}, {"id": "child-2"}]
        written = [dict(child) for child in kwargs["mutate"](locked)]
        write(written)
        return SimpleNamespace(), locked

    monkeypatch.setattr(children_mod, "_rewrite_children_locked", fake_rewrite)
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
    return runtime, api, deleted


def test_child_image_attach_is_a_create_file_operation_on_the_child(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written: list[list[Any]] = []
    api_holder: list[FakeDatahubAPI] = []

    def write(children: list[Any]) -> None:
        written.append(children)
        body = children[0]["fileOperations"][0]["body"]
        api_holder[0].child_attachments[("person_address", "child-1")] = [
            AttachmentFile.from_dict(body)
        ]

    runtime, api, deleted = _child_image_runtime(monkeypatch, write)
    api_holder.append(api)
    image = runtime.upload_image(
        file=b"\x89PNG\r\n\x1a\n", name="c.png", content_type="image/png", category="scan"
    )

    (children,) = written
    (operation,) = children[0]["fileOperations"]
    assert operation["method"] == "CREATE"
    assert operation["body"]["category"] == "scan"
    assert operation["body"]["name"] == "c.png"
    assert "fileOperations" not in children[1]
    assert str(image.id) == operation["body"]["id"]
    assert deleted == []


def test_a_refused_child_image_attach_deletes_the_stored_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sasvi.errors import DocumentOperationError

    def refuse(children: list[Any]) -> None:
        raise DocumentOperationError("refused", status_code=400)

    runtime, _, deleted = _child_image_runtime(monkeypatch, refuse)
    with pytest.raises(DocumentOperationError, match="refused"):
        runtime.upload_image(file=b"\x89PNG\r\n\x1a\n", name="c.png", content_type="image/png")
    assert len(deleted) == 1


def test_an_uncertain_child_image_attach_keeps_the_stored_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sasvi.errors import MalformedResponseError, NetworkError

    def lost(children: list[Any]) -> None:
        raise NetworkError("reset", outcome_unknown=True)

    runtime, _, deleted = _child_image_runtime(monkeypatch, lost)
    with pytest.raises(NetworkError):
        runtime.upload_image(file=b"\x89PNG\r\n\x1a\n", name="c.png", content_type="image/png")
    assert deleted == []

    runtime, _, deleted = _child_image_runtime(monkeypatch, lambda children: None)
    with pytest.raises(MalformedResponseError):
        runtime.upload_image(file=b"\x89PNG\r\n\x1a\n", name="c.png", content_type="image/png")
    assert deleted == []


# The child image delete sent DELETE .../children/{type}/{id}/files/{id},
# a route the Data Hub spec does not define (live: 405). It now deletes through
# the documented file route on the child itself, guarded by the file's ETag.
class _RecordingHTTPX:
    def __init__(self, on_delete: Callable[[], httpx2.Response]) -> None:
        self.base_url = httpx2.URL("https://viya.example.test/svi-datahub")
        self.calls: list[tuple[str, str, dict[str, str]]] = []
        self._on_delete = on_delete

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        self.calls.append((method, url, dict(kwargs.get("headers") or {})))
        if method == "head":
            return httpx2.Response(200, headers={"ETag": '"3"'})
        return self._on_delete()


def _child_delete_runtime(
    on_delete: Callable[[FakeDatahubAPI], httpx2.Response],
) -> tuple[ChildDocumentRuntime, _RecordingHTTPX]:
    api = FakeDatahubAPI()
    key = ("note type", "child/1")
    api.child_attachments[key] = [
        AttachmentFile.from_dict({
            "id": "66666666-6666-6666-6666-666666666666",
            "type": "image/png",
        })
    ]
    client = _RecordingHTTPX(lambda: on_delete(api))
    api._client = _GeneratedClient(cast(Any, client))
    runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="note type",
        child_id="child/1",
        snapshot=PlainDocument.from_dict({"id": "child/1", "fieldValues": {}}),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    return runtime, client


def test_child_image_delete_uses_the_documented_file_route_on_the_child() -> None:
    def remove(api: FakeDatahubAPI) -> httpx2.Response:
        api.child_attachments[("note type", "child/1")] = []
        return httpx2.Response(204)

    runtime, client = _child_delete_runtime(remove)
    runtime.delete_image(attachment_id="66666666-6666-6666-6666-666666666666")

    path = "/documents/note%20type/child%2F1/files/66666666-6666-6666-6666-666666666666"
    assert client.calls == [("head", path, {}), ("delete", path, {"If-Match": '"3"'})]
    assert all("/children/" not in url for _, url, _ in client.calls)


def test_child_image_delete_reports_a_stale_version_and_a_lingering_image() -> None:
    from sasvi.errors import DocumentConflictError

    runtime, _ = _child_delete_runtime(lambda api: httpx2.Response(412))
    with pytest.raises(DocumentConflictError) as conflict:
        runtime.delete_image(attachment_id="66666666-6666-6666-6666-666666666666")
    assert conflict.value.status_code == 412

    runtime, _ = _child_delete_runtime(lambda api: httpx2.Response(204))
    with pytest.raises(DocumentRuntimeError, match="still listed"):
        runtime.delete_image(attachment_id="66666666-6666-6666-6666-666666666666")

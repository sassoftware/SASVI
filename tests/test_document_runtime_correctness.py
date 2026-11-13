# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: document-runtime correctness bugs.

- ``DocumentRuntime.upload_image`` previously consumed the file-like
  input twice and silently uploaded zero bytes when the caller passed an
  unnamed BinaryIO. It now reads nothing and the upload streams it.
- Workspace sheets are hydrated with SAND-synthesized graph nodes that
  must not round-trip back into the canonical document on subsequent saves.
- ``create_insight`` / ``create_workspace`` previously inserted a
  duplicate sheet when the first PATCH succeeded but the server response did
  not include the new sheet.
"""

from __future__ import annotations

import io
from typing import Any

import pytest

from sasvi._document_runtime_sheets import (
    HYDRATED_MARKER,
    _sanitize_sheet_cell_payload,
    _sanitize_sheet_payload,
)

# ---------------------------------------------------------------------------
# Sanitization strips synthesized graph state when the marker is set.
# ---------------------------------------------------------------------------


def test_sanitize_strips_synthesized_graph_nodes_when_marker_present() -> None:
    """``__sasvi_hydrated__`` on networkData must cause nodes/links/numNodes to be stripped."""

    cell = {
        "type": "WORKSHEET_CELL",
        "visualizationType": "Network",
        "networkData": {
            "nodes": {"person~1": {"id": "person~1"}},
            "links": [{"source": "person~1", "target": "person~2"}],
            "numNodes": 1,
            "layout": "force-directed",
            HYDRATED_MARKER: True,
        },
    }
    sanitized = _sanitize_sheet_cell_payload(cell)
    assert "nodes" not in sanitized["networkData"]
    assert "links" not in sanitized["networkData"]
    assert "numNodes" not in sanitized["networkData"]
    assert HYDRATED_MARKER not in sanitized["networkData"]
    # User-curated fields survive.
    assert sanitized["networkData"]["layout"] == "force-directed"


def test_sanitize_preserves_unhydrated_graph_nodes() -> None:
    """A cell without the marker is untouched — user-curated graphs survive round-trip."""

    cell = {
        "type": "WORKSHEET_CELL",
        "networkData": {
            "nodes": {"user~1": {"id": "user~1"}},
            "links": [],
            "numNodes": 1,
        },
    }
    sanitized = _sanitize_sheet_cell_payload(cell)
    assert sanitized["networkData"]["nodes"] == {"user~1": {"id": "user~1"}}
    assert sanitized["networkData"]["numNodes"] == 1


def test_sanitize_sheet_payload_propagates_marker_strip_into_cells() -> None:
    """Top-level ``_sanitize_sheet_payload`` must propagate the cell-level marker strip."""

    sheet_payload = {
        "type": "WORKSHEET",
        "name": "Investigation",
        "cells": [
            {
                "type": "WORKSHEET_CELL",
                "networkData": {
                    "nodes": {"a": {}},
                    "links": [],
                    "numNodes": 1,
                    HYDRATED_MARKER: True,
                },
            }
        ],
    }
    sanitized = _sanitize_sheet_payload(sheet_payload)
    cell = sanitized["cells"][0]
    assert "nodes" not in cell["networkData"]


# ---------------------------------------------------------------------------
# upload_image reads the file-like exactly once.
# ---------------------------------------------------------------------------


class _OnceReadableStream(io.BytesIO):
    """A BinaryIO whose ``read()`` only succeeds once.

    Models the canonical "open(file, 'rb')" pattern where reading after the
    stream is exhausted returns ``b''``. After the first read the buffer is
    drained and ``read()`` returns empty bytes.
    """

    def __init__(self, payload: bytes, name: str | None = None) -> None:
        super().__init__(payload)
        if name is not None:
            self.name = name  # type: ignore[attr-defined]


def test_upload_image_hands_the_unread_file_like_to_the_upload() -> None:
    """``DocumentRuntime.upload_image`` must not drain the stream before the upload.

    Asserts the fix: the previous implementation read once to derive the
    name, then forwarded the now-empty file-like to ``upload_attachment``
    which read it a second time and uploaded zero bytes. The name now
    comes from the object's ``name``, so ``upload_image`` reads nothing and the
    streamed upload gets the file at its original position.
    """

    from sasvi import _document_runtime_core as runtime_mod

    captured: dict[str, Any] = {}

    class _DummyRuntime:
        def upload_attachment(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return object()

    payload = b"\x89PNG\r\n\x1a\nIHDR..."
    file_like = _OnceReadableStream(payload, name="image.png")

    # Bind upload_image as if it were on _DummyRuntime, then invoke with our stub.
    upload_image = runtime_mod.DocumentRuntime.upload_image
    upload_image(_DummyRuntime(), file=file_like)  # type: ignore[arg-type]

    assert captured["file"] is file_like
    assert file_like.tell() == 0
    assert file_like.read() == payload
    assert captured["name"] == "image.png"
    assert captured["content_type"] == "image/png"


# ---------------------------------------------------------------------------
# create_insight / create_workspace do not duplicate-add on missing echo.
# ---------------------------------------------------------------------------


def test_create_insight_does_not_issue_second_add_on_missing_echo() -> None:
    """``create_insight`` must fall back to ``get_sheet`` (not a second PATCH) when
    ``_find_created_sheet`` returns None.

    The check is structural — we inspect the source AST to assert exactly one
    ``_write_sheets`` call within ``create_insight``, which is
    a deterministic regression check for the fix. It is a supplementary
    guard; the behaviour tests below count the writes the server receives.
    """

    import ast
    from pathlib import Path

    from sasvi import _document_runtime_sheet_ops as runtime_mod

    source = Path(runtime_mod.__file__).read_text()
    tree = ast.parse(source)
    target = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "create_insight":
            target = node
            break
    assert target is not None

    patch_calls = 0
    for child in ast.walk(target):
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
            if child.func.attr == "_write_sheets":
                patch_calls += 1
    assert patch_calls == 1, (
        f"create_insight should issue exactly one PATCH; found {patch_calls}. "
        "Regression: the duplicate add has returned."
    )


def test_create_workspace_does_not_issue_second_add_on_missing_echo() -> None:
    """Same structural check on ``create_workspace`` — exactly one PATCH op.

    A supplementary guard: the behaviour test below counts the writes.
    """

    import ast
    from pathlib import Path

    from sasvi import _document_runtime_sheet_ops as runtime_mod

    source = Path(runtime_mod.__file__).read_text()
    tree = ast.parse(source)
    target = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "create_workspace":
            target = node
            break
    assert target is not None

    patch_calls = 0
    for child in ast.walk(target):
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
            if child.func.attr == "_write_sheets":
                patch_calls += 1
    assert patch_calls == 1


# The two AST checks above count ``_write_sheets`` call sites,
# so wrapping the one call in a two-pass loop still passes them. The behaviour
# tests below drive the real create path against a recording fake server whose
# PATCH response leaves the new sheet out (the trigger), and count the
# writes that actually reach the server.


class _MissingEchoHTTPXClient:
    """Delegates to the fake data hub, records PATCHes, and drops their ``sheets``."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.base_url = inner.base_url
        self.patch_bodies: list[list[dict[str, Any]]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> Any:
        import httpx2

        response = self._inner.request(method, url, **kwargs)
        if method.lower() != "patch" or not url.startswith("/documents/"):
            return response
        self.patch_bodies.append(list(kwargs.get("json", [])))
        body = response.json()
        body.pop("sheets", None)
        return httpx2.Response(response.status_code, json=body, headers=response.headers)


def _missing_echo_server(sheet_type: str) -> tuple[Any, _MissingEchoHTTPXClient]:
    from tests.test_insights import FakeDatahubAPI, FakeHTTPXClient, _make_sheet

    other = "WORKSHEET" if sheet_type == "NOTESHEET" else "NOTESHEET"
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=11, name="Existing", type_=other)])
    recorder = _MissingEchoHTTPXClient(FakeHTTPXClient(api))
    api._client = type(
        "GeneratedClient",
        (),
        {"raise_on_unexpected_status": False, "get_httpx_client": lambda _self: recorder},
    )()
    return api, recorder


def _assert_one_sheet_write(api: Any, recorder: _MissingEchoHTTPXClient, sheet_type: str) -> None:
    assert len(recorder.patch_bodies) == 1, (
        f"expected one PATCH, the server received {len(recorder.patch_bodies)}; "
        "Regression: the duplicate add has returned."
    )
    (operations,) = recorder.patch_bodies
    assert [(op["op"], op["path"]) for op in operations] == [("add", "/sheets")]
    created = [sheet for sheet in api.sheets if sheet.to_dict().get("type") == sheet_type]
    assert len(created) == 1, f"expected one new {sheet_type}, found {len(created)}"


def test_create_insight_writes_once_when_the_patch_response_omits_the_sheet() -> None:
    """One sheet created, one add op, found again by a refresh."""
    from tests.test_insights import client_document

    api, recorder = _missing_echo_server("NOTESHEET")

    insight = client_document(api).insights.create(name="New Insight")

    _assert_one_sheet_write(api, recorder, "NOTESHEET")
    assert insight.name == "New Insight"
    assert insight.id != 11


def test_create_workspace_writes_once_when_the_patch_response_omits_the_sheet() -> None:
    """The workspace path keeps the same single-write contract."""
    from tests.test_insights import client_document

    api, recorder = _missing_echo_server("WORKSHEET")

    workspace = client_document(api).workspaces.create(name="New Canvas")

    _assert_one_sheet_write(api, recorder, "WORKSHEET")
    assert workspace.name == "New Canvas"
    assert workspace.id != 11


def test_upload_folder_uri_cache_is_populated_once_under_concurrency() -> None:
    """Concurrent resolvers must agree on one cached folder URI."""

    import time
    from concurrent.futures import ThreadPoolExecutor
    from typing import Any, cast

    from sasvi._document_runtime_files import _resolve_managed_upload_folder_uri
    from sasvi._generated.folders.models.folder import Folder

    class _SlowFoldersAPI:
        def __init__(self) -> None:
            self.calls = 0

        def get_folder_item(self, **kwargs: Any) -> Folder:
            self.calls += 1
            time.sleep(0.01)
            return Folder(id="folder-1")

    folders_api = _SlowFoldersAPI()
    cache: dict[tuple[str | None, str | None], str] = {}

    def _resolve() -> str:
        return _resolve_managed_upload_folder_uri(
            folders_api=cast(Any, folders_api),
            upload_folder_path="/uploads",
            upload_folder_uri=None,
            cache=cache,
            context="test upload",
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: _resolve(), range(8)))

    assert set(results) == {"/folders/folders/folder-1"}
    assert cache == {("/uploads", None): "/folders/folders/folder-1"}
    # The network lookup runs outside the lock, so duplicates are allowed —
    # but the cache must serve subsequent calls without further lookups.
    calls_after_warmup = folders_api.calls
    assert _resolve() == "/folders/folders/folder-1"
    assert folders_api.calls == calls_after_warmup


class _StubGenerated:
    """A generated Data Hub client around a recording HTTP stub.

    The attachment HEAD and DELETE run through the generated operations, which
    call ``get_httpx_client().request(**kwargs)`` and read
    ``raise_on_unexpected_status``.
    """

    raise_on_unexpected_status = True

    def __init__(self, http: Any) -> None:
        self._http = http

    def get_httpx_client(self) -> Any:
        return self._http


def _attachment_delete_runtime(responses: list[Any], sent: list[dict[str, Any]]) -> Any:
    from typing import cast

    from sasvi._document_runtime_core import DocumentRuntime
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument

    class _StubHttpx:
        def request(self, method: str, url: str, **kwargs: Any) -> Any:
            sent.append({"method": method, "url": url, **kwargs})
            return responses.pop(0)

    runtime = DocumentRuntime(
        datahub_api=cast(Any, object()),
        document_type="alerts",
        document_id="alert-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "alert-1",
            "objectTypeName": "alerts",
            "fieldValues": {},
        }),
    )
    runtime._generated_client = lambda: _StubGenerated(_StubHttpx())  # type: ignore[method-assign]
    runtime._current_attachment_if_match = (  # type: ignore[method-assign]
        lambda *, attachment_id: '"v1"'
    )
    return runtime


def test_delete_attachment_412_raises_a_conflict_and_sends_nothing_else(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A 412 used to be resent without If-Match."""
    import logging

    import httpx2

    from sasvi.errors import DocumentConflictError

    sent: list[dict[str, Any]] = []
    runtime = _attachment_delete_runtime([httpx2.Response(412), httpx2.Response(204)], sent)

    with (
        caplog.at_level(logging.WARNING, logger="sasvi._document_runtime_attachments"),
        pytest.raises(DocumentConflictError, match="answered 412") as raised,
    ):
        runtime._delete_attachment_known(attachment_id="attach-1", attachment=object())

    assert raised.value.status_code == 412
    assert [(call["url"], call["headers"]) for call in sent] == [
        ("/documents/alerts/alert-1/files/attach-1", {"If-Match": '"v1"'}),
    ]
    assert not any("without If-Match" in record.message for record in caplog.records)


def test_delete_attachment_412_on_the_legacy_route_raises_a_conflict() -> None:
    """The legacy route gets the same If-Match and the same fail-closed 412."""
    import httpx2

    from sasvi.errors import DocumentConflictError

    sent: list[dict[str, Any]] = []
    runtime = _attachment_delete_runtime([httpx2.Response(405), httpx2.Response(412)], sent)

    with pytest.raises(DocumentConflictError):
        runtime._delete_attachment_known(attachment_id="attach-1", attachment=object())

    assert [call["url"].rsplit("/", 2)[-2] for call in sent] == ["files", "attachments"]
    assert all(call["headers"] == {"If-Match": '"v1"'} for call in sent)


def test_delete_attachment_412_end_to_end_sends_one_guarded_delete() -> None:
    """HEAD for the ETag, one guarded DELETE, a conflict, and nothing after it."""
    from typing import cast

    import httpx2

    from sasvi._document_runtime_core import DocumentRuntime
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
    from sasvi._generated.datahub.models.file import File
    from sasvi.errors import DocumentConflictError

    calls: list[tuple[str, str, str | None]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append((request.method, request.url.path, request.headers.get("If-Match")))
        if request.method == "HEAD":
            return httpx2.Response(200, headers={"ETag": '"v1"'})
        if request.method == "DELETE" and "If-Match" in request.headers:
            return httpx2.Response(412, json={"message": "stale"})
        return httpx2.Response(204)

    class _Generated:
        def __init__(self) -> None:
            self._client = httpx2.Client(
                transport=httpx2.MockTransport(handler), base_url="https://t.example/svi-datahub"
            )

        def get_httpx_client(self) -> httpx2.Client:
            return self._client

    class _Datahub:
        _client = _Generated()

        def get_document_attachment(self, **kwargs: Any) -> Any:
            return File.from_dict({
                "id": kwargs["attachment_id"],
                "name": "a",
                "type": "text/plain",
                "size": 1,
            })

    runtime = DocumentRuntime(
        datahub_api=cast(Any, _Datahub()),
        document_type="case",
        document_id="c-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "c-1",
            "objectTypeName": "case",
            "fieldValues": {},
        }),
    )
    attachment_id = "11111111-2222-3333-4444-555555555555"
    with pytest.raises(DocumentConflictError) as raised:
        runtime.delete_attachment(attachment_id=attachment_id)

    files_route = f"/svi-datahub/documents/case/c-1/files/{attachment_id}"
    assert calls == [
        ("HEAD", files_route, None),
        ("DELETE", files_route, '"v1"'),
    ]
    assert raised.value.status_code == 412


@pytest.mark.parametrize("head", [404, 200])
def test_delete_attachment_without_an_etag_is_sent_unguarded_and_logged(
    caplog: pytest.LogCaptureFixture, head: int
) -> None:
    """The one unguarded case, a route that gives no ETag, logs a WARNING."""
    import logging
    from typing import cast

    import httpx2

    from sasvi._document_runtime_core import DocumentRuntime
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument

    sent: list[dict[str, Any]] = []

    class _StubHttpx:
        def request(self, method: str, url: str, **kwargs: Any) -> Any:
            sent.append({"method": method, "url": url, **kwargs})
            if method == "head":
                return httpx2.Response(head)
            return httpx2.Response(204)

    runtime = DocumentRuntime(
        datahub_api=cast(Any, object()),
        document_type="alerts",
        document_id="alert-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "alert-1",
            "objectTypeName": "alerts",
            "fieldValues": {},
        }),
    )
    runtime._generated_client = lambda: _StubGenerated(_StubHttpx())  # type: ignore[method-assign]
    runtime._wait_for_attachment_absent = (  # type: ignore[method-assign]
        lambda *, attachment_id: True
    )

    with caplog.at_level(logging.WARNING, logger="sasvi._document_runtime_attachments"):
        runtime._delete_attachment_known(attachment_id="attach-1", attachment=object())

    assert [call["method"] for call in sent] == ["head", "delete"]
    assert sent[1]["headers"] == {}
    assert any("without If-Match" in record.message for record in caplog.records)


def test_sheet_write_on_an_etag_less_tenant_uses_the_version_read_under_the_lock(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The version fallback came from the handle's snapshot, as old as the handle."""
    import logging

    from sasvi._generated.datahub.types import Response
    from tests.test_insights import FakeDatahubAPI, FakeHTTPXClient, client_document

    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})
    api.headers_for_document_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200, content=b"", headers={}, parsed=None
    )
    inner = FakeHTTPXClient(api)
    sent: list[tuple[str, dict[str, Any]]] = []

    class _Recording:
        def request(self, method: str, url: str, **kwargs: Any) -> Any:
            sent.append((method.lower(), dict(kwargs.get("headers") or {})))
            return inner.request(method, url, **kwargs)

    api._client = type(
        "GeneratedClient",
        (),
        {"raise_on_unexpected_status": False, "get_httpx_client": lambda _self: _Recording()},
    )()
    document = client_document(api)
    # Another writer moves the document on after the handle was bound.
    api.field_values["version"] = 8

    with caplog.at_level(logging.WARNING):
        document.insights.create(name="Fresh Notes")

    patches = [headers.get("If-Match") for method, headers in sent if method == "patch"]
    assert patches == ["8"]
    assert not [r for r in caplog.records if "retrying without a precondition" in r.message]


def _runtime_with_client(api: Any, client: Any) -> Any:
    from typing import cast

    from sasvi._document_runtime_core import DocumentRuntime
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument

    api._client = client
    return DocumentRuntime(
        datahub_api=cast(Any, api),
        document_type="alerts",
        document_id="alert-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "alert-1",
            "objectTypeName": "alerts",
            "fieldValues": {},
        }),
    )


def test_relationship_listing_fallbacks_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    """The count route and the catalogue fell back without a log line."""
    import json
    import logging

    import httpx2

    from sasvi._generated.datahub.types import Response
    from sasvi.errors import DocumentOperationError
    from tests.test_document_runtime import _GeneratedClient, _HTTPXSequenceClient
    from tests.test_insights import FakeDatahubAPI

    api = FakeDatahubAPI()

    def _forbidden(**kwargs: Any) -> Any:
        raise DocumentOperationError("count forbidden", status_code=403)

    api.get_count_links = _forbidden  # type: ignore[attr-defined]
    api.get_relationship_link_or_links_detailed = lambda **kwargs: Response(  # type: ignore[assignment]
        status_code=200, content=json.dumps({"items": []}).encode(), headers={}, parsed=None
    )
    runtime = _runtime_with_client(
        api, _GeneratedClient(_HTTPXSequenceClient(httpx2.Response(403, json={"message": "no"})))
    )

    with caplog.at_level(logging.WARNING, logger="sasvi._document_runtime_relationships"):
        assert runtime.list_relationships() == []

    messages = [record.message for record in caplog.records]
    assert any("link counts" in m and "count forbidden" in m for m in messages)
    assert any("relationship types" in m and "403" in m for m in messages)


def test_workspace_hydration_failure_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    """A search outage left the workspace graph empty with nothing in the logs."""
    import logging
    from types import SimpleNamespace
    from typing import cast

    from sasvi._document_runtime_core import DocumentRuntime
    from sasvi._document_runtime_workspace_graph import workspace_graph_from_documents
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
    from sasvi.errors import SearchOperationError
    from tests.test_insights import FakeDatahubAPI

    def _down(**kwargs: Any) -> Any:
        raise SearchOperationError("search is down")

    runtime = DocumentRuntime(
        datahub_api=cast(Any, FakeDatahubAPI()),
        sand_api=cast(Any, SimpleNamespace(graph_search=_down)),
        document_type="alerts",
        document_id="alert-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "alert-1",
            "objectTypeName": "alerts",
            "fieldValues": {},
        }),
    )

    with caplog.at_level(logging.WARNING, logger="sasvi._document_runtime_workspace_graph"):
        assert (
            workspace_graph_from_documents(
                [{"type": "alerts", "id": "alert-1"}],
                sand_api=runtime.sand_api,
                document_type=runtime.document_type,
                document_id=runtime.document_id,
            )
            is None
        )

    assert any(
        "workspace graph" in record.message and "search is down" in record.message
        for record in caplog.records
    )

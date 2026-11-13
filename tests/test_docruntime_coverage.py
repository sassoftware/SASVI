# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi._document_runtime import ChildDocumentRuntime, DocumentRuntimeError
from sasvi._generated.datahub.models.document import Document as PlainDocument
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.datahub.models.file import File as AttachmentFile
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.documents import DocumentCollection
from sasvi.documents._children import (
    ChildDocument,
    ChildDocumentCollection,
    ChildrenManager,
)
from sasvi.documents._document import Document
from sasvi.errors import DocumentOperationError, MalformedResponseError
from tests.test_insights import (
    FakeDatahubAPI,
    FakeFilesAPI,
    FakeFoldersAPI,
    client_document,
)

_UUID_A = "11111111-1111-1111-1111-111111111111"
_UUID_B = "22222222-2222-2222-2222-222222222222"


def _documents(api: FakeDatahubAPI) -> DocumentCollection:
    return DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
        sand_api=None,
    )


# ---------------------------------------------------------------------------
# DocumentRuntime — lifecycle sync + async twins
# ---------------------------------------------------------------------------


def test_to_dict_issues_no_requests_at_all() -> None:
    # to_dict() read is_checked_out_by_me and the entity-type metadata,
    # so serializing a document issued up to two blocking HTTP GETs. The CLI's
    # generic JSON conversion calls to_dict() on anything that has one and
    # recurses into lists, so rendering N documents cost up to 2N requests from
    # a json.dumps call site.
    api = FakeDatahubAPI(field_values={"title": "Loaded", "version": 3})
    document = client_document(api)
    api.calls.clear()

    snapshot = document.to_dict()

    assert api.calls == []
    assert snapshot["document_type"] == "alerts"
    assert snapshot["fields"]["title"] == "Loaded"
    # Unloaded metadata is represented, not fetched and not invented.
    assert snapshot["entity_type_mode"] is None
    assert snapshot["is_external"] is None
    # And the lock fields are gone rather than silently stale.
    assert "is_checked_out_by_me" not in snapshot
    assert "checkout_status" not in snapshot


def test_to_dict_reports_entity_metadata_once_it_is_loaded() -> None:
    # `None` means "not loaded", not "false". Once something else has
    # paid for the metadata, the snapshot reports it without fetching again.
    api = FakeDatahubAPI(field_values={"title": "Loaded", "version": 3})
    document = client_document(api)
    assert document.fetch_entity_type_mode() == "MANAGED"  # loads the entity type
    api.calls.clear()

    snapshot = document.to_dict()

    assert api.calls == []
    assert snapshot["entity_type_mode"] == "MANAGED"
    assert snapshot["is_external"] is False


def test_checkout_state_is_an_explicit_fetch_in_both_modes() -> None:
    # The lock read that to_dict() used to hide. It is still one request,
    # it is just now a request the caller asked for.
    api = FakeDatahubAPI(field_values={"title": "Loaded", "version": 3})
    document = client_document(api)
    api.calls.clear()

    state = document.checkout_state()
    assert [name for name, _ in api.calls] == ["get_is_document_locked"]
    assert set(state) == {"is_checked_out_by_me", "checkout_status"}

    api.calls.clear()
    async_state = asyncio.run(document.checkout_state_async())
    assert [name for name, _ in api.calls] == ["get_is_document_locked_async"]
    assert async_state == state


def _metadata_calls(api: FakeDatahubAPI) -> list[str]:
    """Names of every entity-type metadata call the fake recorded."""
    return [name for name, _ in api.calls if name.startswith("get_stored_object_by_name")]


def test_async_update_never_touches_the_sync_metadata_client() -> None:
    # update_field_values_async ran assert_mutable() and
    # _serialize_field_values() before its first await, and both reached the
    # SYNCHRONOUS get_stored_object_by_name. Two blocking HTTP round trips ran
    # on the event loop before the coroutine yielded once.
    #
    # forbid_sync_metadata turns reaching the sync client into a hard failure,
    # which proves dispatch without timing anything.
    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7}, forbid_sync_metadata=True)
    document = client_document(api)
    api.calls.clear()

    asyncio.run(document.update_async({"title": "After"}))

    assert _metadata_calls(api) == ["get_stored_object_by_name_async"]
    # The write itself still runs under the async lock, precondition and patch.
    names = [name for name, _ in api.calls]
    assert names.index("get_stored_object_by_name_async") < names.index(
        "create_document_lock_async"
    )
    assert "patch_document_async" in names
    assert "delete_document_lock_async" in names


def test_each_update_fetches_entity_metadata_exactly_once() -> None:
    # assert_mutable() cached only the MANAGED/SOURCE mode string, never
    # the EntityType, so _serialize_field_values() refetched unconditionally.
    # Every update cost two identical metadata GETs, in BOTH modes.
    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})
    document = client_document(api)
    api.calls.clear()
    document.update({"title": "After"})
    assert _metadata_calls(api) == ["get_stored_object_by_name"]

    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})
    document = client_document(api)
    api.calls.clear()
    asyncio.run(document.update_async({"title": "After"}))
    assert _metadata_calls(api) == ["get_stored_object_by_name_async"]


def test_an_external_entity_type_is_refused_in_both_modes() -> None:
    # The mutability check runs on an already-fetched entity type, so
    # the refusal must still fire, and still only cost one metadata read.
    for mode in ("sync", "async"):
        api = FakeDatahubAPI(
            field_values={"title": "Before", "version": 7},
            entity_type_mode="SOURCE",
            forbid_sync_metadata=(mode == "async"),
        )
        document = client_document(api)
        api.calls.clear()
        with pytest.raises(DocumentRuntimeError, match="SOURCE entity type"):
            if mode == "sync":
                document.update({"title": "After"})
            else:
                asyncio.run(document.update_async({"title": "After"}))
        assert len(_metadata_calls(api)) == 1, mode
        assert not any(name.startswith("patch_document") for name, _ in api.calls), mode


def test_runtime_refresh_delete_and_field_update_async_twins() -> None:
    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})

    async def _delete_internal_async(**kwargs: Any) -> None:
        api.calls.append(("delete_internal_document_async", kwargs))
        api.deleted = True
        return None

    api.delete_internal_document_async = _delete_internal_async  # type: ignore[attr-defined]

    runtime = cast(Any, client_document(api))._runtime

    # refresh (sync + async) return the freshly fetched snapshot.
    assert runtime.refresh().id == "alert-1"
    assert asyncio.run(runtime.refresh_async()).id == "alert-1"

    # set_field_value async delegates through the async patch path.
    asyncio.run(runtime.set_field_value_async("title", "Async"))
    assert api.field_values["title"] == "Async"
    assert any(name == "patch_document_async" for name, _ in api.calls)

    # Empty updates short-circuit without a patch, both sync and async.
    assert runtime.update_field_values({}) is runtime.snapshot
    assert asyncio.run(runtime.update_field_values_async({})) is runtime.snapshot

    # set_field_value (sync) delegates too.
    runtime.set_field_value("title", "SyncValue")
    assert api.field_values["title"] == "SyncValue"

    # delete_async issues the async delete + async lock lifecycle.
    asyncio.run(runtime.delete_async())
    assert api.deleted is True
    assert any(name == "delete_document_lock_async" for name, _ in api.calls)


def test_runtime_delete_sync_locks_and_deletes() -> None:
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime
    runtime.delete()
    assert api.deleted is True
    names = [name for name, _ in api.calls]
    assert "create_document_lock" in names
    assert "delete_document_lock" in names


def test_runtime_refresh_raises_when_document_missing() -> None:
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime
    api.get_document = lambda **kwargs: None  # type: ignore[assignment]
    with pytest.raises(DocumentRuntimeError, match="was not found"):
        runtime.refresh()

    async def _missing_async(**kwargs: Any) -> None:
        return None

    api.get_document_async = _missing_async  # type: ignore[assignment]
    with pytest.raises(DocumentRuntimeError, match="was not found"):
        asyncio.run(runtime.refresh_async())


# ---------------------------------------------------------------------------
# DocumentRuntime — async attachment helpers
# ---------------------------------------------------------------------------


def test_runtime_async_attachment_helpers_cover_branches() -> None:
    attachment = AttachmentFile.from_dict({"id": _UUID_A, "type": "image/png"})
    api = FakeDatahubAPI()
    api.attachments = [attachment]
    api.attachment_contents[_UUID_A] = b"\x89PNG"
    runtime = cast(Any, client_document(api))._runtime

    assert asyncio.run(runtime.list_attachments_async()) == [attachment]

    async def _none_async(**kwargs: Any) -> None:
        return None

    api.get_document_attachments_async = _none_async  # type: ignore[assignment]
    assert asyncio.run(runtime.list_attachments_async()) == []

    async def _bare_list_async(**kwargs: Any) -> list[AttachmentFile]:
        return [attachment]

    api.get_document_attachments_async = _bare_list_async  # type: ignore[assignment]
    assert asyncio.run(runtime.list_attachments_async()) == [attachment]

    fetched = asyncio.run(runtime.get_attachment_async(attachment_id=_UUID_A))
    assert fetched is not None and str(fetched.id) == _UUID_A
    assert asyncio.run(runtime.get_attachment_async(attachment_id=_UUID_B)) is None

    assert asyncio.run(runtime.download_attachment_async(attachment_id=_UUID_A)) == b"\x89PNG"


def test_runtime_download_attachment_async_error_branches() -> None:
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime

    with pytest.raises(DocumentRuntimeError, match="was not found"):
        asyncio.run(runtime.download_attachment_async(attachment_id=_UUID_A))

    async def _non_bytes(**kwargs: Any) -> dict[str, str]:
        return {"not": "bytes"}

    api.get_file_associated_with_object_async = _non_bytes  # type: ignore[assignment]
    with pytest.raises(DocumentRuntimeError, match="did not return binary content"):
        asyncio.run(runtime.download_attachment_async(attachment_id=_UUID_A))


def test_runtime_download_attachment_sync_error_branches() -> None:
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime
    with pytest.raises(DocumentRuntimeError, match="was not found"):
        runtime.download_attachment(attachment_id=_UUID_A)

    api.get_file_associated_with_object = lambda **kwargs: {"not": "bytes"}  # type: ignore[assignment]
    with pytest.raises(DocumentRuntimeError, match="did not return binary content"):
        runtime.download_attachment(attachment_id=_UUID_A)


# ---------------------------------------------------------------------------
# DocumentRuntime — comments, history, sheets accessors, conditions
# ---------------------------------------------------------------------------


def test_runtime_comment_and_history_accessors() -> None:
    api = FakeDatahubAPI()
    runtime = cast(Any, client_document(api))._runtime

    comments = runtime.create_comment(text="Looks suspicious", category="ANALYST")
    assert len(comments) == 1
    assert comments[0].detail == "Looks suspicious"
    assert runtime.list_comments()[0].detail == "Looks suspicious"

    field_hist = runtime.field_history(field_name="title", version=3)
    assert field_hist.field_name == "title"
    assert field_hist.additional_properties["raw"] == "title@3"


def test_runtime_list_versions_omits_placeholder_sort_and_tolerates_404() -> None:
    """The spec placeholder sort default must be sent as UNSET, never literally."""
    from sasvi._generated.datahub.models.version_summary_collection import (
        VersionSummaryCollection,
    )
    from sasvi._generated.datahub.types import UNSET

    api = FakeDatahubAPI()
    responses: list[Any] = [
        VersionSummaryCollection.from_dict({"items": [{"id": "alert-1", "version": "2"}]}),
        SasError(http_status_code=404, message="no history"),
    ]

    def _versions(**kwargs: Any) -> Any:
        api.calls.append(("get_version_history_summary_document", kwargs))
        return responses.pop(0)

    api.get_version_history_summary_document = _versions  # type: ignore[attr-defined]
    runtime = cast(Any, client_document(api))._runtime

    # The runtime hands back a Page now, so the exhaustive walk above it
    # can see the Data Hub's own count instead of guessing from the page size.
    versions = runtime.list_versions(limit=5)
    assert [item.version for item in versions.items] == ["2"]
    call = next(kwargs for op, kwargs in api.calls if op == "get_version_history_summary_document")
    assert call["sort_by"] is UNSET
    assert call["limit"] == 5 and call["include_display_label"] is True

    assert runtime.list_versions().items == []

    responses.append(VersionSummaryCollection.from_dict({"items": []}))
    runtime.list_versions(sort_by="version:ascending")
    last = [kwargs for op, kwargs in api.calls if op == "get_version_history_summary_document"][-1]
    assert last["sort_by"] == "version:ascending"


def test_runtime_update_comment_category_and_categories() -> None:
    from sasvi._generated.datahub.models.comment import Comment
    from sasvi._generated.datahub.models.comment_category_summary import CommentCategorySummary
    from sasvi.errors import DocumentNotFoundError

    api = FakeDatahubAPI()
    api.comments = [Comment.from_dict({"id": 3, "category": "GENERAL", "detail": "keep me"})]

    def _update(**kwargs: Any) -> Comment:
        api.calls.append(("update_comment", kwargs))
        return cast(Comment, kwargs["body"])

    def _categories(**kwargs: Any) -> list[CommentCategorySummary]:
        api.calls.append(("get_comment_categories", kwargs))
        return [CommentCategorySummary(category="GENERAL", count=1)]

    api.update_comment = _update  # type: ignore[attr-defined]
    api.get_comment_categories = _categories  # type: ignore[attr-defined]
    runtime = cast(Any, client_document(api))._runtime

    updated = runtime.update_comment_category(comment_id=3, category="TRIAGE")
    assert updated.category == "TRIAGE"
    assert updated.detail == "keep me"
    body = next(kwargs for op, kwargs in api.calls if op == "update_comment")["body"]
    assert body.to_dict() == {"id": 3, "category": "TRIAGE", "detail": "keep me"}

    with pytest.raises(DocumentNotFoundError, match="Comment 4"):
        runtime.update_comment_category(comment_id=4, category="TRIAGE")

    categories = runtime.list_comment_categories()
    assert [(item.category, item.count) for item in categories] == [("GENERAL", 1)]


def test_runtime_copy_sheets_replaces_snapshot() -> None:
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
    from sasvi._generated.datahub.models.sheet_copy_selection import SheetCopySelection
    from tests.test_insights import _make_sheet

    api = FakeDatahubAPI()
    copied = EnrichedDocument.from_dict({
        "objectTypeName": "alerts",
        "id": "alert-1",
        "fieldValues": {"title": "Before"},
        "sheets": [_make_sheet(sheet_id=9, name="Copied").to_dict()],
    })
    responses: list[Any] = [copied, None]

    def _copy(**kwargs: Any) -> Any:
        api.calls.append(("create_sheets_copies", kwargs))
        return responses.pop(0)

    api.create_sheets_copies = _copy  # type: ignore[attr-defined]
    runtime = cast(Any, client_document(api))._runtime

    snapshot = runtime.copy_sheets(source_type="investigation", source_id="inv-1", sheet_ids=[4, 5])
    assert snapshot is copied
    assert runtime.snapshot is copied
    call = next(kwargs for op, kwargs in api.calls if op == "create_sheets_copies")
    assert call["object_type_name"] == "alerts" and call["object_id"] == "alert-1"
    body = call["body"]
    assert isinstance(body, SheetCopySelection)
    assert body.to_dict() == {
        "sheetIds": [4, 5],
        "objectTypeName": "investigation",
        "objectId": "inv-1",
    }

    with pytest.raises(DocumentRuntimeError, match="no payload"):
        runtime.copy_sheets(source_type="investigation", source_id="inv-1", sheet_ids=[4])


def test_runtime_list_and_get_sheet_accessors() -> None:
    from tests.test_insights import _make_sheet

    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(sheet_id=1, name="Notes", type_="NOTESHEET"),
            _make_sheet(sheet_id=2, name="Work", type_="WORKSHEET"),
        ]
    )
    runtime = cast(Any, client_document(api))._runtime

    assert {s.id for s in runtime.list_sheets()} == {1, 2}
    assert [s.id for s in runtime.list_sheets(sheet_type="NOTESHEET")] == [1]

    got = runtime.get_sheet(sheet_id=2)
    assert got is not None and got.id == 2
    # A type filter that does not match returns None.
    assert runtime.get_sheet(sheet_id=2, sheet_type="NOTESHEET") is None
    # Unknown sheet id returns None.
    assert runtime.get_sheet(sheet_id=999) is None

    # Empty sheet listing.
    api.get_sheets = lambda **kwargs: None  # type: ignore[assignment]
    assert runtime.list_sheets() == []


def test_runtime_configured_conditions_and_evaluation() -> None:
    api = FakeDatahubAPI()

    def _stored_object(**kwargs: Any) -> EntityType:
        return EntityType.from_dict({
            "name": kwargs["name"],
            "type": "MANAGED",
            "fields": [],
            "styles": [
                {"id": "style-1", "conditionId": "cond-1", "evaluationOrder": 0},
                {"id": "style-2"},  # no conditionId -> skipped
            ],
        })

    api.get_stored_object_by_name = _stored_object  # type: ignore[assignment]

    def _evaluations(**kwargs: Any) -> dict[str, Any]:
        api.calls.append(("create_condition_evaluations", kwargs))
        return {
            "responses": [
                {
                    "requested": {
                        "conditionId": "cond-1",
                        "objectTypeName": "alerts",
                        "objectId": "alert-1",
                    },
                    "result": True,
                }
            ]
        }

    api.create_condition_evaluations = _evaluations  # type: ignore[attr-defined]
    runtime = cast(Any, client_document(api))._runtime

    configured = runtime.configured_conditions()
    assert [c.condition_id for c in configured] == ["cond-1"]

    results = runtime.evaluate_configured_conditions()
    assert len(results) == 1
    assert results[0].condition_id == "cond-1"
    assert results[0].result is True

    # Filtering by a non-matching condition id short-circuits to [].
    assert runtime.evaluate_configured_conditions(condition_ids=["other"]) == []


def test_runtime_delete_relationship_not_found() -> None:
    api = FakeDatahubAPI()
    api.get_relationship_link = lambda **kwargs: None  # type: ignore[attr-defined]
    runtime = cast(Any, client_document(api))._runtime
    with pytest.raises(DocumentRuntimeError, match="was not found"):
        runtime.delete_relationship(relationship_link_id="rel-x")


# ---------------------------------------------------------------------------
# ChildDocumentRuntime — accessors + history
# ---------------------------------------------------------------------------


def _wire_related_documents(api: FakeDatahubAPI, *, child_type: str = "person_address") -> None:
    """Serve child documents from ``api.field_values[child_type]``."""

    def _related(**kwargs: Any) -> Any:
        children = api.field_values.get(child_type, [])
        docs = []
        for child in children:
            payload = dict(child) if isinstance(child, dict) else {}
            docs.append(PlainDocument.from_dict(payload))
        return SimpleNamespace(items=docs)

    async def _related_async(**kwargs: Any) -> Any:
        return _related(**kwargs)

    api.get_related_documents = _related  # type: ignore[attr-defined]
    api.get_related_documents_async = _related_async  # type: ignore[attr-defined]


class _AsyncFakeHTTPX:
    """The fake's raw HTTP client behind ``get_async_httpx_client``."""

    def __init__(self, sync_client: Any) -> None:
        self._sync = sync_client

    async def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        return cast(httpx2.Response, self._sync.request(method, url, **kwargs))


def _wire_async_http(api: FakeDatahubAPI) -> None:
    """Give the fake's generated client the async raw client native child writes use."""
    sync_client = api._client.get_httpx_client()
    api._client.get_async_httpx_client = lambda: _AsyncFakeHTTPX(sync_client)


def _child_runtime(api: FakeDatahubAPI, *, child_id: str = "child-1") -> ChildDocumentRuntime:
    return ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="parent-1",
        child_type="person_address",
        child_id=child_id,
        snapshot=PlainDocument.from_dict({"id": child_id, "fieldValues": {"city": "Denver"}}),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )


def test_child_runtime_refresh_and_field_history() -> None:
    api = FakeDatahubAPI(
        field_values={"person_address": [{"id": "child-1", "fieldValues": {"city": "Denver"}}]}
    )
    _wire_related_documents(api)
    runtime = _child_runtime(api)

    refreshed = runtime.refresh()
    assert refreshed.field_values.additional_properties["city"] == "Denver"

    def _child_field_history(**kwargs: Any) -> dict[str, Any]:
        api.calls.append(("get_child_document_field_value_history", kwargs))
        return {"fieldName": kwargs["field_name"], "version": kwargs["version"]}

    api.get_child_document_field_value_history = _child_field_history  # type: ignore[attr-defined]
    hist = runtime.field_history(field_name="city", version=2)
    assert hist == {"fieldName": "city", "version": 2}


def test_child_runtime_history_summary_matches_child_versions() -> None:
    api = FakeDatahubAPI()

    def _parent_versions(**kwargs: Any) -> Any:
        return SimpleNamespace(items=[SimpleNamespace(version="5")])

    def _child_versions(**kwargs: Any) -> Any:
        return SimpleNamespace(
            items=[
                SimpleNamespace(id="child-1"),
                SimpleNamespace(id="other-child"),
            ]
        )

    api.get_version_history_summary_document = _parent_versions  # type: ignore[attr-defined]
    api.get_version_history_summary_child_document = _child_versions  # type: ignore[attr-defined]

    runtime = _child_runtime(api)
    summary = runtime.history_summary()
    assert summary.count == 1

    # When the parent has no version history the summary is empty.
    api.get_version_history_summary_document = lambda **kwargs: None  # type: ignore[attr-defined]
    empty = runtime.history_summary()
    assert empty.count == 0


def test_child_runtime_set_field_value_persists_through_parent() -> None:
    api = FakeDatahubAPI(
        field_values={"person_address": [{"id": "child-1", "city": "Denver"}]},
        child_entity_types={
            "person_address": EntityType.from_dict({
                "name": "person_address",
                "type": "MANAGED",
                "parentName": "person",
                "fields": [{"name": "city", "dataType": "STRING"}],
            })
        },
    )
    runtime = _child_runtime(api)
    updated = runtime.set_field_value("city", "Boulder")
    assert updated.field_values.additional_properties["city"] == "Boulder"


# ---------------------------------------------------------------------------
# Document wrapper — delegation, properties, async twins
# ---------------------------------------------------------------------------


def _bound_document(api: FakeDatahubAPI) -> Document:
    return cast(Document, client_document(api))


def test_document_wrapper_field_and_update_helpers() -> None:
    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})
    api.get_is_document_locked = lambda **kwargs: True  # type: ignore[attr-defined]
    document = _bound_document(api)

    assert document.document_type == "alerts"
    assert document.document_id == "alert-1"
    assert document.get_field("title") == "Before"
    assert document.get_field("missing", "fallback") == "fallback"
    assert document.require_field("title") == "Before"
    with pytest.raises(KeyError):
        document.require_field("nope")

    # update / update_fields / set_field mutate through the runtime.
    assert document.update({"title": "After"}) is document
    assert api.field_values["title"] == "After"
    assert document.update_fields(title="Kw") is document
    assert api.field_values["title"] == "Kw"
    assert document.set_field("title", "Direct") is document
    assert api.field_values["title"] == "Direct"

    # clear_fields with no names is a no-op returning self; with names it clears.
    assert document.clear_fields() is document
    document.clear_fields("title")
    assert api.field_values["title"] is None

    assert document.checkout_state() == {
        "is_checked_out_by_me": True,
        "checkout_status": "checked_out_by_me",
    }

    snapshot = document.to_dict()
    assert snapshot["document_type"] == "alerts"
    # Lock state is no longer part of the snapshot; ask for it.
    assert document.checkout_state()["is_checked_out_by_me"] is True
    assert isinstance(document.raw_dict(), dict)
    assert document.fetch_entity_type_mode() == "MANAGED"
    assert document.to_dict()["is_external"] is False


def test_document_wrapper_async_twins() -> None:
    api = FakeDatahubAPI(field_values={"title": "Before", "version": 7})

    async def _delete_internal_async(**kwargs: Any) -> None:
        api.deleted = True
        return None

    api.delete_internal_document_async = _delete_internal_async  # type: ignore[attr-defined]
    document = _bound_document(api)

    assert asyncio.run(document.refresh_async()) is document
    assert asyncio.run(document.update_async({"title": "A1"})) is document
    assert api.field_values["title"] == "A1"
    assert asyncio.run(document.update_fields_async(title="A2")) is document
    assert api.field_values["title"] == "A2"
    assert asyncio.run(document.set_field_async("title", "A3")) is document
    assert api.field_values["title"] == "A3"
    asyncio.run(document.delete_async())
    assert api.deleted is True


def test_document_refresh_returns_self() -> None:
    api = FakeDatahubAPI()
    document = _bound_document(api)
    assert document.refresh() is document


def test_document_entity_metadata_accessors_with_present_entity_type() -> None:
    api = FakeDatahubAPI()
    document = _bound_document(api)
    # runtime.entity_type_mode starts None, so this resolves via entity_type().
    assert document.fetch_entity_type_mode() == "MANAGED"
    assert document.to_dict()["entity_type_mode"] == "MANAGED"
    # An entity type with no configured events yields empty item lists.
    assert document.location_items() == []
    assert document.time_items() == []
    assert document.time_location_items() == []


def test_document_entity_type_mode_uses_cached_runtime_mode() -> None:
    api = FakeDatahubAPI()
    document = _bound_document(api)
    cast(Any, document)._runtime.entity_type_mode = "SOURCE"
    assert document.fetch_entity_type_mode() == "SOURCE"
    assert document.to_dict()["is_external"] is True


def test_runtime_entity_field_infos_and_condition_edge_cases() -> None:
    api = FakeDatahubAPI(entity_fields=[EntityTypeField(name="title", data_type="STRING")])
    runtime = cast(Any, client_document(api))._runtime
    # No configured conditions -> evaluate returns [] without hitting the API.
    assert runtime.evaluate_configured_conditions() == []

    # entity_type() returning None makes configured_conditions empty.
    api.get_stored_object_by_name = lambda **kwargs: None  # type: ignore[assignment]
    assert runtime.configured_conditions() == []


def test_child_document_repr_includes_label_and_field_preview() -> None:
    api = FakeDatahubAPI()
    runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, api),
        parent_type="person",
        parent_id="p-1",
        child_type="person_address",
        child_id="c-1",
        snapshot=PlainDocument.from_dict({
            "id": "c-1",
            "fieldValues": {"displayLabel": "Home", "title": "HQ", "name": "Main"},
        }),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    child = ChildDocument(runtime)
    text = repr(child)
    assert "label='Home'" in text
    assert "title='HQ'" in text
    assert child.require_field("title") == "HQ"
    assert child.get_field("missing") is None


def test_child_collection_child_payload_injects_extra_and_parent_id() -> None:
    api = FakeDatahubAPI(
        field_values={"person_id": "parent-1", "person_address": []},
        child_entity_types={
            "person_address": EntityType.from_dict({
                "name": "person_address",
                "type": "MANAGED",
                "parentName": "person",
                "fields": [{"name": "city", "dataType": "STRING"}],
            })
        },
    )
    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    parent = documents.get(entity_type_name="person", document_id="parent-1")
    assert parent is not None
    runtime = cast(Any, parent)._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    child_entity = api.child_entity_types["person_address"]
    payload = collection._child_payload(
        child_entity_type=child_entity,
        field_values={"city": "Denver"},
        extra={"fieldValues": {"city": "Boulder"}, "custom": "keep"},
    )
    # extra fieldValues override the positional field_values.
    assert payload["fieldValues"]["city"] == "Boulder"
    assert payload["custom"] == "keep"
    # The parent id field is backfilled from the parent snapshot.
    assert payload["fieldValues"]["person_id"] == "parent-1"


def test_document_current_tasks_requires_workflows_support() -> None:
    api = FakeDatahubAPI()
    document = _bound_document(api)
    with pytest.raises(DocumentRuntimeError, match="workflow task lookup requires"):
        document.current_tasks()


def test_document_location_and_time_items_empty_without_metadata() -> None:
    api = FakeDatahubAPI()
    api.get_stored_object_by_name = lambda **kwargs: SasError(  # type: ignore[assignment]
        message="none", http_status_code=404
    )
    document = _bound_document(api)
    assert document.location_items() == []
    assert document.time_items() == []
    assert document.time_location_items() == []
    assert document.fetch_entity_type_mode() is None


# ---------------------------------------------------------------------------
# ChildDocument wrapper — delegation + to_thread async twins
# ---------------------------------------------------------------------------


def _child_document(api: FakeDatahubAPI) -> ChildDocument:
    return ChildDocument(_child_runtime(api))


def test_child_document_wrapper_delegation_and_async_twins() -> None:
    api = FakeDatahubAPI(
        field_values={"person_address": [{"id": "child-1", "city": "Denver"}]},
        child_entity_types={
            "person_address": EntityType.from_dict({
                "name": "person_address",
                "type": "MANAGED",
                "parentName": "person",
                "fields": [{"name": "city", "dataType": "STRING"}],
            })
        },
    )
    _wire_related_documents(api)
    _wire_async_http(api)
    child = _child_document(api)

    assert child.parent_type == "person"
    assert child.parent_id == "parent-1"
    assert child.child_type == "person_address"
    assert child.child_id == "child-1"
    assert child.get_field("city") == "Denver"
    with pytest.raises(KeyError):
        child.require_field("missing")

    assert "ChildDocument(" in repr(child)
    assert child.to_dict()["child_type"] == "person_address"
    assert isinstance(child.raw_dict(), dict)
    assert child.fetch_entity_type_mode() == "MANAGED"
    for removed in ("entity_type_mode", "is_external"):
        assert not hasattr(type(child), removed)

    # sync update delegates
    child.update({"city": "Aurora"})
    assert api.field_values["person_address"][0]["fieldValues"]["city"] == "Aurora"

    # native async twins
    assert asyncio.run(child.refresh_async()) is child
    assert asyncio.run(child.update_async({"city": "Lyons"})) is child
    assert api.field_values["person_address"][0]["fieldValues"]["city"] == "Lyons"
    assert asyncio.run(child.update_fields_async(city="Erie")) is child
    assert asyncio.run(child.set_field_async("city", "Niwot")) is child
    assert api.field_values["person_address"][0]["fieldValues"]["city"] == "Niwot"

    child.set_field("city", "Golden")
    assert api.field_values["person_address"][0]["fieldValues"]["city"] == "Golden"
    child.clear_fields("city")
    assert api.field_values["person_address"][0]["fieldValues"]["city"] is None
    assert child.clear_fields() is child

    asyncio.run(child.delete_async())
    assert api.field_values["person_address"] == []


def test_child_document_refresh_returns_self() -> None:
    api = FakeDatahubAPI(
        field_values={"person_address": [{"id": "child-1", "fieldValues": {"city": "Denver"}}]}
    )
    _wire_related_documents(api)
    child = _child_document(api)
    assert child.refresh() is child


# ---------------------------------------------------------------------------
# ChildDocumentCollection / ChildrenManager
# ---------------------------------------------------------------------------


def _api_with_children() -> FakeDatahubAPI:
    api = FakeDatahubAPI(
        field_values={
            "person_address": [
                {"id": "child-1", "fieldValues": {"city": "Denver"}},
                {"id": "child-2", "fieldValues": {"city": "Boulder"}},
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

    def _related(**kwargs: Any) -> Any:
        docs = [
            PlainDocument.from_dict({"id": "child-1", "fieldValues": {"city": "Denver"}}),
            PlainDocument.from_dict({"id": "child-2", "fieldValues": {"city": "Boulder"}}),
        ]
        return SimpleNamespace(items=docs)

    api.get_related_documents = _related  # type: ignore[attr-defined]
    return api


def test_child_collection_list_get_and_delete() -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")

    listed = collection.list()
    assert [c.child_id for c in listed] == ["child-1", "child-2"]

    fetched = collection.get(child_id="child-2")
    assert fetched is not None and fetched.child_id == "child-2"
    assert collection.get(child_id="missing") is None

    collection.delete(child_id="child-1")
    assert [c["id"] for c in api.field_values["person_address"]] == ["child-2"]

    with pytest.raises(DocumentRuntimeError, match="was not found"):
        collection.delete(child_id="ghost")


def test_child_collection_list_empty_when_no_items() -> None:
    api = FakeDatahubAPI()
    api.get_related_documents = lambda **kwargs: None  # type: ignore[attr-defined]
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    assert collection.list() == []

    api.get_related_documents = lambda **kwargs: SimpleNamespace()  # type: ignore[attr-defined]
    assert collection.list() == []


def test_child_collection_create_raises_when_no_id_returned() -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    # The parent write landed, so the answer is unreadable, not a failure.
    with pytest.raises(MalformedResponseError, match="did not include an id"):
        collection.create(field_values={"city": "Nowhere"})


def test_child_collection_create_success_when_server_assigns_id() -> None:
    api = _api_with_children()

    def _assign_ids(**kwargs: Any) -> Any:
        body = kwargs["body"]
        children = body.field_values.additional_properties.get("person_address", [])
        for index, child in enumerate(children):
            if isinstance(child, dict) and "id" not in child:
                child["id"] = f"new-child-{index}"
        api.field_values = dict(body.field_values.additional_properties)
        return api.get_document(
            entity_type_name=kwargs["entity_type_name"],
            document_id=kwargs["document_id"],
        )

    api.update_internal_document = _assign_ids  # type: ignore[assignment]
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    created = collection.create(field_values={"city": "Longmont"})
    assert isinstance(created, ChildDocument)
    assert created.child_id.startswith("new-child")


def test_child_collection_create_with_images_uploads_then_patches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")

    created_child = {
        "id": "img-child-1",
        "objectTypeName": "person_address",
        "fieldValues": {"city": "X"},
    }

    def _fake_apply(*, operation: str, build: Any) -> Any:
        # Emulate the server assigning an id to the newly added child.
        build(api.get_document(entity_type_name="person", document_id="parent-1"))
        api.field_values = {**api.field_values, "person_address": [created_child]}
        return api.get_document(entity_type_name="person", document_id="parent-1")

    monkeypatch.setattr(runtime, "_apply_patch_operations_locked", _fake_apply)

    child = collection.create(
        field_values={"city": "X"},
        images=[{"file": b"\x89PNG\r\n\x1a\n", "name": "p.png", "content_type": "image/png"}],
    )
    assert isinstance(child, ChildDocument)
    assert child.child_id == "img-child-1"


def test_child_collection_create_with_images_cleans_up_on_patch_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")

    deleted: list[str] = []
    api.delete_detached_file = lambda **kwargs: (
        deleted.append(  # type: ignore[assignment]
            kwargs["file_id"]
        )
        or None
    )

    def _boom(*, operation: str, build: Any) -> Any:
        raise DocumentRuntimeError("patch exploded")

    monkeypatch.setattr(runtime, "_apply_patch_operations_locked", _boom)

    with pytest.raises(DocumentRuntimeError, match="patch exploded"):
        collection.create(
            field_values={"city": "X"},
            images=[{"file": b"\x89PNG\r\n\x1a\n", "name": "p.png", "content_type": "image/png"}],
        )
    # The uploaded-but-orphaned file is cleaned up in the finally block.
    assert len(deleted) == 1


def test_child_collection_create_with_images_logs_a_failed_cleanup(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A failed cleanup delete was swallowed with no trace of the orphan."""
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")

    def _refuse(**kwargs: Any) -> None:
        raise DocumentRuntimeError("delete refused")

    api.delete_detached_file = _refuse  # type: ignore[assignment]

    def _boom(*, operation: str, build: Any) -> Any:
        raise DocumentRuntimeError("patch exploded")

    monkeypatch.setattr(runtime, "_apply_patch_operations_locked", _boom)

    with (
        caplog.at_level(logging.WARNING),
        pytest.raises(DocumentRuntimeError, match="patch exploded"),
    ):
        collection.create(
            field_values={"city": "X"},
            images=[{"file": b"\x89PNG\r\n\x1a\n", "name": "p.png", "content_type": "image/png"}],
        )
    assert "may persist as an orphan" in caplog.text


def test_child_collection_create_missing_parent_raises() -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    api.get_document = lambda **kwargs: None  # type: ignore[assignment]
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    with pytest.raises(DocumentOperationError, match="was not found"):
        collection.create(field_values={"city": "Nowhere"})


def test_child_collection_normalize_image_input_errors() -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")

    with pytest.raises(DocumentRuntimeError, match="ChildImageCreateInput or mapping"):
        collection._normalize_child_image_input(cast(Any, object()), index=0)

    with pytest.raises(DocumentRuntimeError, match="must include a 'file'"):
        collection._normalize_child_image_input({"name": "x"}, index=2)

    normalized = collection._normalize_child_image_input(
        {"file": b"payload", "name": "img.png", "contentType": "image/png", "category": "evidence"},
        index=0,
    )
    assert normalized.name == "img.png"
    assert normalized.content_type == "image/png"


def test_child_collection_repr() -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    assert "ChildDocumentCollection(" in repr(collection)


def test_children_manager_types_list_all_and_of() -> None:
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    manager = ChildrenManager(runtime)

    # get_all_stored_objects returns [parent(person), child(person_address)].
    api.get_all_stored_objects = lambda **kwargs: [  # type: ignore[assignment]
        EntityType(name="person", type_="MANAGED", fields=[]),
        EntityType.from_dict({
            "name": "person_address",
            "type": "MANAGED",
            "parentName": "alerts",
            "fields": [],
        }),
    ]
    assert manager.types() == ["person_address"]

    all_children = manager.list_all()
    assert set(all_children) == {"person_address"}
    assert isinstance(manager.of("person_address"), ChildDocumentCollection)
    assert "ChildrenManager(" in repr(manager)


def test_children_manager_types_empty_when_no_objects() -> None:
    api = FakeDatahubAPI()
    api.get_all_stored_objects = lambda **kwargs: None  # type: ignore[assignment]
    runtime = cast(Any, _bound_document(api))._runtime
    manager = ChildrenManager(runtime)
    assert manager.types() == []


# ---------------------------------------------------------------------------
# DocumentCollection — get/get_async/list/list_async/create
# ---------------------------------------------------------------------------


def test_document_collection_get_variants() -> None:
    api = FakeDatahubAPI()
    documents = _documents(api)

    got = documents.get(entity_type_name="alerts", document_id="alert-1")
    assert got is not None and got.document_id == "alert-1"

    got_async = asyncio.run(documents.get_async(entity_type_name="alerts", document_id="alert-1"))
    assert got_async is not None and got_async.document_id == "alert-1"

    # Missing document -> None (both sync and async).
    api.get_document = lambda **kwargs: SasError(  # type: ignore[assignment]
        message="gone", http_status_code=404
    )

    async def _missing_async(**kwargs: Any) -> SasError:
        return SasError(message="gone", http_status_code=404)

    api.get_document_async = _missing_async  # type: ignore[assignment]
    assert documents.get(entity_type_name="alerts", document_id="x") is None
    assert asyncio.run(documents.get_async(entity_type_name="alerts", document_id="x")) is None


def test_document_collection_list_variants() -> None:
    api = FakeDatahubAPI()
    docs = [
        FakeDatahubAPI().get_document(entity_type_name="alerts", document_id="a-1"),
        FakeDatahubAPI().get_document(entity_type_name="alerts", document_id="a-2"),
    ]
    api.get_documents = lambda **kwargs: list(docs)  # type: ignore[attr-defined]

    async def _list_async(**kwargs: Any) -> list[Any]:
        return list(docs)

    api.get_documents_async = _list_async  # type: ignore[attr-defined]
    documents = _documents(api)

    listed = documents.list(entity_type_name="alerts")
    assert [d.document_id for d in listed] == ["a-1", "a-2"]

    listed_async = asyncio.run(documents.list_async(entity_type_name="alerts"))
    assert [d.document_id for d in listed_async] == ["a-1", "a-2"]

    # None result -> empty list.
    api.get_documents = lambda **kwargs: None  # type: ignore[attr-defined]
    assert documents.list(entity_type_name="alerts") == []

    async def _none_async(**kwargs: Any) -> None:
        return None

    api.get_documents_async = _none_async  # type: ignore[attr-defined]
    assert asyncio.run(documents.list_async(entity_type_name="alerts")) == []


def test_document_collection_create_dispatch() -> None:
    api = FakeDatahubAPI()
    documents = _documents(api)
    created = documents.create(entity_type_name="alerts", field_values={"title": "New"})
    assert isinstance(created, Document)
    assert created.document_id == "created-1"
    assert api.field_values["title"] == "New"


def test_document_collection_create_rejects_source_entity_type() -> None:
    api = FakeDatahubAPI(entity_type_mode="SOURCE")
    documents = _documents(api)
    with pytest.raises(DocumentRuntimeError, match="SOURCE entity type"):
        documents.create(entity_type_name="external_feed", field_values={"title": "x"})


def test_document_collection_bulk_upsert_documents_and_links() -> None:
    api = FakeDatahubAPI()

    def _bulk_docs(**kwargs: Any) -> Any:
        body = kwargs["body"]
        items = body.additional_properties["items"]
        rows = []
        for index, _item in enumerate(items):
            row: dict[str, Any] = {"id": f"doc-{index}", "operation": "CREATE"}
            if index == 1:
                row["error"] = {"message": "boom"}
            rows.append(row)
        return SimpleNamespace(items=rows)

    def _bulk_links(**kwargs: Any) -> Any:
        body = kwargs["body"]
        items = body.additional_properties["items"]
        return SimpleNamespace(
            items=[{"id": f"link-{i}", "operation": "CREATE"} for i in range(len(items))]
        )

    api.bulk_upload_internal_documents = _bulk_docs  # type: ignore[attr-defined]
    api.bulk_upsert_links = _bulk_links  # type: ignore[attr-defined]
    documents = _documents(api)

    rows = documents.bulk_upsert(
        [
            {"objectTypeName": "alerts", "fieldValues": {"title": "a"}},
            {"objectTypeName": "alerts", "fieldValues": {"title": "b"}},
            {"objectTypeName": "alerts", "fieldValues": {"title": "c"}},
        ],
        chunk_size=2,
    )
    assert [r.id for r in rows] == ["doc-0", "doc-1", "doc-0"]
    assert [r.succeeded for r in rows] == [True, False, True]

    link_rows = documents.bulk_upsert_links([{"id": "related-1"}], chunk_size=None)
    assert link_rows[0].id == "link-0"


def test_document_collection_submit_async_job() -> None:
    api = FakeDatahubAPI()

    def _create_job(**kwargs: Any) -> Any:
        return SimpleNamespace(
            id="job-1",
            name="nightly",
            status="PENDING",
            to_dict=lambda: {"id": "job-1"},
        )

    api.create_async_job = _create_job  # type: ignore[attr-defined]
    documents = _documents(api)
    handle = documents.submit_async_job(parameters={"scope": "all"}, name="nightly")
    assert handle.id == "job-1"
    assert handle.status == "PENDING"


def test_a_rejected_attachment_etag_read_is_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A rejected HEAD silently became an unconditional delete; now it is logged."""
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime

    class _Client:
        raise_on_unexpected_status = True

        def get_httpx_client(self) -> Any:
            return self

        def request(self, **kwargs: Any) -> httpx2.Response:
            return httpx2.Response(403, json={"message": "denied"})

    # The HEAD runs through the generated headersForFileAssociation.
    monkeypatch.setattr(runtime, "_generated_client", lambda: _Client())
    with caplog.at_level(logging.WARNING):
        assert runtime._current_attachment_if_match(attachment_id="att-1") is None
    assert "deleting it without If-Match" in caplog.text


# ---------------------------------------------------------------------------
# Every "gone" path raises the not-found subclass
# ---------------------------------------------------------------------------


def _gone_probes() -> list[tuple[str, Any]]:
    from sasvi.insights.models import InsightUpdate

    api = FakeDatahubAPI()
    document = client_document(api)
    runtime = cast(Any, document)._runtime
    child = _child_runtime(FakeDatahubAPI(), child_id="ghost")
    gone_api = FakeDatahubAPI()
    gone_runtime = cast(Any, client_document(gone_api))._runtime
    gone_api.get_document = lambda **kwargs: None  # type: ignore[assignment]

    async def _gone_async(**kwargs: Any) -> None:
        return None

    gone_api.get_document_async = _gone_async  # type: ignore[assignment]
    return [
        ("attachments.download", lambda: document.attachments.download(attachment_id=_UUID_A)),
        ("attachments.delete", lambda: document.attachments.delete(attachment_id=_UUID_A)),
        ("images.download", lambda: document.images.download(attachment_id=_UUID_A)),
        ("images.delete", lambda: document.images.delete(attachment_id=_UUID_A)),
        (
            "insights.update",
            lambda: runtime.update_insight(insight_id=404, insight=InsightUpdate(name="x")),
        ),
        ("delete_sheet", lambda: runtime.delete_sheet(sheet_id=404, sheet_type="NOTESHEET")),
        ("refresh", gone_runtime.refresh),
        ("refresh_async", lambda: asyncio.run(gone_runtime.refresh_async())),
        (
            "download_attachment_async",
            lambda: asyncio.run(runtime.download_attachment_async(attachment_id=_UUID_A)),
        ),
        ("child.images.download", lambda: child.download_image(attachment_id=_UUID_A)),
        ("child.images.delete", lambda: child.delete_image(attachment_id=_UUID_A)),
    ]


@pytest.mark.parametrize(
    ("label", "probe"), _gone_probes(), ids=[label for label, _ in _gone_probes()]
)
def test_a_missing_resource_is_a_not_found_error_on_every_runtime_path(
    label: str, probe: Any
) -> None:
    """A deleted attachment, image, sheet or document reaches ``except NotFoundError``."""
    from sasvi.errors import DocumentNotFoundError, NotFoundError

    with pytest.raises(DocumentNotFoundError, match="was not found") as raised:
        probe()
    assert isinstance(raised.value, NotFoundError), label
    assert raised.value.status_code == 404, label


def test_child_create_with_images_matches_against_the_siblings_read_under_the_lock() -> None:
    """A sibling added before the lock made the match see two new children."""
    api = _api_with_children()
    runtime = cast(Any, _bound_document(api))._runtime
    collection = ChildDocumentCollection(runtime, child_type_name="person_address")
    original_lock = api.create_document_lock

    def _lock_then_sibling(**kwargs: Any) -> Any:
        result = original_lock(**kwargs)
        api.field_values["person_address"] = [
            *api.field_values["person_address"],
            {"id": "sibling-from-elsewhere", "fieldValues": {"city": "Elsewhere"}},
        ]
        return result

    api.create_document_lock = _lock_then_sibling  # type: ignore[assignment]

    def _append_with_id(**kwargs: Any) -> Any:
        for operation in kwargs["body"]:
            if operation.path.endswith("/person_address/-"):
                api.field_values["person_address"] = [
                    *api.field_values["person_address"],
                    {"id": "mine", **operation.value},
                ]
        return api.get_document(entity_type_name="person", document_id="parent-1")

    api.patch_document = _append_with_id  # type: ignore[assignment]

    child = collection.create(
        field_values={"city": "X"},
        images=[{"file": b"\x89PNG\r\n\x1a\n", "name": "p.png", "content_type": "image/png"}],
    )

    assert child.child_id == "mine"
    locked_reads = [
        kwargs
        for name, kwargs in api.calls
        if name == "get_document" and kwargs.get("depth") == "1"
    ]
    assert locked_reads, "the parent must be read under the lock"

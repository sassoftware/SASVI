# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Typed document and child-document history managers (workstream 5.4).

Covers ``HistoryManager`` and ``ChildHistoryManager``: version listing and
pagination (the placeholder sort is omitted), single versions with typed
values, additional history entries, action listing with ``action_type``
validation, field history, the deprecated ``summary()`` alias, and the
``_async`` twins routed through the generated ``*_async`` operations.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._document_runtime_children import ChildDocumentRuntime
from sasvi._generated.datahub.models.action import Action
from sasvi._generated.datahub.models.child_version_summary import ChildVersionSummary
from sasvi._generated.datahub.models.child_version_summary_collection import (
    ChildVersionSummaryCollection,
)
from sasvi._generated.datahub.models.get_action_history_summary_document_response_200 import (
    GetActionHistorySummaryDocumentResponse200,
)
from sasvi._generated.datahub.models.historyinfo_collection import HistoryinfoCollection
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.models.version import Version
from sasvi._generated.datahub.models.version_summary import VersionSummary
from sasvi._generated.datahub.models.version_summary_collection import VersionSummaryCollection
from sasvi._generated.datahub.types import UNSET
from sasvi.documents import (
    ActionRecord,
    ActionSummaryRecord,
    ChildVersionRecord,
    ChildVersionSummaryRecord,
    DocumentCollection,
    FieldHistoryRecord,
    HistoryInfoRecord,
    VersionRecord,
    VersionSummaryRecord,
)
from sasvi.documents._managers import ChildHistoryManager
from sasvi.errors import DocumentNotFoundError, DocumentOperationError
from tests.test_capabilities import FakeChildDocumentsAPI
from tests.test_insights import FakeDatahubAPI, client_document

_VERSION_COUNT = 6


def _version_payload(number: int) -> dict[str, Any]:
    return {
        "typeName": "alerts",
        "id": "alert-1",
        "version": str(number),
        "displayLabel": f"Alert v{number}",
        "operation": "create" if number == 1 else "update",
        "createdBy": "analyst",
        "createdAt": "2024-01-01T00:00:00Z",
        "links": [{"rel": "self", "href": f"/versions/{number}"}],
    }


def _action_payload(number: int) -> dict[str, Any]:
    return {
        "actionId": f"a-{number}",
        "action": f"Action {number}",
        "actionType": "DOCUMENT_EDIT" if number % 2 else "COMMENT_CREATE",
        "objectType": "alerts",
        "objectId": "alert-1",
        "objectVersion": str(number),
        "createdBy": "analyst",
        "createdAt": "2024-01-02T00:00:00Z",
        "links": [{"rel": "self", "href": f"/actions/{number}"}],
        "version": 1,
    }


class _HistoryAPI(FakeDatahubAPI):
    """FakeDatahubAPI plus the version/action history operations."""

    def __init__(self) -> None:
        super().__init__()
        self.versions = [_version_payload(n) for n in range(_VERSION_COUNT, 0, -1)]
        self.actions = [_action_payload(n) for n in range(1, 6)]

    def get_version_history_summary_document(self, **kwargs: Any) -> VersionSummaryCollection:
        self.calls.append(("get_version_history_summary_document", kwargs))
        start, limit = kwargs["start"], kwargs["limit"]
        return VersionSummaryCollection.from_dict({
            "items": self.versions[start : start + limit],
            "count": len(self.versions),
        })

    async def get_version_history_summary_document_async(
        self, **kwargs: Any
    ) -> VersionSummaryCollection:
        self.calls.append(("get_version_history_summary_document_async", kwargs))
        return self.get_version_history_summary_document(**kwargs)

    def get_version_history_document(self, **kwargs: Any) -> Version | SasError:
        self.calls.append(("get_version_history_document", kwargs))
        if kwargs["version"] == "missing":
            return SasError(http_status_code=404, message="no such version")
        return Version.from_dict({
            **_version_payload(int(kwargs["version"])),
            "values": [
                {
                    "name": "title",
                    "label": "Title",
                    "value": "After",
                    "previousVersionValue": "Before",
                    "type": "STRING",
                    "valueChanged": True,
                    "fieldRestriction": {"required": True},
                },
                {
                    "name": "score",
                    "label": "Score",
                    "value": 5,
                    "previousVersionValue": 5,
                    "type": "INTEGER",
                    "valueChanged": False,
                },
            ],
        })

    async def get_version_history_document_async(self, **kwargs: Any) -> Version | SasError:
        self.calls.append(("get_version_history_document_async", kwargs))
        return self.get_version_history_document(**kwargs)

    def get_version_additional_history_document(self, **kwargs: Any) -> HistoryinfoCollection:
        self.calls.append(("get_version_additional_history_document", kwargs))
        return HistoryinfoCollection.from_dict({
            "items": [
                {
                    "historyInfoId": 7,
                    "itemRefId": "sheet-1",
                    "itemType": "NOTESHEET",
                    "itemLabel": "Notes",
                    "operation": "create",
                    "ownerType": kwargs["object_type_name"],
                    "ownerId": kwargs["document_id"],
                    "ownerVersion": kwargs["version"],
                }
            ],
            "count": 1,
        })

    async def get_version_additional_history_document_async(
        self, **kwargs: Any
    ) -> HistoryinfoCollection:
        self.calls.append(("get_version_additional_history_document_async", kwargs))
        return self.get_version_additional_history_document(**kwargs)

    def get_action_history_summary_document(
        self, **kwargs: Any
    ) -> GetActionHistorySummaryDocumentResponse200:
        self.calls.append(("get_action_history_summary_document", kwargs))
        start, limit = kwargs["start"], kwargs["limit"]
        return GetActionHistorySummaryDocumentResponse200.from_dict({
            "items": self.actions[start : start + limit],
            "count": len(self.actions),
        })

    async def get_action_history_summary_document_async(
        self, **kwargs: Any
    ) -> GetActionHistorySummaryDocumentResponse200:
        self.calls.append(("get_action_history_summary_document_async", kwargs))
        return self.get_action_history_summary_document(**kwargs)

    def get_action_history_document(self, **kwargs: Any) -> Action | SasError:
        self.calls.append(("get_action_history_document", kwargs))
        if kwargs["action_id"] == "missing":
            return SasError(http_status_code=404, message="no such action")
        return Action.from_dict({
            **_action_payload(1),
            "items": [
                {
                    "@type": "tableItem",
                    "action": "Fields changed",
                    "headings": ["Field", "Before", "After"],
                    "rows": [["title", "Before", "After"]],
                }
            ],
        })

    async def get_action_history_document_async(self, **kwargs: Any) -> Action | SasError:
        self.calls.append(("get_action_history_document_async", kwargs))
        return self.get_action_history_document(**kwargs)


def _calls(api: Any, name: str) -> list[dict[str, Any]]:
    return [kwargs for op, kwargs in api.calls if op == name]


# ---------------------------------------------------------------------------
# HistoryManager
# ---------------------------------------------------------------------------


def test_history_versions_omits_placeholder_sort_and_hides_links() -> None:
    """The generated placeholder sort default must never reach the wire."""
    api = _HistoryAPI()
    document = client_document(api)

    versions = document.history.versions(limit=2)

    call = _calls(api, "get_version_history_summary_document")[0]
    assert call["sort_by"] is UNSET
    assert call["include_display_label"] is True
    assert call["start"] == 0 and call["limit"] == 2
    assert [item.version for item in versions] == ["6", "5"]
    first = versions[0]
    assert isinstance(first, VersionSummaryRecord)
    assert first.version_number == 6
    assert first.operation == "update"
    assert first.display_label == "Alert v6"
    assert first.created_by == "analyst"
    assert first.created_at is not None
    assert "links" not in first.to_dict()
    assert "links" in first.raw_dict()
    assert first == VersionSummaryRecord(first.raw)
    assert "Unset" not in repr(first)

    document.history.versions(sort_by="version:ascending")
    assert _calls(api, "get_version_history_summary_document")[-1]["sort_by"] == "version:ascending"


def test_history_versions_all_paginates_with_dedupe_and_rejects_bad_batch_size() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    everything = document.history.versions_all(batch_size=2)

    assert [item.version for item in everything] == ["6", "5", "4", "3", "2", "1"]
    # Three full pages plus the empty page that proves exhaustion.
    assert len(_calls(api, "get_version_history_summary_document")) == 4
    assert all(
        call["sort_by"] is UNSET for call in _calls(api, "get_version_history_summary_document")
    )

    capped = document.history.versions_all(batch_size=4, max_items=3)
    assert [item.version for item in capped] == ["6", "5", "4"]

    with pytest.raises(DocumentOperationError, match="batch_size"):
        document.history.versions_all(batch_size=0)


def test_history_version_returns_typed_values_and_none_on_404() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    version = document.history.version(version=3)
    assert isinstance(version, VersionRecord)
    assert _calls(api, "get_version_history_document")[0]["version"] == "3"
    assert _calls(api, "get_version_history_document")[0]["changed_only"] is False
    assert version.version_number == 3
    assert [value.name for value in version.values] == ["title", "score"]
    assert [value.name for value in version.changed_values] == ["title"]
    title = version.value_of("title")
    assert title is not None
    assert title.value == "After"
    assert title.previous_value == "Before"
    assert title.value_type == "STRING"
    assert title.changed is True
    assert title.masked is False
    assert "fieldRestriction" not in title.to_dict()
    assert version.value_of("nope") is None
    assert "links" not in version.to_dict()

    document.history.version(version="4", changed_only=True)
    last = _calls(api, "get_version_history_document")[-1]
    assert last["version"] == "4" and last["changed_only"] is True

    assert document.history.version(version="missing") is None


def test_history_version_items_wraps_historyinfo() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    items = document.history.version_items(version=2)

    call = _calls(api, "get_version_additional_history_document")[0]
    assert call["version"] == "2"
    assert call["sort_by"] is UNSET
    assert len(items) == 1
    entry = items[0]
    assert isinstance(entry, HistoryInfoRecord)
    assert entry.history_info_id == 7
    assert entry.item_type == "NOTESHEET"
    assert entry.item_label == "Notes"
    assert entry.operation == "create"
    assert entry.owner_type == "alerts"
    assert entry.owner_version == "2"
    assert entry == HistoryInfoRecord(entry.raw)


def test_history_actions_validates_action_type_before_joining() -> None:
    """Only declared action types may be pipe-joined into ``actionType``."""
    api = _HistoryAPI()
    document = client_document(api)

    with pytest.raises(DocumentOperationError, match="Unknown action type"):
        document.history.actions(action_type=cast(Any, "DOCUMENT_EDIT|x"))
    assert not _calls(api, "get_action_history_summary_document")

    document.history.actions(action_type=["DOCUMENT_EDIT", "COMMENT_CREATE"])
    assert (
        _calls(api, "get_action_history_summary_document")[-1]["action_type"]
        == "DOCUMENT_EDIT|COMMENT_CREATE"
    )

    document.history.actions(action_type="FILE_UPLOAD")
    assert _calls(api, "get_action_history_summary_document")[-1]["action_type"] == "FILE_UPLOAD"

    actions = document.history.actions(limit=2)
    call = _calls(api, "get_action_history_summary_document")[-1]
    assert call["action_type"] is UNSET
    assert call["sort_by"] == "createdAt:descending"
    assert [item.action_id for item in actions] == ["a-1", "a-2"]
    first = actions[0]
    assert isinstance(first, ActionSummaryRecord)
    assert first.action_type == "DOCUMENT_EDIT"
    assert first.object_version == "1"
    assert "links" not in first.to_dict() and "version" not in first.to_dict()


def test_history_actions_all_and_action_detail() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    everything = document.history.actions_all(batch_size=2)
    assert [item.action_id for item in everything] == ["a-1", "a-2", "a-3", "a-4", "a-5"]
    assert len(_calls(api, "get_action_history_summary_document")) == 3

    with pytest.raises(DocumentOperationError, match="batch_size"):
        document.history.actions_all(batch_size=-1)

    action = document.history.action(action_id="a-1", table_limit=3)
    assert isinstance(action, ActionRecord)
    call = _calls(api, "get_action_history_document")[0]
    assert call["action_id"] == "a-1" and call["table_limit"] == 3
    assert action.action_id == "a-1"
    assert len(action.items) == 1
    item = action.items[0]
    assert item.kind == "tableItem"
    assert item.label == "Fields changed"
    assert item.to_dict()["headings"] == ["Field", "Before", "After"]
    assert action == ActionRecord(action.raw)

    assert document.history.action(action_id="missing") is None


def test_history_field_reads_raw_value() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    record = document.history.field("title", version=3)

    assert isinstance(record, FieldHistoryRecord)
    assert record.field_name == "title"
    assert record.value == "title@3"
    assert record.version == 3
    assert record.to_dict() == {"fieldName": "title", "raw": "title@3", "version": 3}
    assert record == FieldHistoryRecord(record.raw, version=3)

    api.get_document_field_value_history = lambda **kwargs: SasError(  # type: ignore[assignment]
        http_status_code=404, message="gone"
    )
    assert document.history.field("title", version=99) is None


def test_history_has_no_summary_alias_and_repr_lists_real_entry_points() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    assert not hasattr(document.history, "summary")
    assert not hasattr(document.history, "summary_async")

    text = repr(document.history)
    assert ".list()" not in text
    assert ".versions()" in text and ".actions()" in text and ".field(...)" in text


def test_history_async_twins_use_generated_async_ops() -> None:
    api = _HistoryAPI()
    document = client_document(api)

    async def _run() -> None:
        versions = await document.history.versions_async(limit=2)
        assert [item.version for item in versions] == ["6", "5"]
        everything = await document.history.versions_all_async(batch_size=3)
        assert len(everything) == _VERSION_COUNT
        with pytest.raises(DocumentOperationError, match="batch_size"):
            await document.history.versions_all_async(batch_size=0)
        version = await document.history.version_async(version=2)
        assert version is not None and version.version_number == 2
        assert await document.history.version_async(version="missing") is None
        items = await document.history.version_items_async(version=2)
        assert items[0].history_info_id == 7
        actions = await document.history.actions_async(action_type="DOCUMENT_EDIT")
        assert actions[0].action_id == "a-1"
        all_actions = await document.history.actions_all_async(batch_size=2)
        assert len(all_actions) == 5
        action = await document.history.action_async(action_id="a-1")
        assert action is not None and action.items[0].kind == "tableItem"
        assert await document.history.action_async(action_id="missing") is None
        field = await document.history.field_async("title", version=1)
        assert field is not None and field.value == "title@1"

    asyncio.run(_run())

    names = {op for op, _ in api.calls}
    assert {
        "get_version_history_summary_document_async",
        "get_version_history_document_async",
        "get_version_additional_history_document_async",
        "get_action_history_summary_document_async",
        "get_action_history_document_async",
        "get_document_field_value_history_async",
    } <= names
    assert _calls(api, "get_version_history_summary_document_async")[0]["sort_by"] is UNSET
    assert (
        _calls(api, "get_action_history_summary_document_async")[0]["action_type"]
        == "DOCUMENT_EDIT"
    )


# ---------------------------------------------------------------------------
# ChildHistoryManager
# ---------------------------------------------------------------------------


def _child() -> tuple[FakeChildDocumentsAPI, Any]:
    api = FakeChildDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, api))
    document = documents.get(entity_type_name="investigation", document_id="investigation-1")
    assert document is not None
    child = document.children.of("participant").get(child_id="participant-1")
    assert child is not None
    return api, child


def test_child_history_versions_walk_parent_versions_without_placeholder_sort() -> None:
    api, child = _child()

    versions = child.history.versions()

    assert [item.id for item in versions] == ["participant-1"]
    entry = versions[0]
    assert isinstance(entry, ChildVersionSummaryRecord)
    assert entry.version == "2"
    assert entry.parent_version == "3"
    assert entry.type_name == "participant"
    assert "links" not in entry.to_dict()
    # Both the parent and the child summary ops carry placeholder sort defaults.
    assert _calls(api, "get_version_history_summary_document")[0]["sort_by"] is UNSET
    assert _calls(api, "get_version_history_summary_child_document")[0]["sort_by"] is UNSET

    everything = child.history.versions_all(batch_size=1)
    assert everything == versions
    with pytest.raises(DocumentOperationError, match="batch_size"):
        child.history.versions_all(batch_size=0)


def test_child_history_version_and_items_and_field() -> None:
    api, child = _child()

    version = child.history.version(version=3)
    assert isinstance(version, ChildVersionRecord)
    call = _calls(api, "get_version_history_child_document")[0]
    assert call["version"] == "3"
    assert call["child_doc_type"] == "participant" and call["child_doc_id"] == "participant-1"
    assert version.parent_version == "3"
    assert [value.name for value in version.changed_values] == ["role"]
    role = version.value_of("role")
    assert role is not None and role.previous_value == "Subject"
    assert child.history.version(version="999") is None

    items = child.history.version_items(version=3)
    assert items[0].item_type == "NOTESHEET"
    assert _calls(api, "get_version_additional_history_child_document")[0]["version"] == "3"

    field = child.history.field("name", version=2)
    assert field is not None and field.value == "historic-value"

    assert not hasattr(child.history, "summary")
    assert ".versions()" in repr(child.history)
    assert not hasattr(child.history, "actions")


def test_child_history_async_twins_use_generated_async_ops() -> None:
    api, child = _child()

    async def _run() -> None:
        versions = await child.history.versions_async()
        assert [item.id for item in versions] == ["participant-1"]
        everything = await child.history.versions_all_async(batch_size=1)
        assert everything == versions
        version = await child.history.version_async(version=3)
        assert version is not None and version.parent_version == "3"
        assert await child.history.version_async(version="999") is None
        items = await child.history.version_items_async(version=3)
        assert items[0].history_info_id == 7
        field = await child.history.field_async("name", version=2)
        assert field is not None and field.version == 2

    asyncio.run(_run())

    names = {op for op, _ in api.calls}
    assert {
        "get_version_history_summary_document_async",
        "get_version_history_summary_child_document_async",
        "get_version_history_child_document_async",
        "get_version_additional_history_child_document_async",
        "get_child_document_field_value_history_async",
    } <= names


# ---------------------------------------------------------------------------
# Child version walks page both summary listings to completion
# ---------------------------------------------------------------------------


class _PagingChildHub:
    """Fake Data Hub that honours start/limit like the server (default limit 40)."""

    def __init__(
        self,
        *,
        parent_versions: int,
        entries_per_version: int = 1,
        report_count: bool = True,
        parent_missing: bool = False,
    ) -> None:
        self.parent_versions = parent_versions
        self.entries_per_version = entries_per_version
        self.report_count = report_count
        self.parent_missing = parent_missing
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get_version_history_summary_document(
        self, *, start: int = 0, limit: int = 40, **kwargs: Any
    ) -> Any:
        self.calls.append(("parent", {"start": start, "limit": limit, **kwargs}))
        if self.parent_missing:
            return SasError(http_status_code=404, message="missing")
        items = [
            VersionSummary(version=str(number)) for number in range(self.parent_versions, 0, -1)
        ][start : start + limit]
        count = self.parent_versions if self.report_count else UNSET
        return VersionSummaryCollection(items=items, count=count)

    async def get_version_history_summary_document_async(self, **kwargs: Any) -> Any:
        return self.get_version_history_summary_document(**kwargs)

    def get_version_history_summary_child_document(
        self, *, version: str, start: int = 0, limit: int = 40, **kwargs: Any
    ) -> Any:
        self.calls.append(("child", {"version": version, "start": start, "limit": limit}))
        # The tracked child "c1" is listed last, after the other children.
        ids = [f"other-{n}" for n in range(self.entries_per_version - 1)] + ["c1"]
        entries = [
            ChildVersionSummary(id=child_id, version=version, parent_version=version)
            for child_id in ids
        ]
        count = len(entries) if self.report_count else UNSET
        return ChildVersionSummaryCollection(items=entries[start : start + limit], count=count)

    async def get_version_history_summary_child_document_async(self, **kwargs: Any) -> Any:
        return self.get_version_history_summary_child_document(**kwargs)


def _paging_child(hub: _PagingChildHub) -> ChildHistoryManager:
    runtime = ChildDocumentRuntime(
        datahub_api=cast(Any, hub),
        parent_type="investigation",
        parent_id="inv-1",
        child_type="participant",
        child_id="c1",
        snapshot=None,
    )
    return ChildHistoryManager(runtime)


@pytest.mark.parametrize("report_count", [True, False])
def test_child_versions_walk_every_parent_version_page(report_count: bool) -> None:
    hub = _PagingChildHub(parent_versions=250, entries_per_version=45, report_count=report_count)
    history = _paging_child(hub)

    everything = history.versions_all(batch_size=500)

    assert len(everything) == 250
    assert {entry.version for entry in everything} == {str(n) for n in range(1, 251)}
    parent_calls = [kwargs for op, kwargs in hub.calls if op == "parent"]
    assert [(call["start"], call["limit"]) for call in parent_calls] == [
        (0, 100),
        (100, 100),
        (200, 100),
    ]
    assert all(call["sort_by"] is UNSET for call in parent_calls)
    assert history.versions(start=40, limit=40)[0].version == "210"


def test_child_versions_stop_on_server_count() -> None:
    hub = _PagingChildHub(parent_versions=100)
    list(_paging_child(hub).versions(limit=1000))
    parent_starts = [kwargs["start"] for op, kwargs in hub.calls if op == "parent"]
    # This walk used to skip the confirming request, because the fetcher
    # stashed the server's count and returned an empty page once `start` passed
    # it. The shared paginator deliberately refuses to stop on a total alone
    # Some services report the page length as the count, which would
    # truncate the walk at page one), so a last page that is exactly full costs
    # one empty read. What matters still holds: the walk terminates, and
    # it does not keep asking past the end.
    assert parent_starts == [0, 100]


def test_child_versions_async_walks_every_page() -> None:
    hub = _PagingChildHub(parent_versions=150, entries_per_version=120)
    history = _paging_child(hub)

    everything = asyncio.run(history.versions_all_async(batch_size=1000))

    assert len(everything) == 150
    child_starts = {kwargs["start"] for op, kwargs in hub.calls if op == "child"}
    assert child_starts == {0, 100}


def test_child_versions_missing_parent_raises_not_found() -> None:
    hub = _PagingChildHub(parent_versions=0, parent_missing=True)
    history = _paging_child(hub)

    with pytest.raises(DocumentNotFoundError):
        history.versions()
    with pytest.raises(DocumentNotFoundError):
        asyncio.run(history.versions_async())

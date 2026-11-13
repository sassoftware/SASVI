# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Behavioral coverage for reference-list and workflow async twins and edge branches.

These tests drive the async siblings (`*_async`) of the reference-list and
workflow services with fake API objects that record call kwargs, plus the
optimistic-concurrency (ETag / If-Match / 412) machinery and the workflow
task/instance action flows. All offline; no network, no live markers.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._generated.datahub.models.reference_list import ReferenceList
from sasvi._generated.datahub.models.reference_list_item import ReferenceListItem
from sasvi._generated.datahub.models.reference_list_summary_collection import (
    ReferenceListSummaryCollection,
)
from sasvi._generated.datahub.types import UNSET
from sasvi._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from sasvi.errors import (
    AdminOperationError,
    ConflictError,
    DocumentOperationError,
    IncompleteListingError,
    NotFoundError,
    ReferenceListConcurrentModificationError,
    ReferenceListError,
    ReferenceListNotFoundError,
    ReferenceListValidationError,
    WorkflowOperationError,
)
from sasvi.reference_lists.service import (
    ReferenceListRecord,
    ReferenceListsService,
)
from sasvi.workflows.service import (
    WorkflowDefinitionsService,
    WorkflowInstance,
    WorkflowsService,
    WorkflowTask,
    WorkflowTasksService,
    _unwrap_workflow_process,
)
from tests.test_capabilities import (
    FakeReferenceListsAPI,
    FakeWorkflowsAPI,
    detailed_response,
)

# ---------------------------------------------------------------------------
# Fake async API namespaces (delegate to the sync fakes so behavior matches)
# ---------------------------------------------------------------------------


class AsyncReferenceListsAPI(FakeReferenceListsAPI):
    async def get_reference_list_or_lists_async(self, **kwargs: Any) -> Any:
        return self.get_reference_list_or_lists(**kwargs)

    async def get_reference_list_or_lists_detailed_async(self, **kwargs: Any) -> Any:
        # The reference-list layer requires the detailed binding.
        return detailed_response(self.get_reference_list_or_lists(**kwargs))

    async def update_reference_list_async(self, **kwargs: Any) -> Any:
        return self.update_reference_list(**kwargs)

    async def create_reference_list_async(self, **kwargs: Any) -> Any:
        return self.create_reference_list(**kwargs)

    async def create_reference_list_detailed_async(self, **kwargs: Any) -> Any:
        return detailed_response(self.create_reference_list(**kwargs))


class AsyncWorkflowsAPI(FakeWorkflowsAPI):
    async def get_workflows_async(self, **kwargs: Any) -> Any:
        return self.get_workflows(**kwargs)

    async def get_workflow_task_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_task(**kwargs)

    async def update_claim_workflow_task_async(self, **kwargs: Any) -> Any:
        return self.update_claim_workflow_task(**kwargs)

    async def update_complete_workflow_task_async(self, **kwargs: Any) -> Any:
        return self.update_complete_workflow_task(**kwargs)

    async def update_claim_released_workflow_task_async(self, **kwargs: Any) -> Any:
        return self.update_claim_released_workflow_task(**kwargs)

    async def update_claim_released_by_administrator_workflow_task_async(
        self, **kwargs: Any
    ) -> Any:
        return self.update_claim_released_by_administrator_workflow_task(**kwargs)

    async def get_active_workflow_processes_async(self, **kwargs: Any) -> Any:
        return self.get_active_workflow_processes(**kwargs)

    async def get_workflow_processes_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_processes(**kwargs)

    async def get_workflow_process_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_process(**kwargs)

    async def get_workflow_tasks_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_tasks(**kwargs)

    async def get_workflow_processes_history_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_processes_history(**kwargs)

    async def delete_workflow_process_async(self, **kwargs: Any) -> Any:
        return self.delete_workflow_process(**kwargs)

    async def start_workflow_process_by_name_async(self, **kwargs: Any) -> Any:
        return self.start_workflow_process_by_name(**kwargs)


# ---------------------------------------------------------------------------
# reference_lists: async paginate / get / create
# ---------------------------------------------------------------------------


def test_reference_list_get_async_returns_bound_record_and_none() -> None:
    api = AsyncReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    record = asyncio.run(service.get_async(name="Priority"))
    assert record is not None
    assert record.name == "Priority"
    assert record.label == "Priority"

    missing = asyncio.run(service.get_async(name="does-not-exist"))
    assert missing is None


def test_reference_list_list_async_paginates_and_caps() -> None:
    class PagedAsyncAPI:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []
            self.names = ["A", "B", "C", "D", "E"]

        async def get_reference_list_or_lists_async(
            self, **kwargs: Any
        ) -> ReferenceListSummaryCollection:
            self.calls.append(kwargs)
            start = cast(int, kwargs.get("start", 0))
            limit = cast(int, kwargs.get("limit", 10))
            return ReferenceListSummaryCollection(
                name="referenceLists",
                count=len(self.names),
                items=[
                    type("Summary", (), {"name": name})()
                    for name in self.names[start : start + limit]
                ],
            )

    api = PagedAsyncAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    listed = asyncio.run(service.list_async(page_size=2))
    assert [rec.name for rec in listed] == ["A", "B", "C", "D", "E"]
    assert api.calls[0] == {"start": 0, "limit": 2}
    assert api.calls[1] == {"start": 2, "limit": 2}

    capped = asyncio.run(service.list_all_async(page_size=2, max_items=3))
    assert [rec.name for rec in capped] == ["A", "B", "C"]


class _PagedReferenceListsAPI:
    """Serves reference-list summaries, sync and async, honoring ``start``.

    ``clamp_to`` models a server that returns fewer rows than asked for while
    still reporting the real total, so a listing must follow the count past
    the short page.
    """

    def __init__(self, names: list[str], *, clamp_to: int | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.names = names
        self.clamp_to = clamp_to

    def _page(self, kwargs: dict[str, Any]) -> ReferenceListSummaryCollection:
        self.calls.append(kwargs)
        start = cast(int, kwargs.get("start", 0))
        limit = cast(int, kwargs.get("limit", 10))
        if self.clamp_to is not None:
            limit = min(limit, self.clamp_to)
        return ReferenceListSummaryCollection(
            name="referenceLists",
            count=len(self.names),
            items=[
                type("Summary", (), {"name": name})() for name in self.names[start : start + limit]
            ],
        )

    def get_reference_list_or_lists(self, **kwargs: Any) -> ReferenceListSummaryCollection:
        return self._page(kwargs)

    async def get_reference_list_or_lists_async(
        self, **kwargs: Any
    ) -> ReferenceListSummaryCollection:
        return self._page(kwargs)


def test_reference_list_list_paginates_and_caps_in_both_modes() -> None:
    # The sync loop had no test at all, which is how it and its async
    # twin drifted into different termination rules without anyone noticing.
    api = _PagedReferenceListsAPI(["A", "B", "C", "D", "E"])
    service = ReferenceListsService(datahub_api=cast(Any, api))

    assert [rec.name for rec in service.list(page_size=2)] == ["A", "B", "C", "D", "E"]
    assert api.calls[0] == {"start": 0, "limit": 2}
    assert api.calls[1] == {"start": 2, "limit": 2}
    assert [rec.name for rec in service.list_all(page_size=2, max_items=3)] == ["A", "B", "C"]


def test_reference_list_list_follows_the_count_past_a_clamped_page() -> None:
    # The sync loop checked `len(raw_items) < limit` BEFORE the server's
    # count, so a server that clamped the page below what was asked for ended
    # the listing at page one and returned a plausible-looking short list. Its
    # async twin already checked the count first. Both now follow the
    # shared rule: a reported total is a reason to keep reading.
    for mode in ("sync", "async"):
        api = _PagedReferenceListsAPI(["A", "B", "C", "D", "E"], clamp_to=1)
        service = ReferenceListsService(datahub_api=cast(Any, api))
        listed = (
            service.list(page_size=2)
            if mode == "sync"
            else asyncio.run(service.list_async(page_size=2))
        )
        assert [rec.name for rec in listed] == ["A", "B", "C", "D", "E"], mode
        # Advancing by the rows actually returned, not by the page size.
        assert [call["start"] for call in api.calls[:3]] == [0, 1, 2], mode


def test_reference_list_list_raises_when_the_server_re_serves_a_page() -> None:
    # Neither twin had a page cap or repeat detection, so a server that
    # ignored `start` looped forever, growing the result list without bound.
    class _StuckAPI(_PagedReferenceListsAPI):
        def _page(self, kwargs: dict[str, Any]) -> ReferenceListSummaryCollection:
            return super()._page({**kwargs, "start": 0})

    for mode in ("sync", "async"):
        api = _StuckAPI(["A", "B", "C", "D", "E"])
        service = ReferenceListsService(datahub_api=cast(Any, api))
        with pytest.raises(IncompleteListingError) as excinfo:
            if mode == "sync":
                service.list(page_size=2)
            else:
                asyncio.run(service.list_async(page_size=2))
        assert excinfo.value.reason == "repeated_page", mode
        assert "Reference list" in excinfo.value.label


def test_reference_list_list_handles_a_single_result_in_both_modes() -> None:
    # The endpoint answers with a bare ReferenceList rather than a collection
    # when it resolves to one. That is the whole answer, and it must not cost a
    # second request whatever the page size.
    class _SingleAPI:
        def __init__(self) -> None:
            self.calls = 0

        def _one(self) -> ReferenceList:
            self.calls += 1
            return ReferenceList(
                name="Single", archived=False, max_code_length=10, alphabetical_sort=True, id=2
            )

        def get_reference_list_or_lists(self, **kwargs: Any) -> ReferenceList:
            return self._one()

        async def get_reference_list_or_lists_async(self, **kwargs: Any) -> ReferenceList:
            return self._one()

    for page_size in (1, 1000):
        api = _SingleAPI()
        records = ReferenceListsService(datahub_api=cast(Any, api)).list(page_size=page_size)
        assert [rec.name for rec in records] == ["Single"]
        assert api.calls == 1, page_size

        api = _SingleAPI()
        records = asyncio.run(
            ReferenceListsService(datahub_api=cast(Any, api)).list_async(page_size=page_size)
        )
        assert [rec.name for rec in records] == ["Single"]
        assert api.calls == 1, page_size


def test_reference_list_list_async_rejects_non_positive_bounds() -> None:
    service = ReferenceListsService(datahub_api=cast(Any, AsyncReferenceListsAPI()))

    with pytest.raises(ReferenceListValidationError, match="page_size") as page_exc:
        asyncio.run(service.list_async(page_size=0))
    assert page_exc.value.details == ("page_size=0",)

    with pytest.raises(ReferenceListValidationError, match="max_items") as max_exc:
        asyncio.run(service.list_async(max_items=0))
    assert max_exc.value.details == ("max_items=0",)


def test_reference_list_list_async_handles_single_result_and_none() -> None:
    class SingleAsyncAPI:
        async def get_reference_list_or_lists_async(self, **kwargs: Any) -> ReferenceList:
            return ReferenceList(
                name="Single",
                archived=False,
                max_code_length=10,
                alphabetical_sort=True,
                id=2,
            )

    records = asyncio.run(
        ReferenceListsService(datahub_api=cast(Any, SingleAsyncAPI())).list_async()
    )
    assert [rec.name for rec in records] == ["Single"]

    class NoneAsyncAPI:
        async def get_reference_list_or_lists_async(self, **kwargs: Any) -> None:
            return None

    empty = asyncio.run(ReferenceListsService(datahub_api=cast(Any, NoneAsyncAPI())).list_async())
    assert empty == []


def test_reference_list_create_async_builds_wire_payload() -> None:
    api = AsyncReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    created = asyncio.run(
        service.create_async(
            name="RiskLevels",
            label="Risk Levels",
            items=["HIGH", {"code": "LOW", "label": "Low"}],
            alphabetical_sort=False,
        )
    )
    assert created.name == "RiskLevels"
    payload = cast(ReferenceList, api.snapshot).to_dict()
    assert payload["name"] == "RiskLevels"
    assert payload["referenceListType"] == "LIST"
    assert [item["code"] for item in payload["items"]] == ["HIGH", "LOW"]


# ---------------------------------------------------------------------------
# reference_lists: async items manager + metadata + fetch snapshot
# ---------------------------------------------------------------------------


def test_reference_list_items_async_replace_and_list_and_metadata() -> None:
    api = AsyncReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))
    record = asyncio.run(service.get_async(name="Priority"))
    assert record is not None

    listed = asyncio.run(record.items.list_async())
    assert [item.code for item in listed] == ["HIGH"]

    updated = asyncio.run(record.items.replace_async(["HIGH", {"code": "LOW", "label": "Low"}]))
    payload = cast(ReferenceList, api.snapshot).to_dict()
    assert [item["code"] for item in payload["items"]] == ["HIGH", "LOW"]
    assert updated is record

    asyncio.run(record.update_metadata_async(label="Urgency", archived=True))
    assert api.snapshot.label == "Urgency"
    assert api.snapshot.archived is True

    with pytest.raises(AttributeError, match="not editable"):
        asyncio.run(record.update_metadata_async(nonexistent="x"))


def test_reference_list_items_async_fetch_snapshot_when_unbound() -> None:
    api = AsyncReferenceListsAPI()
    # No raw snapshot: list_async must lazily fetch via _ensure_snapshot_async.
    record = ReferenceListRecord(datahub_api=cast(Any, api), name="Priority")
    listed = asyncio.run(record.items.list_async())
    assert [item.code for item in listed] == ["HIGH"]


def test_reference_list_refresh_async_and_missing_raises() -> None:
    api = AsyncReferenceListsAPI()
    record = ReferenceListRecord(datahub_api=cast(Any, api), name="Priority")
    refreshed = asyncio.run(record.refresh_async())
    assert refreshed.label == "Priority"

    missing = ReferenceListRecord(datahub_api=cast(Any, api), name="Absent")
    # A missing reference list now raises the typed
    # ReferenceListNotFoundError (a ReferenceListError AND NotFoundError).
    with pytest.raises(ReferenceListNotFoundError, match="was not found") as exc:
        asyncio.run(missing.refresh_async())
    assert isinstance(exc.value, (ReferenceListError, NotFoundError))


def test_reference_list_items_sync_append_upsert_remove_persist() -> None:
    api = FakeReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))
    record = service.get(name="Priority")
    assert record is not None

    record.items.append({"code": "LOW", "label": "Low"})
    assert [item["code"] for item in cast(ReferenceList, api.snapshot).to_dict()["items"]] == [
        "HIGH",
        "LOW",
    ]

    record.items.upsert({"code": "LOW", "label": "Lowest"})
    labels = {
        item["code"]: item.get("label")
        for item in cast(ReferenceList, api.snapshot).to_dict()["items"]
    }
    assert labels["LOW"] == "Lowest"

    record.items.remove(code="HIGH")
    remaining = [item["code"] for item in cast(ReferenceList, api.snapshot).to_dict()["items"]]
    assert "HIGH" not in remaining


# ---------------------------------------------------------------------------
# reference_lists: ETag / If-Match optimistic-concurrency machinery
# ---------------------------------------------------------------------------


class _DetailedRefListAPI:
    """Fake exposing the *_detailed variants that carry an ETag header."""

    def __init__(self) -> None:
        self.snapshot = ReferenceList(
            name="Priority",
            archived=False,
            max_code_length=10,
            alphabetical_sort=True,
            id=7,
            label="Priority",
            items=[ReferenceListItem(code="HIGH", archived=False, display_index=0, label="High")],
        )
        self.update_kwargs: list[dict[str, Any]] = []

    def get_reference_list_or_lists_detailed(self, **kwargs: Any) -> Any:
        return type(
            "Resp",
            (),
            {"parsed": self.snapshot, "headers": {"ETag": 'W/"9"'}},
        )()

    async def get_reference_list_or_lists_detailed_async(self, **kwargs: Any) -> Any:
        return self.get_reference_list_or_lists_detailed(**kwargs)

    def update_reference_list(self, **kwargs: Any) -> Any:
        self.update_kwargs.append(kwargs)
        self.snapshot = kwargs["body"]
        return self.snapshot

    async def update_reference_list_async(self, **kwargs: Any) -> Any:
        return self.update_reference_list(**kwargs)


def test_reference_list_detailed_fetch_attaches_if_match_on_save() -> None:
    api = _DetailedRefListAPI()
    record = ReferenceListRecord(datahub_api=cast(Any, api), name="Priority")
    record.refresh()  # captures ETag via the _detailed variant

    record.update_metadata(label="Urgency")
    assert api.update_kwargs[-1]["if_match"] == 'W/"9"'
    assert api.update_kwargs[-1]["reference_list_id"] == "7"


def test_reference_list_detailed_fetch_attaches_if_match_on_save_async() -> None:
    api = _DetailedRefListAPI()
    record = ReferenceListRecord(datahub_api=cast(Any, api), name="Priority")
    asyncio.run(record.refresh_async())

    asyncio.run(record.update_metadata_async(label="Urgency"))
    assert api.update_kwargs[-1]["if_match"] == 'W/"9"'


def test_reference_list_save_translates_412_into_concurrent_modification() -> None:
    class ConflictAPI(FakeReferenceListsAPI):
        def update_reference_list(self, **kwargs: Any) -> Any:
            self.calls.append(("update_reference_list", kwargs))
            # The SDK branches on the status now, not on the wording.
            raise DocumentOperationError("update rejected: precondition failed", status_code=412)

    service = ReferenceListsService(datahub_api=cast(Any, ConflictAPI()))
    record = service.get(name="Priority")
    assert record is not None
    with pytest.raises(
        ReferenceListConcurrentModificationError, match="Concurrent modification detected"
    ) as excinfo:
        record.update_metadata(label="Renamed")
    # Contract: it is a reference-list conflict, distinct from generic admin errors.
    assert isinstance(excinfo.value, ReferenceListError)
    assert isinstance(excinfo.value, ConflictError)
    assert not isinstance(excinfo.value, AdminOperationError)


def test_reference_list_save_reraises_unrelated_document_error() -> None:
    class BrokenAPI(FakeReferenceListsAPI):
        def update_reference_list(self, **kwargs: Any) -> Any:
            self.calls.append(("update_reference_list", kwargs))
            raise DocumentOperationError("internal server error")

    service = ReferenceListsService(datahub_api=cast(Any, BrokenAPI()))
    record = service.get(name="Priority")
    assert record is not None
    with pytest.raises(DocumentOperationError, match="internal server error"):
        record.update_metadata(label="Renamed")


def test_reference_list_save_async_translates_412() -> None:
    class ConflictAsyncAPI(AsyncReferenceListsAPI):
        async def update_reference_list_async(self, **kwargs: Any) -> Any:
            self.calls.append(("update_reference_list_async", kwargs))
            # The SDK branches on the status now, not on the wording.
            raise DocumentOperationError("update rejected: precondition failed", status_code=412)

    service = ReferenceListsService(datahub_api=cast(Any, ConflictAsyncAPI()))
    record = asyncio.run(service.get_async(name="Priority"))
    assert record is not None
    with pytest.raises(
        ReferenceListConcurrentModificationError, match="Concurrent modification detected"
    ):
        asyncio.run(record.update_metadata_async(label="Renamed"))


def test_reference_list_save_async_reraises_unrelated_error() -> None:
    class BrokenAsyncAPI(AsyncReferenceListsAPI):
        async def update_reference_list_async(self, **kwargs: Any) -> Any:
            self.calls.append(("update_reference_list_async", kwargs))
            raise DocumentOperationError("internal server error")

    service = ReferenceListsService(datahub_api=cast(Any, BrokenAsyncAPI()))
    record = asyncio.run(service.get_async(name="Priority"))
    assert record is not None
    with pytest.raises(DocumentOperationError, match="internal server error"):
        asyncio.run(record.update_metadata_async(label="Renamed"))


def test_reference_list_save_async_requires_id() -> None:
    api = AsyncReferenceListsAPI()
    api.snapshot.id = UNSET
    record = ReferenceListRecord(
        datahub_api=cast(Any, api),
        name="Priority",
        raw=api.snapshot,
    )
    with pytest.raises(AdminOperationError, match="has no id"):
        asyncio.run(record.update_metadata_async(label="Renamed"))


# ---------------------------------------------------------------------------
# workflows: definition service async paging
# ---------------------------------------------------------------------------


def test_workflow_definitions_list_async_and_list_all_async() -> None:
    api = AsyncWorkflowsAPI()
    api.definitions = [
        type("Definition", (), {"id": "wf-1", "name": "investigation_workflow"})(),
        type("Definition", (), {"id": "wf-2", "name": "review_workflow"})(),
        type("Definition", (), {"id": "wf-3", "name": "audit_workflow"})(),
    ]
    service = WorkflowDefinitionsService(workflows_api=cast(Any, api))

    listed = asyncio.run(service.list_async(limit=2))
    assert [d.name for d in listed] == ["investigation_workflow", "review_workflow"]

    all_defs = asyncio.run(service.list_all_async(batch_size=2))
    assert [d.name for d in all_defs] == [
        "investigation_workflow",
        "review_workflow",
        "audit_workflow",
    ]

    with pytest.raises(WorkflowOperationError, match="batch_size must be greater than 0"):
        asyncio.run(service.list_all_async(batch_size=0))


# ---------------------------------------------------------------------------
# workflows: task service async list / get + task action lookup
# ---------------------------------------------------------------------------


def test_workflow_tasks_list_async_and_get_async() -> None:
    api = AsyncWorkflowsAPI()
    service = WorkflowTasksService(workflows_api=cast(Any, api), current_username="sdk-user")

    tasks = asyncio.run(service.list_async(limit=5))
    assert [task.id for task in tasks] == ["task-1"]

    all_tasks = asyncio.run(service.list_all_async(batch_size=5))
    assert [task.id for task in all_tasks] == ["task-1"]

    fetched = asyncio.run(service.get_async(task_id="task-1"))
    assert fetched is not None
    assert fetched.id == "task-1"

    with pytest.raises(WorkflowOperationError, match="batch_size must be greater than 0"):
        asyncio.run(service.list_all_async(batch_size=0))


def test_workflow_tasks_get_async_returns_none_when_missing() -> None:
    class MissingAsyncAPI(AsyncWorkflowsAPI):
        async def get_workflow_task_async(self, **kwargs: Any) -> Any:
            self.calls.append(("get_workflow_task_async", kwargs))
            return None

    service = WorkflowTasksService(workflows_api=cast(Any, MissingAsyncAPI()))
    assert asyncio.run(service.get_async(task_id="task-1")) is None


def test_workflow_task_action_lookup_by_name_and_missing() -> None:
    task = WorkflowTask(
        workflows_api=cast(Any, FakeWorkflowsAPI()),
        raw=WorkflowTaskRep(
            id="task-1",
            name="Review",
            actions=[{"id": "approve", "name": "Approve"}],
        ),
    )
    assert task.action("Approve").id == "approve"
    with pytest.raises(WorkflowOperationError, match="No action named 'Reject'"):
        task.action("Reject")


# ---------------------------------------------------------------------------
# workflows: task async claim / assign / release / refresh / complete
# ---------------------------------------------------------------------------


def _bound_task(api: FakeWorkflowsAPI, **overrides: Any) -> WorkflowTask:
    raw = WorkflowTaskRep(
        id="task-1",
        name="Review",
        assignee="analyst",
        process_instance_id="process-1",
        entity_name="person",
        entity_instance_id="person-1",
        workflow_name="person_verification_workflow",
        actions=[{"id": "approve", "name": "Approve"}],
    )
    return WorkflowTask(workflows_api=cast(Any, api), raw=raw, **overrides)


def test_workflow_task_assign_async_and_claim_async_refresh() -> None:
    api = AsyncWorkflowsAPI()
    task = _bound_task(api)

    assigned = asyncio.run(task.assign_async("reviewer"))
    assert assigned is task
    assert api.snapshot.assignee == "reviewer"
    call_names = [name for name, _ in api.calls]
    assert "update_claim_workflow_task" in call_names
    assert "get_workflow_task" in call_names

    api2 = AsyncWorkflowsAPI()
    claim_task = _bound_task(api2)
    claimed = asyncio.run(claim_task.claim_async())
    assert claimed is claim_task


def test_workflow_task_claim_async_requires_id() -> None:
    task = WorkflowTask(
        workflows_api=cast(Any, AsyncWorkflowsAPI()),
        raw=WorkflowTaskRep(name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="has no id"):
        asyncio.run(task.assign_async("reviewer"))


def test_workflow_task_refresh_async_and_missing() -> None:
    api = AsyncWorkflowsAPI()
    task = _bound_task(api)
    refreshed = asyncio.run(task.refresh_async())
    assert refreshed.id == "task-1"

    no_id = WorkflowTask(
        workflows_api=cast(Any, api),
        raw=WorkflowTaskRep(name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="has no id"):
        asyncio.run(no_id.refresh_async())

    class MissingAPI(AsyncWorkflowsAPI):
        async def get_workflow_task_async(self, **kwargs: Any) -> Any:
            self.calls.append(("get_workflow_task_async", kwargs))
            return None

    missing = WorkflowTask(
        workflows_api=cast(Any, MissingAPI()),
        raw=WorkflowTaskRep(id="task-1", name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="was not found"):
        asyncio.run(missing.refresh_async())


def test_workflow_task_release_sync_and_async_variants() -> None:
    api = FakeWorkflowsAPI()
    task = _bound_task(api)
    task.release()
    assert ("update_claim_released_workflow_task", {"task_id": "task-1"}) in api.calls

    admin_api = FakeWorkflowsAPI()
    admin_task = _bound_task(admin_api)
    admin_task.release(administrator=True)
    assert any(
        name == "update_claim_released_by_administrator_workflow_task"
        for name, _ in admin_api.calls
    )

    async_api = AsyncWorkflowsAPI()
    async_task = _bound_task(async_api)
    asyncio.run(async_task.release_async())
    assert any(name == "update_claim_released_workflow_task" for name, _ in async_api.calls)

    async_admin_api = AsyncWorkflowsAPI()
    async_admin_task = _bound_task(async_admin_api)
    asyncio.run(async_admin_task.release_async(administrator=True))
    assert any(
        name == "update_claim_released_by_administrator_workflow_task"
        for name, _ in async_admin_api.calls
    )


def test_workflow_task_release_async_requires_id() -> None:
    no_id = WorkflowTask(
        workflows_api=cast(Any, AsyncWorkflowsAPI()),
        raw=WorkflowTaskRep(name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="has no id"):
        asyncio.run(no_id.release_async())


def test_workflow_task_complete_async_sends_action_and_refreshes() -> None:
    api = AsyncWorkflowsAPI()
    task = _bound_task(api)
    result = asyncio.run(task.complete_async(action={"id": "approve"}))
    assert result is task
    assert any(name == "update_complete_workflow_task" for name, _ in api.calls)


def test_workflow_task_complete_async_guards() -> None:
    no_id = WorkflowTask(
        workflows_api=cast(Any, AsyncWorkflowsAPI()),
        raw=WorkflowTaskRep(name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="has no id"):
        asyncio.run(no_id.complete_async(action={"id": "approve"}))

    api = AsyncWorkflowsAPI()
    task = _bound_task(api)
    with pytest.raises(WorkflowOperationError, match="either document_field_values"):
        asyncio.run(
            task.complete_async(
                action={"id": "approve"},
                document_field_values={"a": 1},
                prompt_field_values={"b": 2},
            )
        )

    with pytest.raises(WorkflowOperationError, match="require WorkflowsService"):
        asyncio.run(task.complete_async(action={"id": "approve"}, document_field_values={"a": 1}))


def test_workflow_task_complete_async_writes_document_fields() -> None:
    """The document write in a coroutine must use the async path."""

    class FakeDoc:
        def __init__(self) -> None:
            self.updated: dict[str, Any] | None = None

        def update(self, values: dict[str, Any]) -> None:
            raise AssertionError("complete_async must not run the sync document update")

        async def update_async(self, values: dict[str, Any]) -> None:
            self.updated = values

    doc = FakeDoc()

    class FakeDocs:
        def get(self, *, entity_type_name: str, document_id: str) -> object | None:
            raise AssertionError("complete_async must not run the sync document read")

        async def get_async(self, *, entity_type_name: str, document_id: str) -> object | None:
            assert entity_type_name == "person"
            assert document_id == "person-1"
            return doc

    api = AsyncWorkflowsAPI()
    task = _bound_task(api, documents=cast(Any, FakeDocs()))
    asyncio.run(task.complete_async(action={"id": "approve"}, document_field_values={"s": "DONE"}))
    assert doc.updated == {"s": "DONE"}


def test_workflow_task_complete_async_missing_document_raises() -> None:
    class FakeDocs:
        def get(self, *, entity_type_name: str, document_id: str) -> object | None:
            raise AssertionError("complete_async must not run the sync document read")

        async def get_async(self, *, entity_type_name: str, document_id: str) -> object | None:
            return None

    api = AsyncWorkflowsAPI()
    task = _bound_task(api, documents=cast(Any, FakeDocs()))
    with pytest.raises(WorkflowOperationError, match="was not found"):
        asyncio.run(
            task.complete_async(action={"id": "approve"}, document_field_values={"s": "DONE"})
        )


def test_workflow_task_complete_async_falls_back_when_refresh_fails() -> None:
    class FallbackAPI(AsyncWorkflowsAPI):
        async def get_workflow_task_async(self, **kwargs: Any) -> Any:
            self.calls.append(("get_workflow_task_async", kwargs))
            return None

    api = FallbackAPI()
    task = _bound_task(api)
    # refresh_async raises "was not found" -> complete_async swallows and returns self.
    assert asyncio.run(task.complete_async(action={"id": "approve"})) is task


# ---------------------------------------------------------------------------
# workflows: instance sync + async operations
# ---------------------------------------------------------------------------


def test_workflow_instance_refresh_cancel_history_current_tasks() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = service.get(instance_id="process-1")
    assert instance is not None
    assert instance.id == "process-1"

    assert instance.refresh().id == "process-1"
    # current_tasks filters by processInstanceId; snapshot task matches process-1.
    tasks = instance.current_tasks()
    assert [task.id for task in tasks] == ["task-1"]
    # history filters to this process id, which has no history entries.
    assert instance.history() == []
    instance.cancel()
    assert any(name == "delete_workflow_process" for name, _ in api.calls)


def test_workflow_instance_async_refresh_history_cancel() -> None:
    api = AsyncWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = asyncio.run(service.get_async(instance_id="process-1"))
    assert instance is not None

    refreshed = asyncio.run(instance.refresh_async())
    assert refreshed.id == "process-1"
    assert asyncio.run(instance.history_async()) == []

    asyncio.run(instance.cancel_async())
    assert any(name == "delete_workflow_process" for name, _ in api.calls)


def test_workflow_instance_without_id_guards_and_empty_collections() -> None:
    api = FakeWorkflowsAPI()
    instance = WorkflowInstance(workflows_api=cast(Any, api), raw={})
    assert instance.id is None
    assert instance.current_tasks() == []
    assert instance.history() == []
    assert asyncio.run(instance.history_async()) == []
    with pytest.raises(WorkflowOperationError, match="has no id"):
        instance.refresh()
    with pytest.raises(WorkflowOperationError, match="has no id"):
        asyncio.run(instance.refresh_async())
    with pytest.raises(WorkflowOperationError, match="has no id"):
        instance.cancel()
    with pytest.raises(WorkflowOperationError, match="has no id"):
        asyncio.run(instance.cancel_async())


def test_workflow_instance_refresh_async_missing_raises() -> None:
    api = AsyncWorkflowsAPI()
    instance = WorkflowInstance(workflows_api=cast(Any, api), raw={"id": "process-missing"})
    with pytest.raises(WorkflowOperationError, match="was not found"):
        asyncio.run(instance.refresh_async())


# ---------------------------------------------------------------------------
# workflows: service-level async list / get / cancel + start
# ---------------------------------------------------------------------------


def test_workflows_service_async_list_get_cancel() -> None:
    api = AsyncWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    active = asyncio.run(service.list_async(filter="active", limit=5))
    assert [inst.id for inst in active] == ["process-1"]

    all_instances = asyncio.run(service.list_async(filter="all", limit=5))
    assert [inst.id for inst in all_instances] == ["process-1", "process-2"]

    all_paged = asyncio.run(service.list_all_async(batch_size=5, filter="all"))
    assert [inst.id for inst in all_paged] == ["process-1", "process-2"]

    fetched = asyncio.run(service.get_async(instance_id="process-1"))
    assert fetched is not None and fetched.id == "process-1"
    assert asyncio.run(service.get_async(instance_id="missing")) is None

    asyncio.run(service.cancel_async(instance_id="process-1"))
    assert any(name == "delete_workflow_process" for name, _ in api.calls)

    with pytest.raises(WorkflowOperationError, match="batch_size must be greater than 0"):
        asyncio.run(service.list_all_async(batch_size=0, filter="all"))


def test_workflows_service_sync_get_and_cancel() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    assert service.get(instance_id="process-1") is not None
    service.cancel(instance_id="process-1")
    assert any(name == "delete_workflow_process" for name, _ in api.calls)


def test_workflows_service_start_builds_body_from_document_id() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = service.start(
        workflow_name="investigation_workflow",
        document_id="person-1",
        variables={"OWNER": "sas"},
    )
    assert instance.id == "process-1"
    start_call = next(
        kwargs for name, kwargs in api.calls if name == "start_workflow_process_by_name"
    )
    contexts = start_call["body"]
    assert contexts[0].entity_instance_id == "person-1"
    assert contexts[0].additional_properties["entityTypeName"] == "investigation"


def test_workflows_service_start_async_builds_body_from_document_id() -> None:
    api = AsyncWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = asyncio.run(
        service.start_async(
            workflow_name="investigation_workflow",
            document_id="person-1",
            variables={"OWNER": "sas"},
        )
    )
    assert instance.id == "process-1"


def test_workflows_service_start_async_validation_guards() -> None:
    api = AsyncWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    with pytest.raises(WorkflowOperationError, match="Use either body or document_ref"):
        asyncio.run(
            service.start_async(
                workflow_name="investigation_workflow",
                body={"documentId": "person-1"},
                document_id="person-1",
            )
        )
    with pytest.raises(WorkflowOperationError, match="requires document_ref, document_id, or body"):
        asyncio.run(service.start_async(workflow_name="investigation_workflow"))


def test_workflows_service_start_async_accepts_raw_body() -> None:
    api = AsyncWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = asyncio.run(
        service.start_async(
            workflow_name="investigation_workflow",
            body={"documentId": "person-9", "entityTypeName": "investigation"},
        )
    )
    assert instance.id == "process-1"


def test_unwrap_workflow_process_returns_first_item() -> None:
    created = type("Created", (), {"items": [{"id": "process-7"}]})()
    assert _unwrap_workflow_process(created) == {"id": "process-7"}


def test_workflows_service_start_unwraps_items_collection() -> None:
    class ItemsStartAPI(AsyncWorkflowsAPI):
        def start_workflow_process_by_name(self, **kwargs: Any) -> Any:
            self.calls.append(("start_workflow_process_by_name", kwargs))
            return type("Created", (), {"items": [self.active_process]})()

    api = ItemsStartAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = service.start(workflow_name="investigation_workflow", document_id="person-1")
    assert instance.id == "process-1"


def test_claim_async_resolves_the_assignee_without_a_sync_read() -> None:
    """A task with no local assignee must re-read it asynchronously.

    ``claim_async`` called the sync resolver, and evaluated it before its
    first await, so the blocking ``get_workflow_task`` ran on the event-loop
    thread. The document path had the same defect.
    """

    class SyncTrapAPI(AsyncWorkflowsAPI):
        def get_workflow_task(self, **kwargs: Any) -> Any:
            raise AssertionError("claim_async must not run the sync task read")

        async def get_workflow_task_async(self, *, task_id: str) -> Any:
            self.calls.append(("get_workflow_task_async", {"task_id": task_id}))
            return WorkflowTaskRep(id=task_id, assignee="resolved.user")

    api = SyncTrapAPI()
    # No local assignee and no configured username, so the resolver must re-read.
    task = WorkflowTask(
        workflows_api=cast(Any, api),
        raw=WorkflowTaskRep(id="task-1", name="Review"),
    )

    asyncio.run(task.claim_async())

    assert ("get_workflow_task_async", {"task_id": "task-1"}) in api.calls
    claims = [name for name, _ in api.calls if "claim" in name]
    assert claims, f"the claim never happened: {api.calls}"

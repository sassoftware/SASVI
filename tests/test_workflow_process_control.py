# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for workflow process control and batch task operations."""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowError2
from sasvi.errors import WorkflowNotFoundError, WorkflowOperationError, WorkflowStateError
from sasvi.workflows import WorkflowInstance, WorkflowsService
from sasvi.workflows.service import _SELECTION_LIMIT, _selection_chunks

from .test_capabilities import FakeWorkflowsAPI


class AsyncProcessControlAPI(FakeWorkflowsAPI):
    """Adds the ``*_async`` twins so the async paths hit the same fake."""

    async def get_workflow_process_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_process(**kwargs)

    async def update_suspend_workflow_process_async(self, **kwargs: Any) -> Any:
        return self.update_suspend_workflow_process(**kwargs)

    async def update_resume_workflow_process_async(self, **kwargs: Any) -> Any:
        return self.update_resume_workflow_process(**kwargs)

    async def suspend_workflow_processes_selected_async(self, **kwargs: Any) -> Any:
        return self.suspend_workflow_processes_selected(**kwargs)

    async def resume_workflow_processes_selected_async(self, **kwargs: Any) -> Any:
        return self.resume_workflow_processes_selected(**kwargs)

    async def delete_workflow_processes_selected_async(self, **kwargs: Any) -> Any:
        return self.delete_workflow_processes_selected(**kwargs)

    async def claim_workflow_tasks_selected_async(self, **kwargs: Any) -> Any:
        return self.claim_workflow_tasks_selected(**kwargs)

    async def claim_released_workflow_tasks_selected_async(self, **kwargs: Any) -> Any:
        return self.claim_released_workflow_tasks_selected(**kwargs)

    async def claim_released_workflow_tasks_by_administrator_selected_async(
        self, **kwargs: Any
    ) -> Any:
        return self.claim_released_workflow_tasks_by_administrator_selected(**kwargs)


def _service(api: FakeWorkflowsAPI) -> WorkflowsService:
    return WorkflowsService(workflows_api=cast(Any, api))


def _resources(calls: list[tuple[str, dict[str, Any]]], op: str) -> list[list[str]]:
    return [kwargs["resources"] for name, kwargs in calls if name == op]


# ---------------------------------------------------------------------------
# chunker
# ---------------------------------------------------------------------------


def test_selection_chunks_split_at_the_documented_cap_in_order() -> None:
    ids = [f"p-{index}" for index in range(250)]
    chunks = _selection_chunks(ids, label="instance_ids")
    # 250 ids become 100 / 100 / 50, order preserved, nothing dropped.
    assert [len(chunk.resources) for chunk in chunks] == [100, 100, 50]  # type: ignore[arg-type]
    assert _SELECTION_LIMIT == 100
    flattened = [resource for chunk in chunks for resource in chunk.resources]  # type: ignore[union-attr]
    assert flattened == ids
    assert all(chunk.version == 1 for chunk in chunks)
    assert _selection_chunks([], label="instance_ids") == []
    assert _selection_chunks(["a", "a"], label="x")[0].resources == ["a", "a"]


def test_selection_chunks_reject_bad_ids_before_any_request() -> None:
    with pytest.raises(WorkflowOperationError, match=r"instance_ids\[1\] must be a non-empty str"):
        _selection_chunks(["ok", ""], label="instance_ids")
    with pytest.raises(WorkflowOperationError, match=r"task_ids\[0\]"):
        _selection_chunks([cast(Any, 12)], label="task_ids")
    with pytest.raises(WorkflowOperationError, match="not a single string"):
        _selection_chunks(cast(Any, "p-1"), label="instance_ids")


# ---------------------------------------------------------------------------
# single-process suspend / resume
# ---------------------------------------------------------------------------


def test_service_suspend_and_resume_single_process() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    assert service.suspend(instance_id="process-1") is None
    assert api.active_process.is_suspended is True
    assert service.resume(instance_id="process-1") is None
    assert api.active_process.is_suspended is False
    assert api.calls == [
        ("update_suspend_workflow_process", {"process_id": "process-1"}),
        ("update_resume_workflow_process", {"process_id": "process-1"}),
    ]
    with pytest.raises(WorkflowNotFoundError):
        service.suspend(instance_id="missing")
    with pytest.raises(WorkflowNotFoundError):
        service.resume(instance_id="missing")

    class ConflictAPI(FakeWorkflowsAPI):
        def update_resume_workflow_process(self, **kwargs: Any) -> Any:
            return WorkflowError2(http_status_code=409, version=2, message="not suspended")

    with pytest.raises(WorkflowStateError, match="not suspended"):
        _service(ConflictAPI()).resume(instance_id="process-1")


def test_instance_suspend_and_resume_refresh_the_snapshot() -> None:
    api = FakeWorkflowsAPI()
    instance = _service(api).get(instance_id="process-1")
    assert instance is not None
    assert instance.is_suspended is False
    assert instance.suspend().is_suspended is True
    assert instance.suspend() is instance
    assert instance.resume().is_suspended is False
    ops = [op for op, _ in api.calls]
    assert ops[:3] == [
        "get_workflow_process",
        "update_suspend_workflow_process",
        "get_workflow_process",
    ]

    idless = WorkflowInstance(workflows_api=cast(Any, api), raw={"state": "RUNNING"})
    with pytest.raises(WorkflowOperationError, match="has no id"):
        idless.suspend()
    with pytest.raises(WorkflowOperationError, match="has no id"):
        idless.resume()


# ---------------------------------------------------------------------------
# selection ops on the service
# ---------------------------------------------------------------------------


def test_suspend_many_chunks_in_order_and_skips_empty_input() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    ids = [f"p-{index}" for index in range(250)]
    assert service.suspend_many(instance_ids=ids) is None
    sent = _resources(api.calls, "suspend_workflow_processes_selected")
    # Three requests of 100 / 100 / 50, in the caller's order.
    assert [len(chunk) for chunk in sent] == [100, 100, 50]
    assert [resource for chunk in sent for resource in chunk] == ids

    api.calls.clear()
    service.suspend_many(instance_ids=[])
    service.resume_many(instance_ids=())
    service.cancel_many(instance_ids=[])
    assert api.calls == []

    with pytest.raises(WorkflowOperationError, match=r"instance_ids\[1\]"):
        service.suspend_many(instance_ids=["p-1", ""])
    assert api.calls == []  # Validation happens before any request


def test_resume_many_and_cancel_many_use_their_selection_ops() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    service.resume_many(instance_ids=["p-1", "p-2"])
    service.cancel_many(instance_ids=["p-3"])
    assert [op for op, _ in api.calls] == [
        "resume_workflow_processes_selected",
        "delete_workflow_processes_selected",
    ]
    assert api.calls[0][1]["resources"] == ["p-1", "p-2"]
    assert api.calls[1][1]["resources"] == ["p-3"]

    class MissingAPI(FakeWorkflowsAPI):
        def delete_workflow_processes_selected(self, **kwargs: Any) -> Any:
            return WorkflowError2(http_status_code=404, version=2, message="missing")

    with pytest.raises(WorkflowNotFoundError):
        _service(MissingAPI()).cancel_many(instance_ids=["p-1"])


# ---------------------------------------------------------------------------
# task batches
# ---------------------------------------------------------------------------


def test_claim_many_sends_assignee_and_client_application() -> None:
    api = FakeWorkflowsAPI()
    tasks = _service(api).tasks
    ids = [f"t-{index}" for index in range(101)]
    assert tasks.claim_many(task_ids=ids, assignee="analyst") is None
    claims = [kwargs for op, kwargs in api.calls if op == "claim_workflow_tasks_selected"]
    assert [len(kwargs["resources"]) for kwargs in claims] == [100, 1]
    assert all(kwargs["assignee"] == "analyst" for kwargs in claims)
    assert all(kwargs["vi_client_application"] == "desktop" for kwargs in claims)

    api.calls.clear()
    tasks.claim_many(task_ids=["t-1"], assignee="analyst", client_application="mobile")
    assert api.calls[0][1]["vi_client_application"] == "mobile"

    api.calls.clear()
    with pytest.raises(WorkflowOperationError, match="non-empty assignee"):
        tasks.claim_many(task_ids=["t-1"], assignee="")
    with pytest.raises(WorkflowOperationError, match=r"task_ids\[0\]"):
        tasks.claim_many(task_ids=[""], assignee="analyst")
    tasks.claim_many(task_ids=[], assignee="analyst")
    assert api.calls == []


def test_release_many_picks_the_administrator_op_when_asked() -> None:
    api = FakeWorkflowsAPI()
    tasks = _service(api).tasks
    tasks.release_many(task_ids=["t-1", "t-2"])
    tasks.release_many(task_ids=["t-3"], administrator=True)
    assert [op for op, _ in api.calls] == [
        "claim_released_workflow_tasks_selected",
        "claim_released_workflow_tasks_by_administrator_selected",
    ]
    assert api.calls[0][1]["resources"] == ["t-1", "t-2"]
    assert api.calls[1][1]["resources"] == ["t-3"]
    api.calls.clear()
    tasks.release_many(task_ids=[])
    assert api.calls == []


# ---------------------------------------------------------------------------
# async twins
# ---------------------------------------------------------------------------


def test_async_single_process_control_and_instance_methods() -> None:
    api = AsyncProcessControlAPI()
    service = _service(api)

    async def scenario() -> None:
        assert await service.suspend_async(instance_id="process-1") is None
        assert api.active_process.is_suspended is True
        assert await service.resume_async(instance_id="process-1") is None
        assert api.active_process.is_suspended is False
        with pytest.raises(WorkflowNotFoundError):
            await service.suspend_async(instance_id="missing")
        with pytest.raises(WorkflowNotFoundError):
            await service.resume_async(instance_id="missing")

        instance = await service.get_async(instance_id="process-1")
        assert instance is not None
        assert (await instance.suspend_async()).is_suspended is True
        assert (await instance.resume_async()).is_suspended is False
        idless = WorkflowInstance(workflows_api=cast(Any, api), raw={})
        with pytest.raises(WorkflowOperationError, match="has no id"):
            await idless.suspend_async()
        with pytest.raises(WorkflowOperationError, match="has no id"):
            await idless.resume_async()

    asyncio.run(scenario())


def test_async_selection_ops_chunk_and_validate() -> None:
    api = AsyncProcessControlAPI()
    service = _service(api)
    ids = [f"p-{index}" for index in range(250)]

    async def scenario() -> None:
        await service.suspend_many_async(instance_ids=ids)
        sent = _resources(api.calls, "suspend_workflow_processes_selected")
        assert [len(chunk) for chunk in sent] == [100, 100, 50]
        assert [resource for chunk in sent for resource in chunk] == ids
        api.calls.clear()
        await service.resume_many_async(instance_ids=["p-1"])
        await service.cancel_many_async(instance_ids=["p-2"])
        assert [op for op, _ in api.calls] == [
            "resume_workflow_processes_selected",
            "delete_workflow_processes_selected",
        ]
        api.calls.clear()
        await service.suspend_many_async(instance_ids=[])
        await service.resume_many_async(instance_ids=[])
        await service.cancel_many_async(instance_ids=[])
        with pytest.raises(WorkflowOperationError, match=r"instance_ids\[0\]"):
            await service.cancel_many_async(instance_ids=[""])
        assert api.calls == []

        await service.tasks.claim_many_async(
            task_ids=["t-1"], assignee="analyst", client_application="mobile"
        )
        assert api.calls[-1][0] == "claim_workflow_tasks_selected"
        assert api.calls[-1][1]["assignee"] == "analyst"
        assert api.calls[-1][1]["vi_client_application"] == "mobile"
        with pytest.raises(WorkflowOperationError, match="non-empty assignee"):
            await service.tasks.claim_many_async(task_ids=["t-1"], assignee="")
        await service.tasks.release_many_async(task_ids=["t-1"])
        await service.tasks.release_many_async(task_ids=["t-2"], administrator=True)
        assert [op for op, _ in api.calls[-2:]] == [
            "claim_released_workflow_tasks_selected",
            "claim_released_workflow_tasks_by_administrator_selected",
        ]

    asyncio.run(scenario())

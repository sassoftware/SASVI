# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``WorkflowTask.complete`` checks everything it can before the PUT.

Completing a task cannot be undone. The completion PUT used to go first, and
only then did the code check for a bound document collection, the task's entity
ids, the target document, and the field names. Any of those failing read as
"completion failed" although the task was already complete, and a retry got 404.

Every check that needs no state change now runs before the PUT. A document
update that fails after the PUT raises ``WorkflowDocumentUpdateError``, which
says the task is complete.

``action=`` was annotated ``object`` and refused a plain string. It now
takes the action's name, resolved against the task's own actions before any
request.
"""

from __future__ import annotations

import asyncio
import pickle
from typing import Any, cast

import pytest

from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.workflows.models.action_rep import ActionRep
from sasvi._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from sasvi.documents import DocumentCollection
from sasvi.errors import (
    DocumentOperationError,
    SVIError,
    WorkflowDocumentUpdateError,
    WorkflowOperationError,
)
from sasvi.workflows.service import WorkflowTask
from tests.test_insights import FakeDatahubAPI, FakeFilesAPI, FakeFoldersAPI

MODES = ["sync", "async"]
_PUT = "update_complete_workflow_task"


class _WorkflowsAPI:
    """Workflows fake that records into the same log as the Data Hub fake."""

    def __init__(self, calls: list[tuple[str, dict[str, Any]]]) -> None:
        self.calls = calls

    def update_complete_workflow_task(self, **kwargs: Any) -> None:
        self.calls.append((_PUT, kwargs))

    async def update_complete_workflow_task_async(self, **kwargs: Any) -> None:
        self.calls.append((_PUT, kwargs))

    def get_workflow_task(self, **kwargs: Any) -> WorkflowTaskRep:
        self.calls.append(("get_workflow_task", kwargs))
        return _raw_task()

    async def get_workflow_task_async(self, **kwargs: Any) -> WorkflowTaskRep:
        self.calls.append(("get_workflow_task", kwargs))
        return _raw_task()


def _raw_task(**overrides: Any) -> WorkflowTaskRep:
    fields: dict[str, Any] = {
        "id": "task-1",
        "name": "Review",
        "process_instance_id": "process-1",
        "entity_name": "alerts",
        "entity_instance_id": "alert-1",
        "actions": [{"id": "approve", "name": "Approve"}, {"id": "reject", "name": "Reject"}],
    }
    fields.update(overrides)
    return WorkflowTaskRep(**fields)


def _task(
    datahub: FakeDatahubAPI | None,
    *,
    raw: WorkflowTaskRep | None = None,
    documents: Any = None,
) -> tuple[WorkflowTask, list[tuple[str, dict[str, Any]]]]:
    calls: list[tuple[str, dict[str, Any]]] = datahub.calls if datahub is not None else []
    if documents is None and datahub is not None:
        documents = DocumentCollection(
            datahub_api=cast(Any, datahub),
            files_api=cast(Any, FakeFilesAPI(datahub)),
            folders_api=cast(Any, FakeFoldersAPI(datahub)),
            sand_api=None,
        )
    task = WorkflowTask(
        workflows_api=cast(Any, _WorkflowsAPI(calls)),
        raw=raw or _raw_task(),
        documents=documents,
    )
    return task, calls


def _complete(task: WorkflowTask, mode: str, **kwargs: Any) -> WorkflowTask:
    if mode == "sync":
        return task.complete(**kwargs)
    return asyncio.run(task.complete_async(**kwargs))


def _names(calls: list[tuple[str, dict[str, Any]]]) -> list[str]:
    return [name.removesuffix("_async") for name, _ in calls]


class _NoDocument:
    def get(self, **kwargs: Any) -> None:
        return None

    async def get_async(self, **kwargs: Any) -> None:
        return None


@pytest.mark.parametrize("mode", MODES)
def test_no_bound_documents_is_refused_before_the_put(mode: str) -> None:
    task, calls = _task(None)
    with pytest.raises(WorkflowOperationError, match="require WorkflowsService"):
        _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "x"})
    assert _PUT not in _names(calls)


@pytest.mark.parametrize("mode", MODES)
def test_missing_entity_ids_are_refused_before_the_put(mode: str) -> None:
    raw = WorkflowTaskRep(id="task-1", name="Review")
    task, calls = _task(None, raw=raw, documents=_NoDocument())
    with pytest.raises(WorkflowOperationError, match="missing entity_name"):
        _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "x"})
    assert _PUT not in _names(calls)


@pytest.mark.parametrize("mode", MODES)
def test_missing_target_document_is_refused_before_the_put(mode: str) -> None:
    task, calls = _task(None, documents=_NoDocument())
    with pytest.raises(WorkflowOperationError, match="was not found"):
        _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "x"})
    assert _PUT not in _names(calls)


@pytest.mark.parametrize("mode", MODES)
def test_unusable_action_is_refused_before_the_put(mode: str) -> None:
    task, calls = _task(FakeDatahubAPI())
    with pytest.raises(WorkflowOperationError, match="action must be"):
        _complete(task, mode, action=42, document_field_values={"title": "x"})
    assert _names(calls) == []


@pytest.mark.parametrize("mode", MODES)
def test_unknown_field_is_refused_before_the_put(mode: str) -> None:
    # Case B of the review repro: the field does not exist on the entity type.
    datahub = FakeDatahubAPI(forbid_sync_metadata=(mode == "async"))
    task, calls = _task(datahub)
    with pytest.raises(SVIError, match="Unknown field 'status'"):
        _complete(task, mode, action={"id": "approve"}, document_field_values={"status": "x"})
    assert _PUT not in _names(calls)
    assert "patch_document" not in _names(calls)


@pytest.mark.parametrize("mode", MODES)
def test_source_entity_type_is_refused_before_the_put(mode: str) -> None:
    datahub = FakeDatahubAPI(entity_type_mode="SOURCE", forbid_sync_metadata=(mode == "async"))
    task, calls = _task(datahub)
    with pytest.raises(SVIError, match="SOURCE entity type"):
        _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "x"})
    assert _PUT not in _names(calls)


@pytest.mark.parametrize("mode", MODES)
def test_validation_runs_before_the_put_and_costs_no_extra_request(mode: str) -> None:
    # The budget is a plain lookup plus Document.update on the same fake.
    plain = FakeDatahubAPI(forbid_sync_metadata=(mode == "async"))
    plain_task, _ = _task(plain)
    documents = cast(DocumentCollection, plain_task._documents)
    if mode == "sync":
        found = documents.get(entity_type_name="alerts", document_id="alert-1")
        assert found is not None
        found.update({"title": "After"})
    else:

        async def lookup_and_update() -> None:
            found = await documents.get_async(entity_type_name="alerts", document_id="alert-1")
            assert found is not None
            await found.update_async({"title": "After"})

        asyncio.run(lookup_and_update())
    budget = _names(plain.calls)
    lock = budget.index("create_document_lock")
    assert "get_stored_object_by_name" in budget[:lock]

    datahub = FakeDatahubAPI(forbid_sync_metadata=(mode == "async"))
    task, calls = _task(datahub)
    _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "After"})

    # Same requests in the same order. The PUT lands after the metadata read
    # that validates the fields and before the lock that starts the write.
    assert _names(calls) == [*budget[:lock], _PUT, *budget[lock:], "get_workflow_task"]
    assert datahub.field_values["title"] == "After"


@pytest.mark.parametrize("mode", MODES)
def test_update_failure_after_the_put_says_the_task_is_complete(mode: str) -> None:
    datahub = FakeDatahubAPI()

    def refuse(**kwargs: Any) -> SasError:
        datahub.calls.append(("patch_document", kwargs))
        return SasError(message="rejected by the server", http_status_code=400)

    async def refuse_async(**kwargs: Any) -> SasError:
        return refuse(**kwargs)

    datahub.patch_document = refuse  # type: ignore[method-assign,assignment]
    datahub.patch_document_async = refuse_async  # type: ignore[method-assign,assignment]
    task, calls = _task(datahub)

    with pytest.raises(WorkflowDocumentUpdateError) as caught:
        _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "After"})

    error = caught.value
    assert error.task_completed is True
    assert error.task_id == "task-1"
    assert error.document_type == "alerts"
    assert error.document_id == "alert-1"
    assert error.status_code == 400
    assert isinstance(error.__cause__, DocumentOperationError)
    assert "is complete" in str(error)
    names = _names(calls)
    assert names.index(_PUT) < names.index("patch_document")


def test_document_update_error_round_trips_through_pickle() -> None:
    original = WorkflowDocumentUpdateError(
        "task is complete, document update failed",
        task_id="task-1",
        document_type="alerts",
        document_id="alert-1",
        status_code=400,
        details=["bad value"],
    )

    restored = pickle.loads(pickle.dumps(original))

    assert type(restored) is WorkflowDocumentUpdateError
    assert restored.args == original.args
    assert vars(restored) == vars(original)
    assert restored.task_completed is True
    assert isinstance(restored, WorkflowOperationError)


@pytest.mark.parametrize("mode", MODES)
def test_action_name_resolves_to_the_tasks_own_action(mode: str) -> None:
    task, calls = _task(None)

    _complete(task, mode, action="Reject")

    put = next(kwargs for name, kwargs in calls if name == _PUT)
    body = put["body"]
    assert isinstance(body, ActionRep)
    assert body.to_dict()["id"] == "reject"


@pytest.mark.parametrize("mode", MODES)
def test_unknown_action_name_is_refused_before_any_request(mode: str) -> None:
    task, calls = _task(FakeDatahubAPI())
    with pytest.raises(WorkflowOperationError, match=r"available: \['Approve', 'Reject'\]"):
        _complete(task, mode, action="Escalate", document_field_values={"title": "x"})
    assert _names(calls) == []

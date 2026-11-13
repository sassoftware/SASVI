# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from sasvi.workflows.service import (
    WorkflowDocumentRef,
    WorkflowOperationError,
    WorkflowsService,
    WorkflowTask,
)
from tests.test_capabilities import FakeWorkflowsAPI


def test_workflow_task_release_and_complete_cover_guard_and_fallback_paths() -> None:
    no_id_task = WorkflowTask(
        workflows_api=cast(Any, FakeWorkflowsAPI()),
        raw=WorkflowTaskRep(name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="has no id"):
        no_id_task.release()
    with pytest.raises(WorkflowOperationError, match="has no id"):
        no_id_task.complete(action={"id": "approve"})

    task = WorkflowTask(
        workflows_api=cast(Any, FakeWorkflowsAPI()),
        raw=WorkflowTaskRep(id="task-1", name="Review"),
    )
    with pytest.raises(
        WorkflowOperationError,
        match="either document_field_values or prompt_field_values",
    ):
        task.complete(
            action={"id": "approve"},
            document_field_values={"status": "DONE"},
            prompt_field_values={"legacy": "DONE"},
        )
    with pytest.raises(WorkflowOperationError, match="require WorkflowsService"):
        task.complete(action={"id": "approve"}, document_field_values={"status": "DONE"})

    class MissingEntityDocuments:
        def get(self, *, entity_type_name: str, document_id: str) -> object | None:
            raise AssertionError("lookup should not run without entity metadata")

    with pytest.raises(WorkflowOperationError, match="missing entity_name or entity_instance_id"):
        WorkflowTask(
            workflows_api=cast(Any, FakeWorkflowsAPI()),
            raw=WorkflowTaskRep(id="task-1", name="Review"),
            documents=cast(Any, MissingEntityDocuments()),
        ).complete(action={"id": "approve"}, document_field_values={"status": "DONE"})

    class MissingDocumentLookup:
        def get(self, *, entity_type_name: str, document_id: str) -> object | None:
            assert entity_type_name == "person"
            assert document_id == "person-1"
            return None

    with pytest.raises(
        WorkflowOperationError,
        match="Target document person/person-1 was not found",
    ):
        WorkflowTask(
            workflows_api=cast(Any, FakeWorkflowsAPI()),
            raw=WorkflowTaskRep(
                id="task-1",
                name="Review",
                entity_name="person",
                entity_instance_id="person-1",
            ),
            documents=cast(Any, MissingDocumentLookup()),
        ).complete(action={"id": "approve"}, document_field_values={"status": "DONE"})

    class FallbackRefreshAPI(FakeWorkflowsAPI):
        def get_workflow_task(self, **kwargs: Any) -> object:
            self.calls.append(("get_workflow_task", kwargs))
            return None

    fallback_task = WorkflowTask(
        workflows_api=cast(Any, FallbackRefreshAPI()),
        raw=WorkflowTaskRep(id="task-1", name="Review"),
    )

    assert fallback_task.complete(action={"id": "approve"}) is fallback_task


def test_completed_history_and_workflows_service_list_cover_empty_invalid_and_missing_paths() -> (
    None
):
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    assert [instance.id for instance in service.list(filter="all", limit=2)] == [
        "process-1",
        "process-2",
    ]
    assert service.get(instance_id="missing") is None
    with pytest.raises(WorkflowOperationError, match="must be one of"):
        service.list(filter=cast(Any, "unexpected"))


class _AsyncProcessesAPI(FakeWorkflowsAPI):
    async def get_workflow_processes_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_processes(**kwargs)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_completed_view_lists_only_complete_processes_with_the_server_count(mode: str) -> None:
    # The view was built from process history, which also holds rows for
    # running processes, so each running process came back labelled COMPLETE.
    api = _AsyncProcessesAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    if mode == "sync":
        page = service._list_page(filter="completed", limit=10)
    else:
        page = asyncio.run(service._list_page_async(filter="completed", limit=10))
    assert [instance.id for instance in page.items] == ["process-2"]
    assert all(instance.state == "COMPLETE" for instance in page.items)
    assert page.total == 1
    assert not any(call[0].startswith("get_workflow_processes_history") for call in api.calls)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_list_all_completed_pages_the_filtered_process_collection(mode: str) -> None:
    # list_all(filter="completed") uses the guarded process paginator.
    api = _AsyncProcessesAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    if mode == "sync":
        instances = service.list_all(filter="completed", batch_size=1)
    else:
        instances = asyncio.run(service.list_all_async(filter="completed", batch_size=1))
    assert [instance.id for instance in instances] == ["process-2"]
    assert {call[1].get("filter_") for call in api.calls} == {"eq(state,'COMPLETE')"}


def test_workflows_service_start_covers_definition_and_input_validation_paths() -> None:
    service = WorkflowsService(workflows_api=cast(Any, FakeWorkflowsAPI()))

    with pytest.raises(
        WorkflowOperationError,
        match="Use either body or document_ref/document_id/variables",
    ):
        service.start(
            workflow_name="investigation_workflow",
            body={"entityInstanceId": "person-1"},
            document_id="person-1",
        )
    with pytest.raises(WorkflowOperationError, match="Use either document_ref or document_id"):
        service.start(
            workflow_name="investigation_workflow",
            document_ref=WorkflowDocumentRef(
                entity_type_name="investigation",
                document_id="person-1",
            ),
            document_id="person-1",
        )
    with pytest.raises(WorkflowOperationError, match="requires document_ref, document_id, or body"):
        service.start(workflow_name="investigation_workflow")
    with pytest.raises(WorkflowOperationError, match="targets 'investigation', not 'person'"):
        service.start(
            workflow_name="investigation_workflow",
            document_ref=WorkflowDocumentRef(entity_type_name="person", document_id="person-1"),
        )

    class NoEntityDefinitionAPI(FakeWorkflowsAPI):
        def get_workflows(self, **kwargs: Any) -> Any:
            self.calls.append(("get_workflows", kwargs))
            return type("Collection", (), {"items": [{"name": "detached_workflow"}]})()

    class MissingDefinitionAPI(FakeWorkflowsAPI):
        def get_workflows(self, **kwargs: Any) -> Any:
            self.calls.append(("get_workflows", kwargs))
            return type("Collection", (), {"items": []})()

    with pytest.raises(WorkflowOperationError, match="does not declare an entity type"):
        WorkflowsService(workflows_api=cast(Any, NoEntityDefinitionAPI())).start(
            workflow_name="detached_workflow",
            document_id="person-1",
        )
    with pytest.raises(WorkflowOperationError, match="was not found"):
        WorkflowsService(workflows_api=cast(Any, MissingDefinitionAPI())).start(
            workflow_name="missing_workflow",
            document_id="person-1",
        )

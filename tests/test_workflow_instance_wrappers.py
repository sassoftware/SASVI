# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any, cast

import pytest

from sasvi._generated.workflows.models.workflow_process_rep import WorkflowProcessRep
from sasvi.workflows.service import WorkflowInstance, WorkflowOperationError
from tests.test_capabilities import FakeWorkflowsAPI


def test_workflow_instance_wrappers_cover_property_refresh_task_history_and_cancel_paths() -> None:
    api = FakeWorkflowsAPI()
    raw = {
        "id": "process-2",
        "workflowName": "Review Alert",
        "workflowDefinitionId": "wf-1",
        "workflowVersion": 3,
        "entityName": "alerts",
        "entityInstanceId": "alert-1",
        "entityInstanceLabel": "Alert 1",
        "startedAt": "2026-03-10T10:00:00Z",
        "completedAt": "2026-03-11T11:00:00Z",
        "startedBy": "analyst",
        "state": "COMPLETE",
        "completeReason": "APPROVED",
        "isSuspended": False,
    }
    api.get_workflow_tasks = lambda **kwargs: type(  # type: ignore[assignment]
        "Collection",
        (),
        {"items": [api.snapshot]},
    )()
    instance = WorkflowInstance(workflows_api=cast(Any, api), raw=raw, documents=None)

    assert instance.id == "process-2"
    assert instance.workflow_name == "Review Alert"
    assert instance.workflow_definition_id == "wf-1"
    assert instance.workflow_version == 3
    assert instance.entity_name == "alerts"
    assert instance.entity_instance_id == "alert-1"
    assert instance.entity_instance_label == "Alert 1"
    assert instance.started_at == "2026-03-10T10:00:00Z"
    assert instance.completed_at == "2026-03-11T11:00:00Z"
    assert instance.started_by == "analyst"
    assert instance.state == "COMPLETE"
    assert instance.complete_reason == "APPROVED"
    assert instance.is_suspended is False
    assert instance.is_active is False
    assert instance.is_completed is True
    assert instance.is_canceled is False
    assert "WorkflowInstance(id='process-2'" in repr(instance)
    assert instance.to_dict()["workflow_version"] == 3

    refreshed = instance.refresh()
    assert refreshed is instance
    assert any(name == "get_workflow_process" for name, _ in api.calls)

    tasks = instance.current_tasks(include_only_workable_tasks=False)
    assert len(tasks) == 1
    history = instance.history(start=0, limit=2)
    assert len(history) == 2
    instance.cancel()
    assert any(name == "delete_workflow_process" for name, _ in api.calls)


def test_workflow_instance_wrappers_cover_missing_id_and_missing_refresh_paths() -> None:
    api = FakeWorkflowsAPI()

    no_id = WorkflowInstance(workflows_api=cast(Any, api), raw={}, documents=None)
    assert no_id.current_tasks() == []
    assert no_id.history() == []
    with pytest.raises(WorkflowOperationError, match="has no id"):
        no_id.refresh()
    with pytest.raises(WorkflowOperationError, match="has no id"):
        no_id.cancel()

    missing_api = FakeWorkflowsAPI()
    missing_api.get_workflow_process = lambda **kwargs: None  # type: ignore[assignment]
    missing = WorkflowInstance(
        workflows_api=cast(Any, missing_api),
        raw={"id": "missing-process"},
        documents=None,
    )
    with pytest.raises(WorkflowOperationError, match="was not found"):
        missing.refresh()


def test_workflow_instance_treats_cancelled_variant_as_canceled() -> None:
    instance = WorkflowInstance(
        workflows_api=cast(Any, FakeWorkflowsAPI()),
        raw={"id": "process-cancelled", "state": "CANCELLED"},
        documents=None,
    )

    assert instance.state == "CANCELLED"
    assert instance.is_canceled is True


def test_generated_workflow_process_parser_accepts_cancelled_variant() -> None:
    parsed = WorkflowProcessRep.from_dict({"id": "process-cancelled", "state": "CANCELLED"})

    assert parsed.state == "CANCELLED"

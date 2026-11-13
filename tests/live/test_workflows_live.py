# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live workflow tests, driven by read-only runtime discovery.

Workflow definitions are not API-creatable (see the deliberate exclusions in
``tests/live_fixtures/manifest.yaml``), so every test hangs off the discovered
``workflow_binding`` fixture (``tests/live/residual.py``) and skips cleanly on
tenants without workflows. The lifecycle test requires
``SASVI_WORKFLOW_TASK_ASSIGNEE`` (no default) — implementing the old dynamic
suite's TODO and replacing the retired tenant contract's hardcoded assignee.
"""

# These waivers sat inside the module docstring with ":" before the
# reason, so the scanner (which needs "--" and reads comments only) waived
# nothing and cancel_many stayed a silent gap.
# live-waiver: WorkflowDefinitionsService.update_async -- the sync twin's label
#   round-trip below is the only version-neutral edit; async shares the path.
# live-waiver: WorkflowDefinitionsService.delete / WorkflowDefinitionsService.delete_async --
#   DELETE would remove the only bindable definition on the shared tenant.
# live-waiver: WorkflowsService.cancel_many / WorkflowsService.cancel_many_async -- a
#   selection cancel against the shared tenant would cancel real work; the chunking
#   and op wiring are pinned offline in tests/test_workflow_process_control.py.

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

import pytest

from sasvi.errors import SVIError, WorkflowOperationError, WorkflowStateError
from sasvi.workflows import WorkflowDefinitionUpdate, WorkflowTask

from . import residual
from .support import CleanupRegistry, create_managed_document, eventually, is_absence

# live-waiver: WorkflowDocumentRef -- coerced inside WorkflowsService.start from
# the bound Document the test passes, so the same request is already covered.
# live-waiver: WorkflowVariableDefinition -- part of WorkflowDefinitionCreate,
# and workflow definitions are deliberately not API-created on the shared
# tenant (they are excluded from the manifest); pinned offline in
# tests/test_workflows_service_edges.py.
pytestmark = [pytest.mark.live]


# live-waiver: WorkflowListFilter -- a Literal alias for list(filter=...); the
# "active", "all" and "completed" values it names are all sent live below.


def _matching_task(
    tasks: list[Any],
    *,
    process_id: str | None,
    entity_instance_id: str,
) -> Any | None:
    # The first task on the same document used to win, even when the
    # task of the process this test started came later in the list, so the
    # lifecycle could claim and complete somebody else's task. With a known
    # process id only that process's task matches.
    if process_id is not None:
        return next(
            (task for task in tasks if getattr(task, "workflow_instance_id", None) == process_id),
            None,
        )
    for task in tasks:
        if entity_instance_id in (
            getattr(task, "entity_instance_id", None),
            getattr(task, "resource_id", None),
        ):
            return task
    return None


def _matching_process(
    processes: list[Any],
    *,
    process_id: str | None,
    workflow_name: str,
    entity_instance_id: str,
) -> Any | None:
    if process_id is not None:  # See _matching_task
        return next((p for p in processes if getattr(p, "id", None) == process_id), None)
    for process in processes:
        if (
            getattr(process, "workflow_name", None) == workflow_name
            and getattr(process, "entity_instance_id", None) == entity_instance_id
        ):
            return process
    return None


@pytest.fixture()
def workflow_task_assignee() -> str:
    """Opt-in lifecycle assignee; a valid tenant user cannot be discovered."""
    assignee = os.environ.get("SASVI_WORKFLOW_TASK_ASSIGNEE")
    if not assignee:
        pytest.skip("workflow lifecycle needs SASVI_WORKFLOW_TASK_ASSIGNEE=<user>")
    return assignee


@pytest.fixture()
def workflow_document(
    live_client: Any,
    workflow_binding: residual.WorkflowBinding,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> Any:
    """A fresh document of the discovered workflow's bound entity type."""
    field_infos = residual.field_info_map(
        live_client.admin.entity_types.fields(name=workflow_binding.entity_name)
    )
    try:
        return create_managed_document(
            live_client,
            entity_type_name=workflow_binding.entity_name,
            field_infos=field_infos,
            cleanup=cleanup_registry,
            seed=sdt_token(),
        )
    except SVIError as exc:
        if not is_absence(exc):  # A 403/404 is "not writable"; anything else fails
            raise
        pytest.skip(f"workflow entity {workflow_binding.entity_name!r} is not writable here: {exc}")


@pytest.mark.live_read
@pytest.mark.smoke
def test_live_workflow_definitions_listed_and_bindable(
    live_client: Any,
    workflow_binding: residual.WorkflowBinding,
) -> None:
    workflows = live_client.admin.workflows.list()
    assert workflows
    assert workflows[0].raw is not None
    assert workflows[0].to_dict()["id"] is not None
    assert workflows[0].raw_dict()["name"] == workflows[0].name

    # The discovered binding is in the catalog...
    names = {getattr(workflow, "name", None) for workflow in workflows}
    assert workflow_binding.name in names

    # ...and the entity type it targets resolves on the tenant (absorbed from
    # the dynamic suite's bindability assertion).
    assert live_client.admin.entity_types.get(name=workflow_binding.entity_name) is not None


@pytest.mark.live_read
def test_live_workflow_definition_lookup_and_revisions(
    live_client: Any,
    workflow_binding: residual.WorkflowBinding,
) -> None:
    definitions = live_client.workflows.definitions
    definition = definitions.get_by_name(name=workflow_binding.name)
    assert definition is not None
    assert definition.name == workflow_binding.name
    assert definition.id is not None
    assert definition.entity_name == workflow_binding.entity_name
    assert definitions.get_by_name(name=f"{workflow_binding.name}__no_such_definition") is None

    fetched = definitions.get(definition_id=definition.id)
    assert fetched is not None
    assert fetched.id == definition.id
    assert fetched.to_dict()["workflow_version"] == fetched.workflow_version
    assert definitions.get(definition_id="00000000-0000-0000-0000-000000000000") is None

    with_xml = definitions.get(definition_id=definition.id, include_xml_model=True)
    assert with_xml is not None
    if with_xml.xml_model is not None:
        assert with_xml.xml_model.lstrip().startswith("<")
        assert "xml_model" not in with_xml.to_dict()
    assert with_xml.refresh().id == definition.id

    # Revisions are keyed by name; every revision shares it and carries its own id.
    # This also confirms live that ``filter=eq(name,...)`` works on ``/revisions``.
    revisions = definitions.revisions(name=workflow_binding.name, limit=50)
    assert revisions
    assert all(revision.name == workflow_binding.name for revision in revisions)
    assert all(revision.id is not None for revision in revisions)
    everything = definitions.revisions_all(name=workflow_binding.name, batch_size=1)
    assert {revision.id for revision in revisions} <= {revision.id for revision in everything}

    revision = definitions.revision(revision_id=revisions[0].id)
    assert revision is not None
    assert revision.id == revisions[0].id
    assert revision.name == workflow_binding.name
    assert definitions.revision(revision_id="00000000-0000-0000-0000-000000000000") is None


@pytest.mark.live_data
def test_live_workflow_start_by_definition_id(
    live_client: Any,
    workflow_binding: residual.WorkflowBinding,
    workflow_document: Any,
    cleanup_registry: CleanupRegistry,
) -> None:
    """Start a process by definition id, the documented second form of ``start``.

    The generated operation called
    ``isinstance(body, list[...])`` and raised ``TypeError`` before sending, and
    the live suite only ever started by name.
    """
    definition = live_client.workflows.definitions.get_by_name(name=workflow_binding.name)
    assert definition is not None and definition.id
    document_id = workflow_document.document_id
    try:
        process = live_client.workflows.start(
            definition_id=definition.id, document_ref=workflow_document
        )
    except WorkflowOperationError as exc:
        # Creating the document can auto-start its workflow (live, 2026-10-06:
        # 84035 "already running"). The refusal names the definition path, so
        # the by-id request was built and sent; cancel the automatic process and
        # start again to see the success path too.
        if "already running" not in str(exc):
            raise
        assert definition.id in str(exc)

        def _running() -> Any:
            return _matching_process(
                live_client.workflows.list(filter="active", limit=50),
                process_id=None,
                workflow_name=workflow_binding.name,
                entity_instance_id=document_id,
            )

        eventually(lambda: _running() is not None, timeout_seconds=30.0, interval_seconds=1.0)
        _running().cancel()
        eventually(lambda: _running() is None, timeout_seconds=30.0, interval_seconds=1.0)
        process = live_client.workflows.start(
            definition_id=definition.id, document_ref=workflow_document
        )
    assert process.id

    def _cancel_if_active() -> None:
        current = live_client.workflows.get(instance_id=process.id)
        if current is not None and current.is_active:
            current.cancel()

    cleanup_registry.add(f"cancel-workflow:{process.id}", _cancel_if_active)
    assert process.refresh().entity_instance_id == workflow_document.document_id


@pytest.mark.live_config
def test_live_workflow_definition_label_update_keeps_the_version(
    live_client: Any,
    workflow_binding: residual.WorkflowBinding,
    cleanup_registry: Any,
) -> None:
    """A label-only update is version-neutral; a stale precondition answers 412.

    Live-verified 2026-09-13: the service wants ``If-Unmodified-Since`` as an
    HTTP-date and rejects bodies that echo name, entity or audit fields, so this
    is the round-trip that proves the SDK's body shape and header form.
    """
    definitions = live_client.workflows.definitions
    definition = definitions.get_by_name(name=workflow_binding.name)
    assert definition is not None
    original_label = definition.label
    assert original_label
    cleanup_registry.add(
        f"restore-workflow-label:{definition.id}",
        lambda: definitions.update(
            definition_id=definition.id, changes=WorkflowDefinitionUpdate(label=original_label)
        ),
    )

    with pytest.raises(WorkflowStateError):
        definitions.update(
            definition_id=definition.id,
            changes=WorkflowDefinitionUpdate(label=f"{original_label} (stale)"),
            if_unmodified_since="Wed, 01 Jan 2020 00:00:00 GMT",
        )

    renamed = definitions.update(
        definition_id=definition.id,
        changes=WorkflowDefinitionUpdate(label=f"{original_label} (sdk live)"),
    )
    assert renamed.id == definition.id
    assert renamed.workflow_version == definition.workflow_version
    assert renamed.label == f"{original_label} (sdk live)"

    restored = definitions.update(
        definition_id=definition.id, changes=WorkflowDefinitionUpdate(label=original_label)
    )
    cleanup_registry.discard(f"restore-workflow-label:{definition.id}")
    assert restored.label == original_label
    assert restored.workflow_version == definition.workflow_version
    # The rename touches a real tenant definition; the restore is read
    # back from the server, not taken from the update's own response.
    reread = definitions.get_by_name(name=workflow_binding.name)
    assert reread is not None and reread.label == original_label


@pytest.mark.live_data
@pytest.mark.smoke
def test_live_workflow_process_can_be_started_and_task_progressed(
    live_client: Any,
    workflow_binding: residual.WorkflowBinding,
    workflow_task_assignee: str,
    workflow_document: Any,
    cleanup_registry: CleanupRegistry,
) -> None:
    assignee = workflow_task_assignee
    document_id = workflow_document.document_id

    process = None
    process_id = None
    try:
        process = live_client.workflows.start(
            workflow_name=workflow_binding.name,
            document_ref=workflow_document,
        )
    except WorkflowOperationError as exc:
        # A server error used to skip here, so a broken start read as green.
        if "already running" not in str(exc):
            raise
    else:
        process_id = getattr(process, "id", None)
        assert process_id is not None
        started_id = process_id

        def _cancel_if_active() -> None:
            current = live_client.workflows.get(instance_id=started_id)
            if current is not None and current.is_active:
                current.cancel()

        cleanup_registry.add(f"cancel-workflow:{started_id}", _cancel_if_active)
        assert live_client.workflows.get(instance_id=process_id) is not None
        refreshed_process = process.refresh()
        assert refreshed_process.entity_instance_id == document_id

        # Single-process suspend/resume through the instance...
        assert process.suspend().is_suspended is True
        assert process.resume().is_suspended is False
        # ...and through the selection endpoints with a one-id batch.
        live_client.workflows.suspend_many(instance_ids=[process_id])
        eventually(
            lambda: bool(live_client.workflows.get(instance_id=started_id).is_suspended),
            timeout_seconds=30.0,
            interval_seconds=1.0,
        )
        live_client.workflows.resume_many(instance_ids=[process_id])
        eventually(
            lambda: not live_client.workflows.get(instance_id=started_id).is_suspended,
            timeout_seconds=30.0,
            interval_seconds=1.0,
        )

    task_holder: dict[str, Any] = {}
    process_holder: dict[str, Any] = {}

    def _task_available() -> bool:
        active_processes = live_client.workflows.list(filter="active", limit=50)
        all_processes = live_client.workflows.list(filter="all", limit=50)
        matched_process = _matching_process(
            active_processes or all_processes,
            process_id=process_id,
            workflow_name=workflow_binding.name,
            entity_instance_id=document_id,
        )
        if matched_process is not None:
            process_holder["process"] = matched_process
            tasks = matched_process.current_tasks(include_only_workable_tasks=False)
        else:
            tasks = live_client.workflows.tasks.list(include_only_workable_tasks=False)
        task = _matching_task(
            tasks,
            process_id=getattr(process_holder.get("process"), "id", process_id),
            entity_instance_id=document_id,
        )
        if task is None:
            return False
        task_holder["task"] = task
        return True

    eventually(_task_available, timeout_seconds=30.0, interval_seconds=1.0)
    process = process_holder.get("process", process)

    task = live_client.workflows.tasks.get(task_id=task_holder["task"].id)
    assert isinstance(task, WorkflowTask)

    task_snapshot = task.to_dict()
    assert task_snapshot["id"] == task.id
    assert task.raw_dict()["id"] == task.id
    assert task_snapshot.get("entity_instance_id") == document_id or (
        task_snapshot.get("entityInstanceId") == document_id
    )
    assert task.entity_instance_id == document_id
    document_tasks = workflow_document.current_tasks(include_only_workable_tasks=False)
    assert any(current.id == task.id for current in document_tasks)
    assigned = task.assign(assignee)
    assert assigned.assignee == assignee
    claimed = assigned.claim(assignee=assignee)
    assert claimed.assignee == assignee
    assert claimed.entity_instance_id == document_id

    # Batch release/claim with a one-id selection on the task we already hold.
    live_client.workflows.tasks.release_many(task_ids=[task.id], administrator=True)
    assert claimed.refresh().assignee in {None, ""}
    live_client.workflows.tasks.claim_many(task_ids=[task.id], assignee=assignee)
    assert claimed.refresh().assignee == assignee

    actions = getattr(claimed, "actions", None)
    assert isinstance(actions, list) and actions
    assert all(action.to_dict()["id"] is not None for action in actions)
    for action in actions:
        if action.variables:
            assert all(variable.to_dict()["name"] is not None for variable in action.variables)
    released = claimed.release(administrator=True)
    assert released.assignee in {None, ""}
    refreshed_task = live_client.workflows.tasks.get(task_id=task.id)
    assert refreshed_task is not None
    assert refreshed_task.refresh().id == task.id
    actions = refreshed_task.actions
    assert actions
    reclaimed = refreshed_task.claim(assignee=assignee)
    completed = reclaimed.complete(action=actions[0])
    assert completed is not None
    assert completed.entity_instance_id == document_id

    if process is not None:
        process_payload = process.to_dict()
        assert process_payload["id"] == process.id
        assert process.raw_dict()["id"] == process.id
        # The process moves past the completed task. A multi-step definition
        # (procurement tenant: investigation_workflow) immediately opens the
        # next one, so "no tasks left" is not the contract; "not this task" is.
        eventually(
            lambda: (
                task.id
                not in {
                    current.id
                    for current in process.current_tasks(include_only_workable_tasks=False)
                }
            ),
            timeout_seconds=30.0,
            interval_seconds=1.0,
        )
        fetched = live_client.workflows.get(instance_id=process.id)
        assert fetched is not None
        assert fetched.refresh().id == process.id
        history = process.history(limit=20)
        assert history
        assert any(entry.entity_instance_id == document_id for entry in history)
        assert any(entry.process_instance_id == process.id for entry in history)
        assert all(entry.to_dict()["process_instance_id"] == process.id for entry in history)
        # A 500 from the completed-process listing used to skip the test.
        # The view lists COMPLETE processes only. A multi-step definition
        # keeps this process RUNNING after one task, so it must be absent then;
        # it used to appear because every process with history was listed.
        completed_processes = live_client.workflows.list_all(filter="completed")
        assert all(entry.is_completed for entry in completed_processes)
        completed_ids = {entry.id for entry in completed_processes}
        assert (process.id in completed_ids) == bool(fetched.refresh().is_completed)

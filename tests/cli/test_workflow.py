# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the `sasvi workflow` command group."""

from __future__ import annotations

import json
import re
import shlex
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi.workflows import WorkflowDefinition

# --- Stub services -----------------------------------------------------------


def _definition(**overrides: Any) -> WorkflowDefinition:
    payload = {
        "id": "wf-1",
        "name": "investigation_workflow",
        "label": "Investigation",
        "entityName": "investigation",
        "workflowVersion": 3,
        "enabled": True,
        "lastUpdatedBy": "admin",
    }
    payload.update(overrides)
    return WorkflowDefinition(payload)


class _Record:
    """Minimal record with attributes and ``to_dict`` (mirrors SDK handles)."""

    def __init__(self, **fields: Any) -> None:
        self._fields = fields
        for key, value in fields.items():
            setattr(self, key, value)

    def to_dict(self) -> dict[str, Any]:
        return dict(self._fields)


class _StubTask(_Record):
    def __init__(self, calls: list[tuple[str, dict[str, Any]]], **fields: Any) -> None:
        super().__init__(**fields)
        self._calls = calls

    def claim(self, *, assignee: str | None = None) -> _StubTask:
        self._calls.append(("task.claim", {"id": self.id, "assignee": assignee}))
        return self

    def release(self, *, administrator: bool = False) -> _StubTask:
        self._calls.append(("task.release", {"id": self.id, "administrator": administrator}))
        return self


class _StubDefinitions:
    def __init__(self, calls: list[tuple[str, dict[str, Any]]]) -> None:
        self.calls = calls

    def list(self, *, limit: int = 20) -> list[WorkflowDefinition]:
        self.calls.append(("definitions.list", {"limit": limit}))
        return [_definition()]

    def list_all(self) -> list[WorkflowDefinition]:
        self.calls.append(("definitions.list_all", {}))
        return [_definition(), _definition(id="wf-2", name="second")]

    def get(self, *, definition_id: str) -> WorkflowDefinition | None:
        self.calls.append(("definitions.get", {"definition_id": definition_id}))
        return _definition() if definition_id == "wf-1" else None

    def get_by_name(self, *, name: str) -> WorkflowDefinition | None:
        self.calls.append(("definitions.get_by_name", {"name": name}))
        return _definition() if name == "investigation_workflow" else None

    def revisions(self, *, name: str, limit: int = 20) -> list[WorkflowDefinition]:
        self.calls.append(("definitions.revisions", {"name": name, "limit": limit}))
        return [_definition(workflowVersion=3), _definition(id="wf-0", workflowVersion=2)]


class _StubTasks:
    def __init__(self, calls: list[tuple[str, dict[str, Any]]]) -> None:
        self.calls = calls

    def list(self, *, limit: int = 20, include_only_workable_tasks: bool = True) -> list[_Record]:
        self.calls.append((
            "tasks.list",
            {"limit": limit, "include_only_workable_tasks": include_only_workable_tasks},
        ))
        return [_Record(id="task-1", name="Review", assignee=None, workflow_name="wf")]

    def get(self, *, task_id: str) -> _StubTask | None:
        self.calls.append(("tasks.get", {"task_id": task_id}))
        return _StubTask(self.calls, id=task_id, name="Review") if task_id != "missing" else None

    def claim_many(self, *, task_ids: list[str], assignee: str) -> None:
        self.calls.append(("tasks.claim_many", {"task_ids": task_ids, "assignee": assignee}))

    def release_many(self, *, task_ids: list[str], administrator: bool = False) -> None:
        self.calls.append((
            "tasks.release_many",
            {"task_ids": task_ids, "administrator": administrator},
        ))


class _StubWorkflows:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.definitions = _StubDefinitions(self.calls)
        self.tasks = _StubTasks(self.calls)

    def list(self, *, filter: str = "active", limit: int = 20) -> list[_Record]:  # noqa: A002
        self.calls.append(("list", {"filter": filter, "limit": limit}))
        return [
            _Record(
                id="proc-1",
                workflow_name="investigation_workflow",
                entity_name="investigation",
                entity_instance_id="doc-1",
                state="RUNNING",
                is_suspended=False,
                started_at="2026-09-12T10:00:00Z",
            )
        ]

    def get(self, *, instance_id: str) -> _Record | None:
        self.calls.append(("get", {"instance_id": instance_id}))
        return _Record(id=instance_id, state="RUNNING") if instance_id != "missing" else None

    def start(self, **kwargs: Any) -> _Record:
        self.calls.append(("start", kwargs))
        return _Record(id="proc-9", state="RUNNING")

    def suspend(self, *, instance_id: str) -> None:
        self.calls.append(("suspend", {"instance_id": instance_id}))

    def resume(self, *, instance_id: str) -> None:
        self.calls.append(("resume", {"instance_id": instance_id}))

    def cancel(self, *, instance_id: str) -> None:
        self.calls.append(("cancel", {"instance_id": instance_id}))

    def suspend_many(self, *, instance_ids: list[str]) -> None:
        self.calls.append(("suspend_many", {"instance_ids": instance_ids}))

    def resume_many(self, *, instance_ids: list[str]) -> None:
        self.calls.append(("resume_many", {"instance_ids": instance_ids}))

    def cancel_many(self, *, instance_ids: list[str]) -> None:
        self.calls.append(("cancel_many", {"instance_ids": instance_ids}))


class _StubClient:
    def __init__(self, workflows: _StubWorkflows) -> None:
        self.workflows = workflows
        self.admin = SimpleNamespace()

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install(monkeypatch) -> _StubWorkflows:
    from sasvi.cli import client as cli_client

    workflows = _StubWorkflows()
    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _StubClient(workflows))
    return workflows


# --- definitions -------------------------------------------------------------


def test_workflow_definitions_list_table_and_json(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["workflow", "definitions", "list", "--limit", "5"])
    assert result.exit_code == 0, result.output
    assert "investigation_workflow" in result.output
    assert workflows.calls == [("definitions.list", {"limit": 5})]

    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "definitions", "list", "--all"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert [row["name"] for row in payload] == ["investigation_workflow", "second"]
    assert workflows.calls[-1] == ("definitions.list_all", {})


def test_workflow_definitions_get_by_id_and_name(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "definitions", "get", "wf-1"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["name"] == "investigation_workflow"
    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "workflow", "definitions", "get", "investigation_workflow", "--by-name"],
    )
    assert result.exit_code == 0, result.output
    assert workflows.calls[-1] == ("definitions.get_by_name", {"name": "investigation_workflow"})


def test_workflow_definitions_get_missing_exits_4(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "definitions", "get", "nope"])
    assert result.exit_code == 4, result.output


def test_workflow_definitions_revisions(cli_runner, sasvi_app, monkeypatch, configured_env):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "definitions", "revisions", "investigation_workflow"]
    )
    assert result.exit_code == 0, result.output
    assert [row["workflow_version"] for row in json.loads(result.stdout)["data"]] == [3, 2]
    assert workflows.calls == [
        ("definitions.revisions", {"name": "investigation_workflow", "limit": 20})
    ]


# --- processes ---------------------------------------------------------------


def test_workflow_processes_list_views(cli_runner, sasvi_app, monkeypatch, configured_env):
    workflows = _install(monkeypatch)
    assert cli_runner.invoke(sasvi_app, ["workflow", "processes", "list"]).exit_code == 0
    for view in ("all", "completed"):
        result = cli_runner.invoke(sasvi_app, ["workflow", "processes", "list", "--view", view])
        assert result.exit_code == 0, result.output
    assert [call[1]["filter"] for call in workflows.calls] == ["active", "all", "completed"]

    # `--all` means "every page" elsewhere in the CLI, so it is not a view here.
    result = cli_runner.invoke(sasvi_app, ["workflow", "processes", "list", "--all"])
    assert result.exit_code == 2, result.output
    result = cli_runner.invoke(sasvi_app, ["workflow", "processes", "list", "--view", "bogus"])
    assert result.exit_code == 2, result.output


def test_workflow_processes_get(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "processes", "get", "proc-1"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["id"] == "proc-1"
    assert cli_runner.invoke(sasvi_app, ["workflow", "processes", "get", "missing"]).exit_code == 4


def test_workflow_processes_get_missing_hint_is_a_valid_command(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    # The not-found hint named the removed `--all` flag, so following it exited 2.
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["workflow", "processes", "get", "missing"])
    assert result.exit_code == 4
    match = re.search(r"`sasvi ([^`]+)`", result.output)
    assert match is not None, result.output
    hinted = cli_runner.invoke(sasvi_app, shlex.split(match.group(1)))
    assert hinted.exit_code == 0, hinted.output


def test_workflow_processes_start_parses_document_and_vars(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "workflow",
            "processes",
            "start",
            "--name",
            "investigation_workflow",
            "--document",
            "investigation/doc-1",
            "--var",
            "priority=high",
            "--var",
            "note=a=b",
        ],
    )
    assert result.exit_code == 0, result.output
    assert workflows.calls == [
        (
            "start",
            {
                "workflow_name": "investigation_workflow",
                "definition_id": None,
                "document_ref": ("investigation", "doc-1"),
                "variables": {"priority": "high", "note": "a=b"},
            },
        )
    ]
    assert json.loads(result.stdout)["data"]["id"] == "proc-9"


def test_workflow_processes_start_by_id_without_vars(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "workflow", "processes", "start", "--id", "wf-1", "--document", "case/c-1"],
    )
    assert result.exit_code == 0, result.output
    assert workflows.calls[0][1]["definition_id"] == "wf-1"
    assert workflows.calls[0][1]["variables"] is None


def test_workflow_processes_start_usage_errors(cli_runner, sasvi_app, monkeypatch, configured_env):
    workflows = _install(monkeypatch)
    base = ["--json", "workflow", "processes", "start"]
    assert cli_runner.invoke(sasvi_app, [*base, "--document", "a/b"]).exit_code == 2
    assert (
        cli_runner.invoke(
            sasvi_app, [*base, "--name", "x", "--id", "y", "--document", "a/b"]
        ).exit_code
        == 2
    )
    assert (
        cli_runner.invoke(sasvi_app, [*base, "--name", "x", "--document", "nodash"]).exit_code == 2
    )
    assert (
        cli_runner.invoke(
            sasvi_app, [*base, "--name", "x", "--document", "a/b", "--var", "novalue"]
        ).exit_code
        == 2
    )
    assert workflows.calls == []


def test_workflow_processes_cancel_requires_yes_in_json_mode(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "processes", "cancel", "proc-1"])
    assert result.exit_code == 2, result.output
    assert workflows.calls == []


def test_workflow_tasks_release_admin_requires_yes_in_json_mode(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "tasks", "release", "t-1", "--admin"]
    )
    # A forced administrator release drops another user's claim, so it confirms.
    assert result.exit_code == 2, result.output
    assert "--yes" in result.output
    assert workflows.calls == []


def test_workflow_processes_success_messages_use_past_tense(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    _install(monkeypatch)
    for action, word in (("suspend", "Suspended"), ("resume", "Resumed"), ("cancel", "Cancelled")):
        args = ["workflow", "processes", action, "p-1"]
        if action != "resume":
            args.append("--yes")
        result = cli_runner.invoke(sasvi_app, args)
        assert result.exit_code == 0, result.output
        assert f"{word} 1 workflow process(es)." in result.output
        assert "Suspendd" not in result.output and "Canceld" not in result.output


def test_workflow_processes_single_and_many(cli_runner, sasvi_app, monkeypatch, configured_env):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "processes", "cancel", "proc-1", "--yes"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"] == {
        "status": "ok",
        "action": "cancel",
        "ids": ["proc-1"],
    }
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "processes", "suspend", "p-1", "p-2", "--yes"]
    )
    assert result.exit_code == 0, result.output
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "processes", "resume", "p-1", "p-2"]
    )
    assert result.exit_code == 0, result.output
    assert workflows.calls == [
        ("cancel", {"instance_id": "proc-1"}),
        ("suspend_many", {"instance_ids": ["p-1", "p-2"]}),
        ("resume_many", {"instance_ids": ["p-1", "p-2"]}),
    ]


# --- tasks -------------------------------------------------------------------


def test_workflow_tasks_list(cli_runner, sasvi_app, monkeypatch, configured_env):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "tasks", "list", "--include-unworkable"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"][0]["id"] == "task-1"
    assert workflows.calls == [("tasks.list", {"limit": 20, "include_only_workable_tasks": False})]
    # `--all` means "every page" elsewhere in the CLI, so it is not a filter here.
    assert cli_runner.invoke(sasvi_app, ["workflow", "tasks", "list", "--all"]).exit_code == 2


def test_workflow_tasks_claim_and_release(cli_runner, sasvi_app, monkeypatch, configured_env):
    workflows = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "tasks", "claim", "task-1", "--assignee", "alice"]
    )
    assert result.exit_code == 0, result.output
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "tasks", "claim", "t-1", "t-2", "--assignee", "alice"]
    )
    assert result.exit_code == 0, result.output
    result = cli_runner.invoke(
        sasvi_app, ["--json", "workflow", "tasks", "release", "t-1", "t-2", "--admin", "--yes"]
    )
    assert result.exit_code == 0, result.output
    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "tasks", "release", "task-1"])
    assert result.exit_code == 0, result.output
    assert workflows.calls == [
        ("tasks.get", {"task_id": "task-1"}),
        ("task.claim", {"id": "task-1", "assignee": "alice"}),
        ("tasks.claim_many", {"task_ids": ["t-1", "t-2"], "assignee": "alice"}),
        ("tasks.release_many", {"task_ids": ["t-1", "t-2"], "administrator": True}),
        ("tasks.get", {"task_id": "task-1"}),
        ("task.release", {"id": "task-1", "administrator": False}),
    ]
    assert (
        cli_runner.invoke(
            sasvi_app, ["--json", "workflow", "tasks", "claim", "missing", "--assignee", "alice"]
        ).exit_code
        == 4
    )


@pytest.mark.parametrize(
    "command",
    [
        ["workflow", "definitions", "list"],
        ["workflow", "definitions", "revisions", "triage"],
        ["workflow", "processes", "list"],
        ["workflow", "tasks", "list"],
    ],
    ids=["definitions", "revisions", "processes", "tasks"],
)
def test_a_non_positive_limit_is_refused_before_any_request(
    cli_runner, sasvi_app, monkeypatch, configured_env, command
):
    """`--limit 0` and a negative limit were sent to the server."""
    workflows = _install(monkeypatch)

    for value in ("0", "-1"):
        result = cli_runner.invoke(sasvi_app, [*command, "--limit", value])
        assert result.exit_code == 2, (value, result.output)
    assert workflows.calls == []


def test_workflow_processes_list_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "workflow", "processes", "list"])
    assert result.exit_code == 0, result.output
    document = json.loads(result.stdout)
    assert document["schema"] == "sasvi.workflow.processes.list/1"
    assert isinstance(document["data"], list)

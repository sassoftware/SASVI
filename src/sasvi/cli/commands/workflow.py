# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi workflow` commands for inspecting and controlling definitions, processes and tasks.

Wraps :class:`sasvi.workflows.WorkflowsService` (``client.workflows``):

- ``definitions`` reads workflow definitions and their revisions
  (:class:`sasvi.workflows.WorkflowDefinitionsService`).
- ``processes`` lists, starts, suspends, resumes and cancels process instances.
- ``tasks`` lists, claims and releases workflow tasks.

Mutations that stop or pause work (``cancel``, ``suspend``) and forced
administrator releases (``tasks release --admin``) confirm before running;
pass ``--yes`` in scripts.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum

import typer

from sasvi.workflows import WorkflowListFilter

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary, parse_type_id_ref, usage_error
from ..output import Column, confirm_or_abort, render_dict, render_records, success

app = typer.Typer(
    no_args_is_help=True,
    help="Inspect and control workflow definitions, processes, and tasks.",
)
definitions_app = typer.Typer(no_args_is_help=True, help="Workflow definitions and revisions.")
processes_app = typer.Typer(no_args_is_help=True, help="Workflow process instances.")
tasks_app = typer.Typer(no_args_is_help=True, help="Workflow tasks.")
app.add_typer(definitions_app, name="definitions")
app.add_typer(processes_app, name="processes")
app.add_typer(tasks_app, name="tasks")


# One meaning per flag name across the CLI: `--all` fetches every page, so the
# process view and the task filter carry their own names (`--view`,
# `--include-unworkable`) and `definitions get` looks up by `--by-name`.
class ProcessView(StrEnum):
    """Which workflow processes ``processes list`` shows."""

    ACTIVE = "active"
    ALL = "all"
    COMPLETED = "completed"


# --- definitions -------------------------------------------------------------


@definitions_app.command("list")
def definitions_list_cmd(
    ctx: typer.Context,
    # `--limit 0` and a negative limit went to the server; the
    # sibling commands refuse them before any request.
    limit: int = typer.Option(20, "--limit", help="Page size (ignored with --all).", min=1),
    all_: bool = typer.Option(False, "--all", help="Fetch every definition, paging as needed."),
) -> None:
    """List workflow definitions."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_definitions_list_impl, lambda: cli_ctx)(cli_ctx, limit=limit, all_=all_)


@definitions_app.command("get")
def definitions_get_cmd(
    ctx: typer.Context,
    identifier: str = typer.Argument(..., help="Definition id, or its name with --by-name."),
    by_name: bool = typer.Option(False, "--by-name", help="Look the definition up by name."),
) -> None:
    """Show one workflow definition."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_definitions_get_impl, lambda: cli_ctx)(
        cli_ctx, identifier=identifier, by_name=by_name
    )


@definitions_app.command("revisions")
def definitions_revisions_cmd(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="Definition name whose revisions to list."),
    limit: int = typer.Option(20, "--limit", help="Page size.", min=1),
) -> None:
    """List the revisions (versions) of a workflow definition."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_definitions_revisions_impl, lambda: cli_ctx)(
        cli_ctx, name=name, limit=limit
    )


# --- processes ---------------------------------------------------------------


@processes_app.command("list")
def processes_list_cmd(
    ctx: typer.Context,
    view: ProcessView = typer.Option(ProcessView.ACTIVE, "--view", help="Which processes to list."),
    limit: int = typer.Option(20, "--limit", help="Page size.", min=1),
) -> None:
    """List workflow processes (active by default)."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_processes_list_impl, lambda: cli_ctx)(
        cli_ctx, view=view.value, limit=limit
    )


@processes_app.command("get")
def processes_get_cmd(
    ctx: typer.Context,
    instance_id: str = typer.Argument(..., help="Process instance id."),
) -> None:
    """Show one workflow process."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_processes_get_impl, lambda: cli_ctx)(cli_ctx, instance_id=instance_id)


@processes_app.command("start")
def processes_start_cmd(
    ctx: typer.Context,
    name: str | None = typer.Option(None, "--name", help="Workflow definition name."),
    definition_id: str | None = typer.Option(None, "--id", help="Workflow definition id."),
    document: str = typer.Option(..., "--document", help="Target document as TYPE/ID."),
    var: list[str] | None = typer.Option(
        None, "--var", help="Process variable as KEY=VALUE; repeatable."
    ),
) -> None:
    """Start a workflow process for a document."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_processes_start_impl, lambda: cli_ctx)(
        cli_ctx, name=name, definition_id=definition_id, document=document, variables=var or []
    )


@processes_app.command("suspend")
def processes_suspend_cmd(
    ctx: typer.Context,
    instance_ids: list[str] = typer.Argument(..., help="Process instance ids."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
) -> None:
    """Suspend one or more workflow processes."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_processes_action_impl, lambda: cli_ctx)(
        cli_ctx, action="suspend", instance_ids=instance_ids, yes=yes
    )


@processes_app.command("resume")
def processes_resume_cmd(
    ctx: typer.Context,
    instance_ids: list[str] = typer.Argument(..., help="Process instance ids."),
) -> None:
    """Resume one or more suspended workflow processes."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_processes_action_impl, lambda: cli_ctx)(
        cli_ctx, action="resume", instance_ids=instance_ids, yes=True
    )


@processes_app.command("cancel")
def processes_cancel_cmd(
    ctx: typer.Context,
    instance_ids: list[str] = typer.Argument(..., help="Process instance ids."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
) -> None:
    """Cancel one or more workflow processes."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_processes_action_impl, lambda: cli_ctx)(
        cli_ctx, action="cancel", instance_ids=instance_ids, yes=yes
    )


# --- tasks -------------------------------------------------------------------


@tasks_app.command("list")
def tasks_list_cmd(
    ctx: typer.Context,
    limit: int = typer.Option(20, "--limit", help="Page size.", min=1),
    include_unworkable: bool = typer.Option(
        False, "--include-unworkable", help="Include tasks the current user cannot work on."
    ),
) -> None:
    """List workflow tasks (workable by the current user by default)."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_tasks_list_impl, lambda: cli_ctx)(
        cli_ctx, limit=limit, include_unworkable=include_unworkable
    )


@tasks_app.command("claim")
def tasks_claim_cmd(
    ctx: typer.Context,
    task_ids: list[str] = typer.Argument(..., help="Task ids."),
    assignee: str = typer.Option(..., "--assignee", help="User id to claim the tasks for."),
) -> None:
    """Claim one or more tasks for a user."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_tasks_claim_impl, lambda: cli_ctx)(
        cli_ctx, task_ids=task_ids, assignee=assignee
    )


@tasks_app.command("release")
def tasks_release_cmd(
    ctx: typer.Context,
    task_ids: list[str] = typer.Argument(..., help="Task ids."),
    admin: bool = typer.Option(
        False, "--admin", help="Release as workflow administrator (any claimant)."
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y", help="Skip the confirmation prompt for --admin releases."
    ),
) -> None:
    """Release one or more claimed tasks."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_tasks_release_impl, lambda: cli_ctx)(
        cli_ctx, task_ids=task_ids, admin=admin, yes=yes
    )


# --- implementations ---------------------------------------------------------


def _not_found(message: str, hint: str) -> CLIAbort:
    return CLIAbort(message, exit_code=4, hint=hint)


_REFUSAL = "This command changes running workflow processes or other users' tasks."


_DEFINITION_COLUMNS = (
    Column("ID", "id"),
    Column("NAME", "name"),
    Column("LABEL", "label"),
    Column("ENTITY", "entity_name"),
    Column("VERSION", "workflow_version"),
    Column("ENABLED", "enabled"),
)
_REVISION_COLUMNS = (
    Column("ID", "id"),
    Column("WORKFLOW VERSION", "workflow_version"),
    Column("ENABLED", "enabled"),
    Column("UPDATED AT", "updated_at"),
    Column("UPDATED BY", "updated_by"),
)
_PROCESS_COLUMNS = (
    Column("ID", "id"),
    Column("WORKFLOW", "workflow_name"),
    Column("ENTITY", "entity_name"),
    Column("DOCUMENT", "entity_instance_id"),
    Column("STATE", "state"),
    Column("SUSPENDED", "is_suspended"),
    Column("STARTED AT", "started_at"),
)
_TASK_COLUMNS = (
    Column("ID", "id"),
    Column("NAME", "name"),
    Column("ASSIGNEE", "assignee"),
    Column("WORKFLOW", "workflow_name"),
    Column("DOCUMENT", "entity_instance_id"),
)


def _definitions_list_impl(ctx: CLIContext, *, limit: int, all_: bool) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        definitions = client.workflows.definitions
        records = definitions.list_all() if all_ else definitions.list(limit=limit)
    render_records(records, _DEFINITION_COLUMNS, ctx, empty_message="(no workflow definitions)")


def _definitions_get_impl(ctx: CLIContext, *, identifier: str, by_name: bool) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        definitions = client.workflows.definitions
        definition = (
            definitions.get_by_name(name=identifier)
            if by_name
            else definitions.get(definition_id=identifier)
        )
    if definition is None:
        raise _not_found(
            f"Workflow definition {identifier!r} was not found.",
            hint="Run `sasvi workflow definitions list` to see the available definitions.",
        )
    render_dict(definition.to_dict(), ctx, title=f"workflow-definition/{identifier}")


def _definitions_revisions_impl(ctx: CLIContext, *, name: str, limit: int) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        records = client.workflows.definitions.revisions(name=name, limit=limit)
    render_records(records, _REVISION_COLUMNS, ctx, empty_message=f"(no revisions of {name!r})")


def _processes_list_impl(ctx: CLIContext, *, view: WorkflowListFilter, limit: int) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        records = client.workflows.list(filter=view, limit=limit)
    render_records(records, _PROCESS_COLUMNS, ctx, empty_message=f"(no {view} processes)")


def _processes_get_impl(ctx: CLIContext, *, instance_id: str) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        instance = client.workflows.get(instance_id=instance_id)
    if instance is None:
        raise _not_found(
            f"Workflow process {instance_id!r} was not found.",
            # The hint named the removed `--all` view flag, a usage error (exit 2).
            hint="Run `sasvi workflow processes list --view all` to see process ids.",
        )
    render_dict(instance.to_dict(), ctx, title=f"workflow-process/{instance_id}")


def _parse_variables(values: Sequence[str]) -> dict[str, str]:
    variables: dict[str, str] = {}
    for raw in values:
        key, separator, value = raw.partition("=")
        if not separator or not key.strip():
            raise usage_error(f"--var {raw!r} must be KEY=VALUE.")
        variables[key.strip()] = value
    return variables


def _processes_start_impl(
    ctx: CLIContext,
    *,
    name: str | None,
    definition_id: str | None,
    document: str,
    variables: Sequence[str],
) -> None:
    if (name is None) == (definition_id is None):
        raise usage_error("Pass exactly one of --name or --id.")
    document_ref = parse_type_id_ref(document, option="--document")
    parsed_variables = _parse_variables(variables)
    with client_mod.build_client(ctx=ctx) as client:
        instance = client.workflows.start(
            workflow_name=name,
            definition_id=definition_id,
            document_ref=document_ref,
            variables=parsed_variables or None,
        )
    render_dict(instance.to_dict(), ctx, title="workflow-process")
    success(f"Started workflow process {instance.id}.", ctx)


_PAST_TENSE = {"suspend": "Suspended", "resume": "Resumed", "cancel": "Cancelled"}


def _processes_action_impl(
    ctx: CLIContext, *, action: str, instance_ids: Sequence[str], yes: bool
) -> None:
    ids = [value for value in instance_ids if value.strip()]
    if not ids:
        raise usage_error("Pass at least one process instance id.")
    if action != "resume":
        confirm_or_abort(
            ctx,
            summary=f"{action.capitalize()} {len(ids)} workflow process(es) ({', '.join(ids)})?",
            yes=yes,
            refusal=_REFUSAL,
        )
    with client_mod.build_client(ctx=ctx) as client:
        workflows = client.workflows
        if len(ids) == 1:
            getattr(workflows, action)(instance_id=ids[0])
        else:
            getattr(workflows, f"{action}_many")(instance_ids=ids)
    if ctx.is_json:
        render_dict({"status": "ok", "action": action, "ids": ids}, ctx)
    success(f"{_PAST_TENSE[action]} {len(ids)} workflow process(es).", ctx)


def _tasks_list_impl(ctx: CLIContext, *, limit: int, include_unworkable: bool) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        records = client.workflows.tasks.list(
            limit=limit, include_only_workable_tasks=not include_unworkable
        )
    render_records(records, _TASK_COLUMNS, ctx, empty_message="(no workflow tasks)")


def _tasks_claim_impl(ctx: CLIContext, *, task_ids: Sequence[str], assignee: str) -> None:
    ids = [value for value in task_ids if value.strip()]
    if not ids:
        raise usage_error("Pass at least one task id.")
    if not assignee.strip():
        raise usage_error("--assignee must not be empty.")
    with client_mod.build_client(ctx=ctx) as client:
        tasks = client.workflows.tasks
        if len(ids) == 1:
            task = tasks.get(task_id=ids[0])
            if task is None:
                raise _not_found(f"Workflow task {ids[0]!r} was not found.", hint="Check the id.")
            task.claim(assignee=assignee)
        else:
            tasks.claim_many(task_ids=ids, assignee=assignee)
    if ctx.is_json:
        render_dict({"status": "ok", "action": "claim", "ids": ids, "assignee": assignee}, ctx)
    success(f"Claimed {len(ids)} task(s) for {assignee}.", ctx)


def _tasks_release_impl(
    ctx: CLIContext, *, task_ids: Sequence[str], admin: bool, yes: bool = False
) -> None:
    ids = [value for value in task_ids if value.strip()]
    if not ids:
        raise usage_error("Pass at least one task id.")
    if admin:
        # An administrator release drops another user's claim and any work
        # they had in progress, so it confirms like cancel/suspend do.
        confirm_or_abort(
            ctx,
            summary=(
                f"Force-release {len(ids)} task(s) ({', '.join(ids)}) as workflow "
                "administrator, whoever holds the claim?"
            ),
            yes=yes,
            refusal=_REFUSAL,
        )
    with client_mod.build_client(ctx=ctx) as client:
        tasks = client.workflows.tasks
        if len(ids) == 1:
            task = tasks.get(task_id=ids[0])
            if task is None:
                raise _not_found(f"Workflow task {ids[0]!r} was not found.", hint="Check the id.")
            task.release(administrator=admin)
        else:
            tasks.release_many(task_ids=ids, administrator=admin)
    if ctx.is_json:
        render_dict({"status": "ok", "action": "release", "ids": ids, "administrator": admin}, ctx)
    success(f"Released {len(ids)} task(s).", ctx)

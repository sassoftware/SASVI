# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi alert` commands for reading alerts, their audit trail, versions, scorecards and events.

Wraps :class:`sasvi.alerts.AlertsService` (``client.alerts``): ``list`` and
``get`` read alerts, ``history`` and ``versions`` read the alert-service audit
trail (``alert.audit``), ``scorecard`` explains the score, and ``events`` lists
alerting events. Everything here is read-only; dispositions and other
mutations stay in the Python SDK.
"""

from __future__ import annotations

from collections.abc import Sequence

import typer

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary, parse_type_id_ref
from ..output import Column, render_dict, render_records

app = typer.Typer(
    no_args_is_help=True,
    help="Inspect alerts, their history, versions, scorecards, and alerting events.",
)


@app.command("list")
def list_cmd(
    ctx: typer.Context,
    # `--limit 0` and a negative limit went to the server; the
    # sibling commands refuse them before any request.
    limit: int = typer.Option(10, "--limit", help="Page size.", min=1),
    queue: str | None = typer.Option(None, "--queue", help="Only alerts in this queue id."),
    status: str | None = typer.Option(None, "--status", help="Only alerts with this status id."),
    min_score: int | None = typer.Option(None, "--min-score", help="Minimum score."),
    max_score: int | None = typer.Option(None, "--max-score", help="Maximum score."),
    assigned_to: str | None = typer.Option(
        None, "--assigned-to", help="Only alerts assigned to this user id."
    ),
) -> None:
    """List alerts, newest first."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_list_impl, lambda: cli_ctx)(
        cli_ctx,
        limit=limit,
        queue=queue,
        status=status,
        min_score=min_score,
        max_score=max_score,
        assigned_to=assigned_to,
    )


@app.command("get")
def get_cmd(
    ctx: typer.Context,
    alert_id: str = typer.Argument(..., help="Alert id."),
) -> None:
    """Show one alert."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_get_impl, lambda: cli_ctx)(cli_ctx, alert_id=alert_id)


@app.command("history")
def history_cmd(
    ctx: typer.Context,
    alert_id: str = typer.Argument(..., help="Alert id."),
    limit: int = typer.Option(10, "--limit", help="Page size (ignored with --all).", min=1),
    action_type: str | None = typer.Option(
        None, "--type", help="Only actions of this type (see `sasvi alert history --types`)."
    ),
    all_: bool = typer.Option(False, "--all", help="Fetch every action, paging as needed."),
    types: bool = typer.Option(
        False, "--types", help="List the action types available for this alert instead."
    ),
) -> None:
    """Show the alert-service audit trail of an alert."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_history_impl, lambda: cli_ctx)(
        cli_ctx, alert_id=alert_id, limit=limit, action_type=action_type, all_=all_, types=types
    )


@app.command("versions")
def versions_cmd(
    ctx: typer.Context,
    alert_id: str = typer.Argument(..., help="Alert id."),
) -> None:
    """List the versions of an alert."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_versions_impl, lambda: cli_ctx)(cli_ctx, alert_id=alert_id)


@app.command("scorecard")
def scorecard_cmd(
    ctx: typer.Context,
    alert_id: str = typer.Argument(..., help="Alert id."),
    labels: bool = typer.Option(False, "--labels", help="Include scenario-fired-event labels."),
) -> None:
    """Show why an alert scored the way it did."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_scorecard_impl, lambda: cli_ctx)(
        cli_ctx, alert_id=alert_id, labels=labels
    )


@app.command("events")
def events_cmd(
    ctx: typer.Context,
    alert: str | None = typer.Option(None, "--alert", help="Only events of this alert id."),
    entity: str | None = typer.Option(
        None, "--entity", help="Only events for this actionable entity as TYPE/ID."
    ),
    limit: int = typer.Option(10, "--limit", help="Page size.", min=1),
    deep: bool = typer.Option(False, "--deep", help="Include scenario-fired events."),
) -> None:
    """List alerting events."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_events_impl, lambda: cli_ctx)(
        cli_ctx, alert=alert, entity=entity, limit=limit, deep=deep
    )


# --- implementations ---------------------------------------------------------


def _not_found(alert_id: str) -> CLIAbort:
    return CLIAbort(
        f"Alert {alert_id!r} was not found.",
        exit_code=4,
        hint="Run `sasvi alert list` to see alert ids.",
    )


_ALERT_COLUMNS = (
    Column("ID", "document_id"),
    Column("STATUS", "alert_status_id"),
    Column("SCORE", "current_score"),
    Column("QUEUE", "queue_id"),
    Column("ASSIGNED", "assigned_user_id"),
    Column("DISPOSITION", "alert_disposition_id"),
)
_HISTORY_COLUMNS = (
    Column("SK", "action_sk"),
    Column("TYPE", "action_type"),
    Column("ACTION", "action"),
    Column("USER", "created_by"),
    Column("CREATED AT", "created_at"),
    Column("VERSION", "object_version"),
)
_ACTION_TYPE_COLUMNS = (Column("NAME", "name"), Column("LABEL", "label"))
_VERSION_COLUMNS = (
    Column("VERSION", "version"),
    Column("STATUS", "status_id"),
    Column("SCORE", "score"),
    Column("DISPOSITION", "disposition_id"),
    Column("RESOLUTION", "resolution_code"),
    Column("CREATED AT", "created_at"),
)
_EVENT_COLUMNS = (
    Column("ID", "id"),
    Column("ALERT", "alert_id"),
    Column("ENTITY", "actionable_entity_type"),
    Column("ENTITY ID", "actionable_entity_id"),
    Column("LABEL", "actionable_entity_label"),
    Column("SCORE", "score"),
    Column("ORIGIN", "alert_origin_code"),
)


def _list_impl(
    ctx: CLIContext,
    *,
    limit: int,
    queue: str | None,
    status: str | None,
    min_score: int | None,
    max_score: int | None,
    assigned_to: str | None,
) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        alerts = client.alerts.list(
            limit=limit,
            queue_id=queue,
            status_id=status,
            min_score=min_score,
            max_score=max_score,
            assigned_user_id=assigned_to,
        )
        # Snapshot while the client is open: an Alert resolves attributes
        # lazily against the tenant, and the renderer runs after the client
        # is closed.
        rows = [alert.to_dict() for alert in alerts]
    render_records(rows, _ALERT_COLUMNS, ctx, empty_message="(no alerts)")


def _get_impl(ctx: CLIContext, *, alert_id: str) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        alert = client.alerts.get(alert_id=alert_id)
        if alert is None:
            raise _not_found(alert_id)
        payload = alert.to_dict()
    render_dict(payload, ctx, title=f"alert/{alert_id}")


def _history_impl(
    ctx: CLIContext,
    *,
    alert_id: str,
    limit: int,
    action_type: str | None,
    all_: bool,
    types: bool,
) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        alert = client.alerts.get(alert_id=alert_id)
        if alert is None:
            raise _not_found(alert_id)
        records: Sequence[object]
        columns: Sequence[Column]
        if types:
            records = alert.audit.action_types()
            columns = _ACTION_TYPE_COLUMNS
        elif all_:
            records = alert.audit.actions_all(action_type=action_type)
            columns = _HISTORY_COLUMNS
        else:
            records = alert.audit.actions(limit=limit, action_type=action_type)
            columns = _HISTORY_COLUMNS
    render_records(records, columns, ctx, empty_message="(no history)")


def _versions_impl(ctx: CLIContext, *, alert_id: str) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        alert = client.alerts.get(alert_id=alert_id)
        if alert is None:
            raise _not_found(alert_id)
        records = alert.audit.versions()
    render_records(records, _VERSION_COLUMNS, ctx, empty_message="(no versions)")


def _scorecard_impl(ctx: CLIContext, *, alert_id: str, labels: bool) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        alert = client.alerts.get(alert_id=alert_id)
        if alert is None:
            raise _not_found(alert_id)
        payload = alert.scorecard(include_labels=labels).to_dict()
    render_dict(payload, ctx, title=f"alert/{alert_id}/scorecard")


def _events_impl(
    ctx: CLIContext, *, alert: str | None, entity: str | None, limit: int, deep: bool
) -> None:
    entity_type: str | None = None
    entity_id: str | None = None
    if entity is not None:
        entity_type, entity_id = parse_type_id_ref(entity, option="--entity")
    with client_mod.build_client(ctx=ctx) as client:
        events = client.alerts.events.list(
            limit=limit,
            alert_id=alert,
            actionable_entity_type=entity_type,
            actionable_entity_id=entity_id,
            deep=deep,
        )
    render_records(events, _EVENT_COLUMNS, ctx, empty_message="(no alerting events)")

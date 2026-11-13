# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi index` commands for search indexing jobs and SAND index management.

Wraps :class:`sasvi.admin.IndexingService` (``client.admin.indexing``):

- ``start`` submits a ``SEARCH_INDEX_LOADER`` job through the documented
  ``POST /svi-datahub/admin/asyncJobs`` (full, incremental, or scoped).
- ``ensure``, ``make-searchable``, ``refresh-config``, ``name`` and ``version``
  drive the SAND index lifecycle.

Job status and cancel have no published endpoint, so no command polls a job;
watch progress on the Visual Investigator admin Jobs page.
"""

from __future__ import annotations

from datetime import datetime

import typer

from sasvi.admin import IndexingRequest
from sasvi.errors import AdminOperationError

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, check_timeout, install_error_boundary, usage_error
from ..output import Column, confirm_or_abort, render_dict, render_records, success

app = typer.Typer(
    no_args_is_help=True,
    help="Start search indexing jobs and manage SAND indices.",
)


@app.command("start")
def start_cmd(
    ctx: typer.Context,
    full: bool = typer.Option(False, "--full", help="Re-index every type."),
    since: str | None = typer.Option(
        None,
        "--since",
        help="Index changes made since this ISO 8601 timestamp (with a UTC offset, e.g. "
        "2026-09-01T00:00:00+00:00).",
    ),
    entity: list[str] | None = typer.Option(
        None, "--entity", help="Entity type name to index; repeatable."
    ),
    relationship: list[str] | None = typer.Option(
        None,
        "--relationship",
        help="Relationship to index as NAME:FROM_ENTITY; repeatable.",
    ),
    transaction: list[str] | None = typer.Option(
        None, "--transaction", help="Transaction type name to index; repeatable."
    ),
    no_associated: bool = typer.Option(
        False,
        "--no-associated",
        help="Index only the listed objects, not the objects associated with them.",
    ),
    name: str | None = typer.Option(None, "--name", help="Job name shown on the Jobs page."),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Print the request the SDK would send without calling the API.",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip the confirmation prompt (required for non-interactive runs).",
    ),
) -> None:
    """Start an indexing job (full, incremental with --since, or scoped to named types).

    The job runs on the server; its status is not exposed through a documented
    endpoint, so check the Visual Investigator admin Jobs page for progress.
    """
    cli_ctx = cli_context(ctx)
    install_error_boundary(_start_impl, lambda: cli_ctx)(
        cli_ctx,
        full=full,
        since=since,
        entities=entity or [],
        relationships=relationship or [],
        transactions=transaction or [],
        no_associated=no_associated,
        name=name,
        dry_run=dry_run,
        yes=yes,
    )


@app.command("ensure")
def ensure_cmd(
    ctx: typer.Context,
    unsearchable: bool = typer.Option(
        False,
        "--unsearchable",
        help="Create a new, not-yet-searchable index generation (first step of a re-index).",
    ),
    type_name: str | None = typer.Option(
        None, "--type", help="Only ensure the index for this type."
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y", help="Skip the confirmation prompt for --unsearchable."
    ),
) -> None:
    """Ensure SAND indices exist (idempotent unless --unsearchable creates a new generation)."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_ensure_impl, lambda: cli_ctx)(
        cli_ctx, unsearchable=unsearchable, type_name=type_name, yes=yes
    )


@app.command("make-searchable")
def make_searchable_cmd(
    ctx: typer.Context,
    type_name: str | None = typer.Option(None, "--type", help="Only swap this type's index."),
    timeout: float | None = typer.Option(
        None, "--timeout", help="Seconds to wait for the server (default 300)."
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip the confirmation prompt (required for non-interactive runs).",
    ),
) -> None:
    """Make newly loaded indices searchable and delete the older generations."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_make_searchable_impl, lambda: cli_ctx)(
        cli_ctx, type_name=type_name, timeout=timeout, yes=yes
    )


@app.command("refresh-config")
def refresh_config_cmd(
    ctx: typer.Context,
    type_name: str | None = typer.Option(None, "--type", help="Only refresh this type."),
    status_only: bool = typer.Option(
        False, "--status-only", help="Report whether a refresh is needed without doing it."
    ),
    wait: bool = typer.Option(False, "--wait", help="Wait for the refresh to complete."),
    timeout: float | None = typer.Option(
        None,
        "--timeout",
        help="Seconds to wait for the server (default 300; even a status check compares "
        "every type).",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip the confirmation prompt for a real refresh (not needed with --status-only).",
    ),
) -> None:
    """Refresh the SAND configuration cache, or report whether it needs refreshing.

    A real refresh changes the tenant's search configuration, so it prompts for
    confirmation unless ``--yes`` is passed; ``--status-only`` never prompts.
    """
    cli_ctx = cli_context(ctx)
    install_error_boundary(_refresh_config_impl, lambda: cli_ctx)(
        cli_ctx,
        type_name=type_name,
        status_only=status_only,
        wait=wait,
        timeout=timeout,
        yes=yes,
    )


@app.command("name")
def name_cmd(
    ctx: typer.Context,
    type_name: str = typer.Argument(
        ..., metavar="TYPE", help="Type whose current index name to show."
    ),
) -> None:
    """Show the current search index name for a type."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_name_impl, lambda: cli_ctx)(cli_ctx, type_name=type_name)


@app.command("version")
def version_cmd(ctx: typer.Context) -> None:
    """Show the index format version and whether an upgrade is required."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_version_impl, lambda: cli_ctx)(cli_ctx)


# --- implementations ---------------------------------------------------------


_REFUSAL = "This command changes the tenant's search indices."


def _parse_since(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise usage_error(
            f"--since {value!r} is not an ISO 8601 timestamp.",
            hint="Use the form 2026-09-01T00:00:00+00:00.",
        ) from exc
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise usage_error(
            "--since must include a UTC offset.",
            hint="A naive timestamp would be read in the server's zone; "
            "use e.g. 2026-09-01T00:00:00+00:00.",
        )
    return parsed


def _parse_relationships(values: list[str]) -> list[tuple[str, str]]:
    targets: list[tuple[str, str]] = []
    for raw in values:
        name, separator, from_entity = raw.partition(":")
        if not separator or not name.strip() or not from_entity.strip():
            raise usage_error(
                f"--relationship {raw!r} must be NAME:FROM_ENTITY.",
                hint="Example: --relationship person_to_vehicle:person",
            )
        targets.append((name.strip(), from_entity.strip()))
    return targets


def _build_request(
    *,
    full: bool,
    since: str | None,
    entities: list[str],
    relationships: list[str],
    transactions: list[str],
    no_associated: bool,
    name: str | None,
) -> IndexingRequest:
    targets = _parse_relationships(relationships)
    has_targets = bool(entities or targets or transactions)
    extra = {} if name is None else {"name": name}
    try:
        if full:
            if since is not None or has_targets or no_associated:
                raise usage_error(
                    "--full cannot be combined with --since, --no-associated, or targets."
                )
            return IndexingRequest.full(**extra)
        if since is not None:
            return IndexingRequest.incremental(
                since=_parse_since(since),
                entities=entities,
                relationships=targets,
                transactions=transactions,
                index_associated_objects=not no_associated,
                **extra,
            )
        if has_targets:
            return IndexingRequest.scoped(
                entities=entities,
                relationships=targets,
                transactions=transactions,
                index_associated_objects=not no_associated,
                **extra,
            )
    except AdminOperationError as exc:
        raise usage_error(str(exc), hint=exc.remediation) from exc
    raise usage_error(
        "Nothing to index.",
        hint="Pass --full, --since, or at least one --entity/--relationship/--transaction.",
    )


def _start_impl(
    ctx: CLIContext,
    *,
    full: bool,
    since: str | None,
    entities: list[str],
    relationships: list[str],
    transactions: list[str],
    no_associated: bool,
    name: str | None,
    dry_run: bool,
    yes: bool,
) -> None:
    request = _build_request(
        full=full,
        since=since,
        entities=entities,
        relationships=relationships,
        transactions=transactions,
        no_associated=no_associated,
        name=name,
    )
    if dry_run:
        render_dict(
            {"status": "dry-run", "plan": request.to_dict(), "payload": request.to_payload()},
            ctx,
            title="index start",
        )
        return

    confirm_or_abort(
        ctx,
        summary=(
            f"Start a {request.mode} indexing job ({request.targets_count} targets) on the "
            "configured Viya tenant? Indexing runs on the server and cannot be cancelled "
            "through the SDK."
        ),
        yes=yes,
        refusal=_REFUSAL,
    )
    with client_mod.build_client(ctx=ctx) as client:
        job = client.admin.indexing.start(request=request)
    render_dict(job.to_dict(), ctx, title="index start")
    success(
        f"Started indexing job {job.id} ({job.status}). "
        "Watch progress on the Visual Investigator admin Jobs page.",
        ctx,
    )


_INDEX_COLUMNS = (
    Column("TYPE", "type_name"),
    Column("INDEX", "name"),
    Column("VERSION", "version"),
)


def _ensure_impl(ctx: CLIContext, *, unsearchable: bool, type_name: str | None, yes: bool) -> None:
    if unsearchable:
        scope = f"type {type_name!r}" if type_name else "every type"
        confirm_or_abort(
            ctx,
            summary=f"Create a new unsearchable index generation for {scope}?",
            yes=yes,
            refusal=_REFUSAL,
        )
    with client_mod.build_client(ctx=ctx) as client:
        indexing = client.admin.indexing
        if type_name is not None:
            index = indexing.ensure_index(type_name=type_name, searchable=not unsearchable)
            render_dict(index.to_dict(), ctx, title=f"index/{type_name}")
            return
        indices = indexing.ensure_indices(searchable=not unsearchable)
    render_records(indices, _INDEX_COLUMNS, ctx, empty_message="(no indices)")


def _make_searchable_impl(
    ctx: CLIContext, *, type_name: str | None, timeout: float | None, yes: bool
) -> None:
    check_timeout(timeout)
    scope = f"type {type_name!r}" if type_name else "every type"
    confirm_or_abort(
        ctx,
        summary=(
            f"Make the newest indices searchable for {scope} and delete the older "
            "generations? This cannot be undone."
        ),
        yes=yes,
        refusal=_REFUSAL,
    )
    with client_mod.build_client(ctx=ctx) as client:
        indexing = client.admin.indexing
        result = (
            indexing.make_searchable(type_name=type_name)
            if timeout is None
            else indexing.make_searchable(type_name=type_name, timeout=timeout)
        )
    render_dict(result.to_dict(), ctx, title="index make-searchable")
    success(f"Indices for {scope} are searchable.", ctx)


def _refresh_config_impl(
    ctx: CLIContext,
    *,
    type_name: str | None,
    status_only: bool,
    wait: bool,
    timeout: float | None,
    yes: bool,
) -> None:
    check_timeout(timeout)
    if not status_only:
        scope = f"type {type_name!r}" if type_name else "every type"
        confirm_or_abort(
            ctx,
            summary=f"Refresh the SAND search configuration for {scope} on the configured "
            "Viya tenant?",
            yes=yes,
            refusal=_REFUSAL,
        )
    kwargs: dict[str, object] = {"type_name": type_name, "status_only": status_only, "wait": wait}
    if timeout is not None:
        kwargs["timeout"] = timeout
    with client_mod.build_client(ctx=ctx) as client:
        result = client.admin.indexing.refresh_configuration(**kwargs)  # type: ignore[arg-type]
    render_dict(result.to_dict(), ctx, title="index refresh-config")


def _name_impl(ctx: CLIContext, *, type_name: str) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        index = client.admin.indexing.index_name(type_name=type_name)
    if index is None:
        raise CLIAbort(
            f"No search index for type {type_name!r}.",
            exit_code=4,
            hint="The type does not exist or is not indexed for search.",
        )
    render_dict(index.to_dict(), ctx, title=f"index/{type_name}")


def _version_impl(ctx: CLIContext) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        version = client.admin.indexing.format_version()
    render_dict(version.to_dict(), ctx, title="index version")

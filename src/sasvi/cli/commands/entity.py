# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Metadata discovery commands for `sasvi entity` and `sasvi relationship`.

Both groups wrap services exposed at ``client.admin``:
- ``client.admin.entity_types`` for entity list/show/fields.
- ``client.admin.relationship_types`` for relationship discovery.
"""

from __future__ import annotations

import logging
from typing import Any

import typer
from rich.text import Text

from sasvi.errors import SVIError

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary
from ..output import Column, render_dict, render_records, stderr, suggest_close_matches

logger = logging.getLogger("sasvi")

app = typer.Typer(no_args_is_help=True, help="Discover entity-type metadata.")
relationship_app = typer.Typer(no_args_is_help=True, help="Discover relationship-type metadata.")


@app.command("list")
def list_cmd(
    ctx: typer.Context,
    include_unauthorized: bool = typer.Option(
        False,
        "--include-unauthorized",
        help="Include entity types the current user cannot read.",
    ),
) -> None:
    """List entity types available in the tenant."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_list_entities, lambda: cli_ctx)(
        cli_ctx, exclude_unauthorized=not include_unauthorized
    )


@app.command("show")
def show_cmd(ctx: typer.Context, name: str = typer.Argument(..., help="Entity type name.")) -> None:
    """Show the full record for one entity type."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_show_entity, lambda: cli_ctx)(cli_ctx, name=name)


@app.command("fields")
def fields_cmd(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="Entity type name."),
    writable_only: bool = typer.Option(
        False,
        "--writable-only",
        help="Only return user-writable fields.",
    ),
) -> None:
    """List the fields of one entity type."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_fields_entity, lambda: cli_ctx)(
        cli_ctx, name=name, writable_only=writable_only
    )


@relationship_app.command("between")
def between_cmd(
    ctx: typer.Context,
    from_: str = typer.Argument(
        ..., metavar="FROM", help="Entity type the relationship starts from."
    ),
    to: str = typer.Argument(..., metavar="TO", help="Entity type the relationship points to."),
) -> None:
    """List relationship types that connect two entity types."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_between_impl, lambda: cli_ctx)(cli_ctx, from_=from_, to=to)


# --- implementations ---------------------------------------------------------


def _not_found(name: str, client: Any) -> CLIAbort:
    base_hint = "Run `sasvi entity list` to see available entity types."
    try:
        candidates = [
            str(record.name)
            for record in client.admin.entity_types.list(exclude_unauthorized=False)
            if getattr(record, "name", None)
        ]
    except Exception:  # noqa: BLE001 - suggestion is best-effort
        candidates = []
    suggestion = suggest_close_matches(name, candidates)
    hint = f"{suggestion}\n{base_hint}" if suggestion else base_hint
    return CLIAbort(
        f"Entity type {name!r} not found.",
        exit_code=4,
        hint=hint,
    )


def _local_entity_dict(record: Any) -> dict[str, Any]:
    """Return the part of ``EntityTypeRecord.to_dict()`` that needs no request."""
    return {
        "id": record.id,
        "name": record.name,
        "label": record.label,
        "description": record.description,
        "mode": record.mode,
        "data_store_name": record.data_store_name,
        "table_name": record.table_name,
        "version": record.version,
        "parent_name": record.parent_name,
        "system_reserved": record.system_reserved,
        "history_enabled": record.history_enabled,
        "indexed_for_search": record.indexed_for_search,
        "conditions": [condition.to_dict() for condition in record.conditions],
        "fields": [field.to_dict() for field in record.fields(writable_only=False)],
    }


def _list_entities(ctx: CLIContext, *, exclude_unauthorized: bool) -> None:
    columns = (
        Column("NAME", "name"),
        Column("LABEL", "label"),
        Column("DATA STORE", "data_store_name"),
    )
    with client_mod.build_client(ctx=ctx) as client:
        records = client.admin.entity_types.list(exclude_unauthorized=exclude_unauthorized)
        # `--json` called `to_dict()` on every record, and each call
        # fetched the entity-type list again and the type's search
        # configuration three times: 1 + 4N requests for a listing, and a SAND
        # 403 or 5xx failed a Data Hub listing that human mode rendered fine.
        # The listing is the local part of the record.
        rows = [_local_entity_dict(record) for record in records]
    render_records(rows, columns, ctx, empty_message="(no entity types)")


def _show_entity(ctx: CLIContext, *, name: str) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        record = client.admin.entity_types.get(name=name)
        if record is None:
            raise _not_found(name, client)
        payload = _local_entity_dict(record)
        # The search-derived part of the record comes from SAND admin
        # routes. A failure there discarded the record Data Hub had already
        # answered; it is reported in the payload and on stderr instead.
        try:
            payload["child_entity_type_names"] = record.child_entity_type_names
            payload["location_items"] = [item.to_dict() for item in record.location_items()]
            payload["time_items"] = [item.to_dict() for item in record.time_items()]
            payload["time_location_items"] = [
                item.to_dict() for item in record.time_location_items()
            ]
        except SVIError as exc:
            logger.warning("entity show %s: search metadata unavailable: %s", name, exc)
            payload["search_metadata_error"] = str(exc)
            if not ctx.is_json and not ctx.is_quiet:
                stderr().print(Text(f"warning: search metadata unavailable: {exc}", style="yellow"))
    render_dict(payload, ctx, title=f"entity/{name}")


def _fields_entity(ctx: CLIContext, *, name: str, writable_only: bool) -> None:
    columns = (
        Column("NAME", "name"),
        Column("LABEL", "label"),
        Column("TYPE", "data_type"),
        Column("REQUIRED", "required"),
        Column("WRITABLE", "writable"),
        Column("REF LIST", "constraining_list_name"),
    )
    with client_mod.build_client(ctx=ctx) as client:
        record = client.admin.entity_types.get(name=name)
        if record is None:
            raise _not_found(name, client)
        fields = record.fields(writable_only=writable_only)
        render_records(fields, columns, ctx, empty_message="(no fields)")


def _between_impl(ctx: CLIContext, *, from_: str, to: str) -> None:
    columns = (
        Column("QUALIFIED NAME", "qualified_name"),
        Column("LABEL", "label"),
        Column("FROM", "from_object_name"),
        Column("TO", "to_object_name"),
    )
    with client_mod.build_client(ctx=ctx) as client:
        records = client.admin.relationship_types.for_entity_type(
            entity_type_name=from_,
            other_entity_type_name=to,
        )
        render_records(
            records,
            columns,
            ctx,
            empty_message=f"(no relationship types between {from_!r} and {to!r})",
        )

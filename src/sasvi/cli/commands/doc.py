# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi doc` commands: read one document, and release a lock left on one."""

from __future__ import annotations

import logging

import typer
from rich.text import Text

from sasvi.errors import SVIError

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary
from ..output import confirm_or_abort, render_dict, stderr

logger = logging.getLogger("sasvi")

app = typer.Typer(no_args_is_help=True, help="Read documents and release stale locks.")


@app.command("get")
def get_cmd(
    ctx: typer.Context,
    type_name: str = typer.Argument(..., metavar="TYPE", help="Entity type name."),
    document_id: str = typer.Argument(..., metavar="ID", help="Document id."),
) -> None:
    """Fetch one document and print its compact snapshot."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_get_impl, lambda: cli_ctx)(
        cli_ctx, type_name=type_name, document_id=document_id
    )


def _get_impl(ctx: CLIContext, *, type_name: str, document_id: str) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        document = client.documents.get(entity_type_name=type_name, document_id=document_id)
        if document is None:
            raise CLIAbort(
                f"Document {document_id!r} of type {type_name!r} not found.",
                exit_code=4,
                # Without the `f` prefix the hint printed `{type_name}`.
                hint=(
                    f"Verify the document id with `sasvi search {type_name} <query>` "
                    f"or confirm the entity type with `sasvi entity show {type_name}`."
                ),
            )
        # to_dict() is now local-only, so the lock state this command has
        # always shown is fetched here, where the extra request is visible.
        payload = document.to_dict()
        # A failed lock probe (403, lock service down) discarded the
        # document that was already fetched and exited 5. The snapshot is
        # rendered with the lock state marked unknown instead.
        try:
            payload.update(document.checkout_state())
        except SVIError as exc:
            logger.warning("doc get %s/%s: lock state unavailable: %s", type_name, document_id, exc)
            payload["is_checked_out_by_me"] = None
            payload["checkout_status"] = "unknown"
            payload["checkout_error"] = str(exc)
            if not ctx.is_json and not ctx.is_quiet:
                stderr().print(Text(f"warning: lock state unavailable: {exc}", style="yellow"))
        render_dict(payload, ctx, title=f"{type_name}/{document_id}")


@app.command("unlock")
def unlock_cmd(
    ctx: typer.Context,
    type_name: str = typer.Argument(..., metavar="TYPE", help="Entity type name."),
    document_id: str = typer.Argument(..., metavar="ID", help="Document id."),
    force: bool = typer.Option(
        False,
        "--force",
        help="Send the release without first checking that you hold the lock.",
    ),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
) -> None:
    """Release a lock that an interrupted write left on a document."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_unlock_impl, lambda: cli_ctx)(
        cli_ctx, type_name=type_name, document_id=document_id, force=force, yes=yes
    )


def _unlock_impl(
    ctx: CLIContext, *, type_name: str, document_id: str, force: bool, yes: bool
) -> None:
    # A killed process leaves the document locked for every analyst, and
    # the CLI had no command that cleared it.
    confirm_or_abort(
        ctx,
        summary=f"Release the lock on {type_name}/{document_id}?",
        yes=yes,
        refusal="This command releases a document lock on the tenant.",
    )
    with client_mod.build_client(ctx=ctx) as client:
        document = client.documents.get(entity_type_name=type_name, document_id=document_id)
        if document is None:
            raise CLIAbort(
                f"Document {document_id!r} of type {type_name!r} not found.",
                exit_code=4,
                hint=f"Verify the document id with `sasvi search {type_name} <query>`.",
            )
        released = document.release_lock(force=force)
        render_dict({"released": released}, ctx, title=f"{type_name}/{document_id}")

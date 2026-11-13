# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi search` command for full-text search across one entity type."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, cast

import typer

from sasvi.search import Q, SearchMode

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary
from ..output import Column, render_records, suggest_close_matches


class ModeChoice(StrEnum):
    """SAND text-query modes accepted by ``--mode``."""

    STANDARD = "standard"
    SYNONYM = "synonym"
    PHONETIC = "phonetic"


def register(parent: typer.Typer) -> None:
    """Register the ``search`` command on the root Typer app."""
    parent.command("search")(search_cmd)


def search_cmd(
    ctx: typer.Context,
    type_name: str = typer.Argument(..., metavar="TYPE", help="Entity type name."),
    query: str = typer.Argument(..., help="Free-text query."),
    limit: int = typer.Option(20, "--limit", help="Maximum hits to return.", min=1),
    lucene: bool = typer.Option(
        False,
        "--lucene",
        help=(
            "Treat the query as raw Lucene syntax (wildcards, field-scoped, "
            "boolean operators). Default escapes Lucene metacharacters."
        ),
    ),
    mode: list[ModeChoice] | None = typer.Option(
        None,
        "--mode",
        help=(
            "SAND text-query mode to send; repeat for several. standard is "
            "always sent first. Synonym and phonetic modes need the matching "
            "SAND settings and field features."
        ),
    ),
    synonyms: bool = typer.Option(
        False, "--synonyms", help="Expand the tenant's synonym list (same as --mode synonym)."
    ),
    phonetic: bool = typer.Option(
        False, "--phonetic", help="Match sound-alike terms (same as --mode phonetic)."
    ),
) -> None:
    """Run a full-text search restricted to one entity type.

    By default the command treats the query as literal text and escapes Lucene
    metacharacters, so ``sasvi search supplier '*'`` matches the literal star
    character. Pass ``--lucene`` for power-user search syntax, and ``--mode``,
    ``--synonyms`` or ``--phonetic`` to request SAND's synonym or phonetic
    matching.
    """
    modes = _collect_modes(mode, synonyms=synonyms, phonetic=phonetic)
    cli_ctx = cli_context(ctx)
    install_error_boundary(_search_impl, lambda: cli_ctx)(
        cli_ctx, type_name=type_name, query=query, limit=limit, lucene=lucene, modes=modes
    )


def _collect_modes(
    mode: list[ModeChoice] | None, *, synonyms: bool, phonetic: bool
) -> list[SearchMode] | None:
    """Merge ``--mode`` with the convenience flags, deduplicated in order."""
    collected: list[SearchMode] = [cast(SearchMode, ModeChoice(item).value) for item in mode or ()]
    if synonyms:
        collected.append("synonym")
    if phonetic:
        collected.append("phonetic")
    deduplicated: list[SearchMode] = []
    for item in collected:
        if item not in deduplicated:
            deduplicated.append(item)
    return deduplicated or None


def _search_impl(
    ctx: CLIContext,
    *,
    type_name: str,
    query: str,
    limit: int,
    lucene: bool,
    modes: list[SearchMode] | None = None,
) -> None:
    columns = (
        Column("ID", "document_id"),
        Column("TYPE", "entity_type_name"),
        Column("LABEL", "label"),
    )
    with client_mod.build_client(ctx=ctx) as client:
        search = client.search.types(type_name)
        # Pass ``modes`` only when given, so a plain search keeps its old call shape.
        mode_kwargs: dict[str, Any] = {"modes": modes} if modes else {}
        if lucene:
            search = search.query(Q.text(query, **mode_kwargs))
        else:
            search = search.text(query, **mode_kwargs)
        try:
            results = search.summary(limit=limit)
        except Exception as exc:  # noqa: BLE001
            if _looks_like_unknown_search_type(exc):
                raise _unknown_search_type(type_name, client) from exc
            raise
        render_records(
            results.items,
            columns,
            ctx,
            title=f"search: {type_name!r} matching {query!r}",
            empty_message="(no hits)",
        )


def _looks_like_unknown_search_type(exc: BaseException) -> bool:
    """SAND returns 404 with 'No alias was found' for an unknown search type.

    Match on both signals so we don't shadow other 404s (e.g. a transient
    backend hiccup) with the wrong hint.
    """
    status = getattr(exc, "status_code", None)
    if status != 404:
        return False
    # A body the generated layer could not parse now lands in `details`
    # rather than in the message, so scan both.
    parts = [str(exc), *getattr(exc, "details", ())]
    text = " ".join(parts)
    return "No alias was found" in text or "indexed for search" in text


def _unknown_search_type(type_name: str, client: Any) -> CLIAbort:
    base_hint = (
        "Run `sasvi entity list` to see all entity types, or check which ones are "
        "indexed for SAND search."
    )
    try:
        candidates = [
            str(record.name)
            # `list(limit=200)` read one page, so a type past the 200th
            # could never be offered as the close match.
            for record in client.admin.search_types.list_all()
            if getattr(record, "name", None)
        ]
    except Exception:  # noqa: BLE001 - suggestion is best-effort
        candidates = []
    suggestion = suggest_close_matches(type_name, candidates)
    hint = f"{suggestion}\n{base_hint}" if suggestion else base_hint
    return CLIAbort(
        f"Search type {type_name!r} is not configured in SAND.",
        exit_code=4,
        hint=hint,
    )

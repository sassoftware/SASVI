# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Rich-based renderers for CLI output.

All rendering is funnelled through this module so that ``--json`` and
``--quiet`` honor the same contract for every command.

In JSON mode every result is ``{"schema": "sasvi.<command>/<n>", "data": ...}``
on stdout, and every error ``{"schema": "sasvi.error/1", "error": {...}}`` on
stderr. :mod:`sasvi.cli.schemas` names the versions and ships the JSON Schemas.
"""

from __future__ import annotations

import base64
import dataclasses
import json
import math
import os
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from ._abort import CLIAbort
from .context import CLIContext
from .schemas import ERROR_COMMAND, schema_name

_console_stdout: Console | None = None
_console_stderr: Console | None = None


def _color_kwargs() -> dict[str, Any]:
    """Return Console kwargs honoring NO_COLOR / SASVI_COLOR conventions.

    - ``NO_COLOR`` (https://no-color.org) disables ANSI codes when set.
    - ``SASVI_COLOR=always|auto|never`` (case-insensitive) forces a mode.
    """
    color_pref = (os.environ.get("SASVI_COLOR") or "auto").strip().lower()
    if os.environ.get("NO_COLOR") or color_pref == "never":
        return {"no_color": True}
    if color_pref == "always":
        return {"force_terminal": True}
    return {}


def stdout() -> Console:
    """Return the lazily-initialized Rich console bound to standard output."""
    global _console_stdout
    if _console_stdout is None:
        _console_stdout = Console(**_color_kwargs())
    return _console_stdout


def stderr() -> Console:
    """Return the lazily-initialized Rich console bound to standard error."""
    global _console_stderr
    if _console_stderr is None:
        _console_stderr = Console(stderr=True, **_color_kwargs())
    return _console_stderr


@dataclass(frozen=True)
class Column:
    """Specification for one table column.

    Args:
        title: Header label shown in human mode.
        key: Dictionary key (or dotted path) on the underlying record.
        style: Optional Rich style applied to the cell.
    """

    title: str
    key: str
    style: str | None = None


def _to_jsonable(value: Any) -> Any:
    # NaN and infinity were printed as the non-JSON tokens `NaN` and
    # `Infinity`, a record without `to_dict()` was printed as its repr, and
    # bytes as a Python literal. None of them was something jq could read.
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, str | int | float | bool):
        return value
    if isinstance(value, bytes | bytearray):
        return base64.b64encode(bytes(value)).decode("ascii")
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _to_jsonable(value.to_dict())
    if hasattr(value, "raw_dict") and callable(value.raw_dict):
        return _to_jsonable(value.raw_dict())
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return _to_jsonable(dataclasses.asdict(value))
    if isinstance(value, Mapping):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list | tuple | set | frozenset):
        return [_to_jsonable(v) for v in value]
    return str(value)


_MISSING = object()


def _resolve(record: Any, key: str) -> Any:
    current: Any = record
    for part in key.split("."):
        if current is None:
            return None
        # Prefer attribute access over Mapping.get because Mapping subclasses
        # like ``sasvi.search.SearchHit`` expose their canonical identifiers
        # (document_id, entity_type_name, label) as attributes while iterating
        # their underlying field-value dict via the Mapping interface.
        attr_value = getattr(current, part, _MISSING)
        if attr_value is not _MISSING:
            current = attr_value
            continue
        if isinstance(current, Mapping):
            current = current.get(part)
            continue
        current = None
    return current


def emit_json(payload: Any, ctx: CLIContext | None = None) -> None:
    """Write a command's result to stdout as the JSON envelope.

    The document is ``{"schema": "sasvi.<command>/<n>", "data": <payload>}``.
    Records serialize through ``to_dict()``, else ``raw_dict()``, else as a
    dataclass; ``bytes`` become base64; NaN and infinity become ``null``.

    Args:
        payload: The command's result.
        ctx: The invocation, which names the command and so the schema.
    """
    # The output carried no name or version, so a consumer could not
    # tell an incompatible change from a tenant that answered differently.
    command = (ctx.command if ctx is not None else None) or "unknown"
    document = {"schema": schema_name(command), "data": _to_jsonable(payload)}
    print(json.dumps(document, default=str, indent=2, allow_nan=False))


def render_records(
    records: Iterable[Any],
    columns: Sequence[Column],
    ctx: CLIContext,
    *,
    title: str | None = None,
    empty_message: str = "(no records)",
) -> None:
    """Render a sequence of records as a table or as a JSON list."""
    materialized = list(records)
    if ctx.is_json:
        emit_json([_to_jsonable(r) for r in materialized], ctx)
        return
    if ctx.is_quiet:
        for record in materialized:
            # `value or ""` printed an empty cell for 0 and False, so a
            # count of zero and a disabled flag vanished from quiet output.
            resolved = (_resolve(record, col.key) for col in columns)
            print("\t".join("" if value is None else str(value) for value in resolved))
        return
    if not materialized:
        stdout().print(Text(empty_message, style="dim"))
        return
    table = Table(title=title, show_header=True, header_style="bold cyan")
    for col in columns:
        table.add_column(col.title, style=col.style or "")
    for record in materialized:
        cells = []
        for col in columns:
            value = _resolve(record, col.key)
            # A str cell is parsed as Rich markup. A label such as
            # `Suppliers [draft]` lost its tag, `[/]` crashed the command with
            # exit 70, and `[link=…]` could hide a URL in the terminal. Text
            # shows the tenant's string as it is.
            cells.append(Text("" if value is None else str(value)))
        table.add_row(*cells)
    stdout().print(table)


def render_dict(payload: Mapping[str, Any], ctx: CLIContext, *, title: str | None = None) -> None:
    """Render a single dict as pretty syntax in human mode, raw JSON otherwise."""
    if ctx.is_json:
        emit_json(payload, ctx)
        return
    serialized = json.dumps(_to_jsonable(payload), default=str, indent=2, allow_nan=False)
    if ctx.is_quiet:
        print(serialized)
        return
    syntax = Syntax(serialized, "json", theme="ansi_dark", background_color="default")
    if title:
        # The title comes from argv, and `raw get '/x[/red]'` crashed on it.
        stdout().print(Panel(syntax, title=Text(title), border_style="cyan"))
    else:
        stdout().print(syntax)


def render_error(
    message: str,
    hint: str | None,
    ctx: CLIContext,
    *,
    status: int | None = None,
    exit_code: int | None = None,
) -> None:
    """Render an error to stderr respecting the output mode.

    In JSON mode the document is ``{"schema": "sasvi.error/1", "error":
    {"message", "hint", "status", "exit_code"}}`` on one line.

    Args:
        message: Text shown to the user.
        hint: Follow-up suggestion, left out of the JSON document when empty.
        ctx: Per-invocation CLI state.
        status: HTTP status behind the failure. JSON mode prints ``null``
            when there is none.
        exit_code: Exit code the process is about to return. JSON mode adds
            it when given, so a caller that only captured stderr can branch.
    """
    if ctx.is_json:
        error: dict[str, Any] = {"message": message}
        if hint:
            error["hint"] = hint
        error["status"] = status
        if exit_code is not None:
            error["exit_code"] = exit_code
        document = {"schema": schema_name(ERROR_COMMAND), "error": error}
        print(json.dumps(document), file=sys.stderr)
        return
    text = Text(message, style="bold red")
    if hint:
        text.append("\n\n")
        text.append(hint, style="dim")
    stderr().print(Panel(text, title="error", border_style="red"))


def suggest_close_matches(
    name: str,
    candidates: Iterable[str],
    *,
    limit: int = 3,
    cutoff: float = 0.6,
) -> str | None:
    """Return a ``Did you mean: …?`` phrase for ``name`` vs ``candidates``.

    Returns ``None`` when no candidate is close enough. Callers should then
    suppress the suggestion line rather than print an empty phrase.
    """
    import difflib

    pool = [c for c in candidates if c]
    matches = difflib.get_close_matches(name, pool, n=limit, cutoff=cutoff)
    if not matches:
        return None
    return f"Did you mean: {', '.join(matches)}?"


def info(message: str, ctx: CLIContext) -> None:
    """Print a status/info line, unless ``--quiet`` or ``--json`` is in effect."""
    if ctx.is_quiet or ctx.is_json:
        return
    # Printed as markup, so a bracketed token in the message vanished.
    stdout().print(Text(message, style="dim"))


def success(message: str, ctx: CLIContext) -> None:
    """Print a success line, unless ``--quiet`` or ``--json`` is in effect."""
    if ctx.is_quiet or ctx.is_json:
        return
    stdout().print(Text(message, style="bold green"))


def confirm_or_abort(
    ctx: CLIContext,
    *,
    summary: str,
    yes: bool,
    refusal: str = "This command changes the tenant.",
) -> None:
    """Gate a mutating command behind ``--yes`` or an interactive confirmation.

    Args:
        ctx: Per-invocation CLI state.
        summary: Question shown at the prompt. It says what is about to change.
        yes: ``True`` when the user passed ``--yes``. The gate then returns.
        refusal: First sentence of the error a non-interactive run gets.

    Raises:
        CLIAbort: Exit 2 when the run cannot prompt: ``--json``, ``--quiet``,
            or stdin is not a terminal.
        click.Abort: When the user answers no. ``main()`` exits 130.
    """
    if yes:
        return
    if ctx.is_json or ctx.is_quiet or not sys.stdin.isatty():
        raise CLIAbort(
            f"{refusal} Pass --yes to confirm in non-interactive contexts.",
            exit_code=2,
        )
    import typer

    typer.confirm(summary, abort=True)

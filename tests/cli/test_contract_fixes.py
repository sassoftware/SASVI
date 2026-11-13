# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Small CLI contract fixes.

Quiet mode printed an empty cell for ``0`` and ``False``. A global flag given
after the subcommand was a usage error. Four commands carried their own copy
of the confirmation gate. ``sasvi doc get`` printed ``{type_name}`` literally in
its hint. ``sasvi raw`` answered a refused URL with the "run sasvi auth login"
hint.
"""

from __future__ import annotations

import importlib
import io
import json
import sys
from typing import Any

import click
import pytest
import typer
from typer.core import TyperGroup

from sasvi.cli import _click_compat, output
from sasvi.cli.context import CLIContext, OutputMode
from sasvi.cli.errors import CLIAbort
from sasvi.cli.output import Column, confirm_or_abort, render_records
from tests.cli.conftest import CliTransport

app_mod = importlib.import_module("sasvi.cli.app")

_HOISTED = ("--json", "--quiet", "--verbose", "--debug")


def _run_main(argv: list[str]) -> int:
    with pytest.raises(SystemExit) as excinfo:
        app_mod.main(argv)
    code = excinfo.value.code
    return 0 if code is None else int(code)


class _FakeTTY(io.StringIO):
    def isatty(self) -> bool:
        return True


# --- (a) quiet mode ----------------------------------------------------------


def test_quiet_mode_prints_zero_and_false(capsys: pytest.CaptureFixture[str]) -> None:
    rows = [{"name": "a", "count": 0, "enabled": False, "note": None}]
    columns = (
        Column("NAME", "name"),
        Column("COUNT", "count"),
        Column("ENABLED", "enabled"),
        Column("NOTE", "note"),
    )

    render_records(rows, columns, CLIContext(output_mode=OutputMode.QUIET))

    assert capsys.readouterr().out == "a\t0\tFalse\t\n"


# --- (b) global flags after the subcommand -----------------------------------


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["version", "--json"], ["--json", "version"]),
        (["refs", "--debug", "list", "--verbose"], ["--debug", "--verbose", "refs", "list"]),
        (["--json", "version"], ["--json", "version"]),
        # Nothing after a bare `--` is an option.
        (["raw", "get", "--", "--json"], ["raw", "get", "--", "--json"]),
        (
            ["refs", "list", "--quiet", "--", "--debug"],
            ["--quiet", "refs", "list", "--", "--debug"],
        ),
        # Short forms stay where they are: `-q` and `-v` could be a leaf's own.
        (["version", "-v"], ["version", "-v"]),
        # `--flag=value` is not one of the four bare flags.
        (["refs", "list", "--json=1"], ["refs", "list", "--json=1"]),
        ([], []),
    ],
)
def test_hoist_global_flags(argv: list[str], expected: list[str]) -> None:
    assert app_mod.hoist_global_flags(argv) == expected


def test_json_after_the_subcommand_works(capsys: pytest.CaptureFixture[str]) -> None:
    assert _run_main(["version", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["version"]


def test_json_after_the_subcommand_shapes_the_error_too(
    capsys: pytest.CaptureFixture[str], cli_transport: CliTransport
) -> None:
    cli_transport.fail_all(403, "no")

    assert _run_main(["alert", "list", "--json"]) == 5
    assert json.loads(capsys.readouterr().err)["error"]["status"] == 403


def _leaf_commands(command: click.Command, path: tuple[str, ...] = ()) -> list[Any]:
    if isinstance(command, TyperGroup):
        found: list[Any] = []
        for name, child in command.commands.items():
            found.extend(_leaf_commands(child, (*path, name)))
        return found
    return [(path, command)]


def test_no_command_below_the_root_declares_a_hoisted_flag(sasvi_app: Any) -> None:
    """Hoisting moves these flags to the root, so no other command may own one."""
    root = typer.main.get_command(sasvi_app)
    offenders: list[str] = []

    def _walk(command: click.Command, path: tuple[str, ...]) -> None:
        if path:
            for param in command.params:
                taken = set(getattr(param, "opts", ())) | set(getattr(param, "secondary_opts", ()))
                offenders.extend(f"sasvi {' '.join(path)} {flag}" for flag in taken & set(_HOISTED))
        if isinstance(command, TyperGroup):
            for name, child in command.commands.items():
                _walk(child, (*path, name))

    _walk(root, ())

    assert len(_leaf_commands(root)) > 30, "the walk did not reach the leaf commands"
    assert offenders == []
    root_flags = {opt for param in root.params for opt in getattr(param, "opts", ())}
    assert set(_HOISTED) <= root_flags


# --- (c) one confirmation gate -----------------------------------------------


def test_confirm_or_abort_returns_at_once_with_yes() -> None:
    confirm_or_abort(CLIContext(output_mode=OutputMode.JSON), summary="Do it?", yes=True)


@pytest.mark.parametrize("mode", [OutputMode.JSON, OutputMode.QUIET, OutputMode.HUMAN])
def test_confirm_or_abort_refuses_without_a_terminal(
    monkeypatch: pytest.MonkeyPatch, mode: OutputMode
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("y\n"))

    with pytest.raises(CLIAbort) as excinfo:
        confirm_or_abort(CLIContext(output_mode=mode), summary="Do it?", yes=False)

    assert excinfo.value.exit_code == 2
    assert "--yes" in excinfo.value.message


def test_confirm_or_abort_refuses_json_mode_even_on_a_terminal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "stdin", _FakeTTY("y\n"))

    with pytest.raises(CLIAbort):
        confirm_or_abort(CLIContext(output_mode=OutputMode.JSON), summary="Do it?", yes=False)


def test_confirm_or_abort_asks_on_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdin", _FakeTTY("y\n"))
    confirm_or_abort(CLIContext(), summary="Do it?", yes=False)

    monkeypatch.setattr(sys, "stdin", _FakeTTY("n\n"))
    # Typer 0.27 raises its vendored click's Abort.
    with pytest.raises(_click_compat.ABORT):
        confirm_or_abort(CLIContext(), summary="Do it?", yes=False)


def test_the_four_private_copies_are_gone() -> None:
    assert not hasattr(output, "confirm")
    for name, attribute in (
        ("index", "_confirm"),
        ("workflow", "_confirm"),
        ("config", "_confirm_import"),
        ("refs", "_confirm_create"),
    ):
        module = importlib.import_module(f"sasvi.cli.commands.{name}")
        assert not hasattr(module, attribute), f"{name}.{attribute} is back"


@pytest.mark.parametrize(
    "argv",
    [
        ["index", "start", "--full"],
        ["workflow", "processes", "cancel", "p1"],
        ["refs", "create", "colors", "--from-values", "red"],
    ],
    ids=["index", "workflow", "refs"],
)
def test_mutating_commands_refuse_without_yes_and_send_nothing(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, argv: list[str]
) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", *argv])

    assert result.exit_code == 2, result.output
    assert "--yes" in json.loads(result.stderr)["error"]["message"]
    assert cli_transport.calls == []


# --- (d) doc get hint --------------------------------------------------------


def test_doc_get_hint_names_the_entity_type(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", "doc", "get", "person", "1"])

    assert result.exit_code == 4
    hint = json.loads(result.stderr)["error"]["hint"]
    assert "sasvi search person <query>" in hint
    assert "sasvi entity show person" in hint
    assert "{type_name}" not in hint


# --- (e) sasvi raw refusals ----------------------------------------------------


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("https://user:hunter2@viya.example.test/svi-datahub/ping", "embed credentials"),
        ("ftp://viya.example.test/svi-datahub/ping", "Unsupported scheme"),
        ("https://other.example.test/svi-datahub/ping", "origin"),
    ],
    ids=["userinfo", "scheme", "other-origin"],
)
def test_raw_refuses_a_bad_target_as_a_usage_error(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, target: str, expected: str
) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", "raw", "get", target])

    assert result.exit_code == 2, result.output
    payload = json.loads(result.stderr)["error"]
    assert expected in payload["message"]
    # Logging in again does not make the URL acceptable.
    assert "sasvi auth login" not in payload.get("hint", "")
    assert "SASVI_BASE_URL" in payload["hint"]
    assert "hunter2" not in result.stderr
    # The credential never left for the refused target.
    assert cli_transport.calls == []


def test_info_shows_a_bracketed_token_as_it_is(capsys: pytest.CaptureFixture[str]) -> None:
    """`info()` printed its message as markup."""
    from sasvi.cli.output import info

    info("loaded [x] of [n/a]", CLIContext())

    assert "loaded [x] of [n/a]" in capsys.readouterr().out


def test_emit_json_never_prints_a_repr_a_python_literal_or_nan(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Records without to_dict() printed their repr, bytes a literal, NaN the token NaN."""
    import base64
    import dataclasses
    import math

    from sasvi.cli.output import emit_json

    class _RawOnly:
        def raw_dict(self) -> dict[str, Any]:
            return {"id": "sh-1", "score": math.nan}

    @dataclasses.dataclass
    class _Plain:
        name: str
        tags: tuple[str, ...]

    emit_json({
        "raw": _RawOnly(),
        "plain": _Plain("p", ("a", "b")),
        "blob": b"\x00bytes",
        "inf": math.inf,
        "nested": [{"n": float("nan")}],
    })

    payload = json.loads(capsys.readouterr().out)["data"]
    assert payload["raw"] == {"id": "sh-1", "score": None}
    assert payload["plain"] == {"name": "p", "tags": ["a", "b"]}
    assert base64.b64decode(payload["blob"]) == b"\x00bytes"
    assert payload["inf"] is None
    assert payload["nested"] == [{"n": None}]

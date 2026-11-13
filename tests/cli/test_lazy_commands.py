# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The root group lists commands without importing them.

``sasvi.cli.app`` holds each command's target and help text so that ``--help`` and
completion can list commands from stubs. These tests keep that table honest:
every target loads, every help text matches the command it stands for, and the
commands still run.
"""

from __future__ import annotations

import importlib
from typing import Any

import click
import pytest
import typer
from typer.core import TyperGroup

app_mod = importlib.import_module("sasvi.cli.app")


def _root() -> Any:
    return typer.main.get_command(app_mod.app)


def test_the_root_group_is_lazy_and_lists_every_command_in_order() -> None:
    root = _root()

    assert isinstance(root, app_mod.LazyGroup)
    assert root.list_commands(click.Context(root)) == list(app_mod._LAZY_COMMANDS)
    assert list(root.commands) == list(app_mod._LAZY_COMMANDS)


@pytest.mark.parametrize("name", list(app_mod._LAZY_COMMANDS))
def test_a_stub_shows_the_help_its_command_declares(name: str) -> None:
    root = _root()
    context = click.Context(root)
    root._listing = True
    try:
        stub = root.get_command(context, name)
    finally:
        root._listing = False
    real = root.get_command(context, name)

    assert stub is not real
    assert real.name == stub.name == name
    for limit in (20, 45, 200):
        assert stub.get_short_help_str(limit) == real.get_short_help_str(limit)
    assert stub.hidden == real.hidden
    assert stub.deprecated == real.deprecated
    # The lazy group no longer overrides a module's help with the table's text,
    # so the stub is compared with what the module itself declares.
    target, table_help = app_mod._LAZY_COMMANDS[name]
    module_name, _, attribute = target.partition(":")
    loaded = getattr(importlib.import_module(module_name), attribute)
    declared = loaded.info.help if isinstance(loaded, typer.Typer) else loaded.__doc__
    assert declared is not None
    assert table_help == declared.strip().splitlines()[0]


def test_a_loaded_command_is_built_once() -> None:
    root = _root()
    context = click.Context(root)

    assert root.get_command(context, "doc") is root.get_command(context, "doc")
    assert root.get_command(context, "no-such-command") is None


def test_groups_stay_groups_and_top_level_commands_stay_commands() -> None:
    commands = _root().commands

    # `TyperGroup` is `click.Group` on typer 0.24 and the vendored
    # click's Group on typer 0.27, so the check holds on both.
    assert isinstance(commands["doc"], TyperGroup)
    assert isinstance(commands["relationship"], TyperGroup)
    for name in ("search", "version", "doctor", "whoami"):
        assert not isinstance(commands[name], TyperGroup), name


def test_a_mistyped_command_still_gets_a_suggestion(cli_runner: Any, sasvi_app: Any) -> None:
    result = cli_runner.invoke(sasvi_app, ["verson"])

    assert result.exit_code == 2
    assert "version" in result.output


def test_version_runs_through_the_lazy_group(cli_runner: Any, sasvi_app: Any) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", "version"])

    assert result.exit_code == 0, result.output
    assert '"version"' in result.output

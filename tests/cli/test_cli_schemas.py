# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``--json`` envelope and the JSON Schemas that ship with it.

Every ``--json`` result is ``{"schema": "sasvi.<command>/<n>", "data": ...}`` and
every JSON-mode error ``{"schema": "sasvi.error/1", "error": {...}}``. The
``_validate_json_envelopes`` fixture in ``conftest.py`` validates each document a
CLI test produces against its pydantic model with a ``TypeAdapter``; this
module checks the registry, the shipped files and the error document.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

import pytest
import typer

from sasvi.cli.schemas import (
    ERROR_COMMAND,
    SCHEMA_DIR,
    SCHEMA_VERSIONS,
    schema_file_name,
    schema_name,
    schema_path,
)
from sasvi.cli.schemas.models import DATA_TYPES, envelope_adapter
from tests.cli.conftest import CliTransport, cli_error, cli_json

_ROOT = Path(__file__).resolve().parents[2]


def _leaf_commands() -> set[str]:
    from sasvi.cli.app import app

    found: set[str] = set()

    # Typer 0.27 and later bundle their own click, whose Group is not
    # click.Group, so a group is recognised by its subcommands instead.
    def walk(command: Any, path: list[str]) -> None:
        children = getattr(command, "commands", None)
        if isinstance(children, dict):
            for name, child in children.items():
                walk(child, [*path, name])
        else:
            found.add(" ".join(path))

    walk(typer.main.get_group(app), [])
    return found


def test_every_command_has_a_registered_schema_and_payload_model() -> None:
    commands = _leaf_commands()

    assert set(SCHEMA_VERSIONS) - {ERROR_COMMAND} == commands
    assert set(DATA_TYPES) == commands


@pytest.mark.parametrize("command", sorted(SCHEMA_VERSIONS))
def test_every_schema_file_ships_and_names_itself(command: str) -> None:
    path = schema_path(command)

    assert path.is_file(), f"run python -m tools.build_cli_schemas ({path.name} missing)"
    schema = json.loads(path.read_text(encoding="utf-8"))
    assert schema["$id"] == schema_name(command)
    assert schema["properties"]["schema"]["const"] == schema_name(command)


def test_the_shipped_schemas_are_current() -> None:
    from tools.build_cli_schemas import check

    assert check() == []


def test_the_schema_files_are_package_data() -> None:
    config = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    package_data = config["tool"]["setuptools"]["package-data"]["sasvi"]

    assert "cli/schemas/json/*.schema.json" in package_data
    assert SCHEMA_DIR == _ROOT / "src" / "sasvi" / "cli" / "schemas" / "json"


def test_names_and_files_follow_the_versioning_rule() -> None:
    assert schema_name("refs list") == "sasvi.refs.list/1"
    assert schema_name("workflow tasks claim") == "sasvi.workflow.tasks.claim/1"
    assert schema_file_name("index make-searchable") == "sasvi.index.make-searchable.v1.schema.json"
    assert schema_name(ERROR_COMMAND) == "sasvi.error/1"


def test_a_closed_payload_refuses_an_unknown_field() -> None:
    adapter = envelope_adapter("auth logout")
    good = {"status": "ok", "removed": True, "path": "/x"}

    adapter.validate_python({"schema": "sasvi.auth.logout/1", "data": good})
    with pytest.raises(ValueError):
        adapter.validate_python({"schema": "sasvi.auth.logout/1", "data": {**good, "x": 1}})
    with pytest.raises(ValueError):
        adapter.validate_python({"schema": "sasvi.auth.logout/2", "data": good})


def test_version_emits_the_envelope(cli_runner: Any, sasvi_app: Any) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", "version"])

    assert result.exit_code == 0, result.output
    document = json.loads(result.stdout)
    assert document["schema"] == "sasvi.version/1"
    assert cli_json(result.stdout)["version"]


def test_quiet_output_is_not_wrapped(cli_runner: Any, sasvi_app: Any) -> None:
    result = cli_runner.invoke(sasvi_app, ["--quiet", "version"])

    assert "schema" not in json.loads(result.stdout)


def test_an_error_is_the_error_envelope_on_stderr(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.fail_all(404, "no such list")

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "show", "missing"])

    assert result.exit_code == 4, result.output
    assert result.stdout == ""
    error = cli_error(result.stderr)
    envelope_adapter(ERROR_COMMAND).validate_json(result.stderr)
    assert error["exit_code"] == 4
    assert error["message"]
    assert set(error) <= {"message", "hint", "status", "exit_code"}

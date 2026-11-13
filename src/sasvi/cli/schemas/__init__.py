# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``--json`` output contract: envelope names, versions and shipped JSON Schemas.

Every ``--json`` result is one JSON document on stdout::

    {"schema": "sasvi.refs.list/1", "data": <payload>}

and every error in JSON mode is one document on stderr::

    {"schema": "sasvi.error/1",
     "error": {"message": ..., "hint": ..., "status": ..., "exit_code": ...}}

The schema name is ``sasvi.`` plus the command path joined with dots, a slash,
and a version. The version goes up by one whenever a change could break a
consumer: a field removed or renamed, a type narrowed or changed, a field made
optional that was required. Adding a field does not change it.

The JSON Schema for each name ships in the package, under
``sasvi/cli/schemas/json/<name>.v<version>.schema.json`` (for example
``sasvi.refs.list.v1.schema.json``); :func:`schema_path` finds it. This module
imports no pydantic, so emitting JSON stays cheap; the pydantic models the
files are built from are in :mod:`sasvi.cli.schemas.models`.
"""

from __future__ import annotations

from pathlib import Path

ERROR_COMMAND = "error"
"""The pseudo-command whose schema describes the error document on stderr."""

#: Command path (as typed after ``sasvi``) to the version of its ``--json`` schema.
SCHEMA_VERSIONS: dict[str, int] = {
    "search": 1,
    "version": 1,
    "doctor": 1,
    "whoami": 1,
    "auth login": 1,
    "auth logout": 1,
    "auth status": 1,
    "profile list": 1,
    "profile show": 1,
    "profile set": 1,
    "profile use": 1,
    "profile delete": 1,
    "config export": 1,
    "config inspect": 1,
    "config import": 1,
    "index start": 1,
    "index ensure": 1,
    "index make-searchable": 1,
    "index refresh-config": 1,
    "index name": 1,
    "index version": 1,
    "refs list": 1,
    "refs show": 1,
    "refs items": 1,
    "refs validate": 1,
    "refs export": 1,
    "refs create": 1,
    "shape list": 1,
    "shape upload": 1,
    "entity list": 1,
    "entity show": 1,
    "entity fields": 1,
    "relationship between": 1,
    "doc get": 1,
    "doc unlock": 1,
    "workflow definitions list": 1,
    "workflow definitions get": 1,
    "workflow definitions revisions": 1,
    "workflow processes list": 1,
    "workflow processes get": 1,
    "workflow processes start": 1,
    "workflow processes suspend": 1,
    "workflow processes resume": 1,
    "workflow processes cancel": 1,
    "workflow tasks list": 1,
    "workflow tasks claim": 1,
    "workflow tasks release": 1,
    "alert list": 1,
    "alert get": 1,
    "alert history": 1,
    "alert versions": 1,
    "alert scorecard": 1,
    "alert events": 1,
    "raw request": 1,
    "raw get": 1,
    ERROR_COMMAND: 1,
}

SCHEMA_DIR = Path(__file__).resolve().parent / "json"
"""Where the generated JSON Schema files live inside the package."""


def schema_name(command: str) -> str:
    """Return the schema name of a command's JSON output.

    Args:
        command: The command path after ``sasvi``, such as ``"refs list"``,
            or ``"error"``.

    Returns:
        The name, such as ``"sasvi.refs.list/1"``. A command missing from
        :data:`SCHEMA_VERSIONS` gets version 1; the test suite fails on one.
    """
    version = SCHEMA_VERSIONS.get(command, 1)
    return f"sasvi.{'.'.join(command.split())}/{version}"


def schema_file_name(command: str) -> str:
    """Return the file name of a command's shipped JSON Schema.

    Args:
        command: The command path after ``sasvi``, or ``"error"``.

    Returns:
        A name such as ``"sasvi.refs.list.v1.schema.json"``.
    """
    name, _, version = schema_name(command).partition("/")
    return f"{name}.v{version}.schema.json"


def schema_path(command: str) -> Path:
    """Return the path of a command's shipped JSON Schema.

    Args:
        command: The command path after ``sasvi``, or ``"error"``.

    Returns:
        The path inside the installed package.
    """
    return SCHEMA_DIR / schema_file_name(command)


__all__ = [
    "ERROR_COMMAND",
    "SCHEMA_DIR",
    "SCHEMA_VERSIONS",
    "schema_file_name",
    "schema_name",
    "schema_path",
]

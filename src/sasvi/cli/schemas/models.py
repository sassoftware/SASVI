# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Pydantic models of every ``--json`` payload, and the envelopes around them.

``python -m tools.build_cli_schemas`` turns these into the JSON Schema files in
``sasvi/cli/schemas/json``; ``--check`` fails the gate when a file is stale.
Validate a document in Python with :func:`envelope_adapter`::

    envelope_adapter("refs list").validate_json(stdout)

Where the payload is an SDK record's ``to_dict()``, the model is an open object
(``dict[str, Any]``): the record's own reference documents its fields. Payloads
the CLI builds itself are modelled field by field and refuse unknown fields, so
a change to them shows up in the schema diff.
"""

from __future__ import annotations

from functools import cache
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, create_model

from . import ERROR_COMMAND, SCHEMA_VERSIONS, schema_name

Record = dict[str, Any]
"""An SDK record's ``to_dict()``: an object whose fields the record documents."""
Records = list[Record]
"""A list of SDK records."""


class _Closed(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Open(BaseModel):
    model_config = ConfigDict(extra="allow")


# --- local commands ------------------------------------------------------------


class VersionData(_Closed):
    """``sasvi version``: the SDK version and its compatibility record."""

    version: str
    compatibility: Record


class DoctorCheck(_Closed):
    """One row of ``sasvi doctor``."""

    name: str
    status: Literal["PASS", "FAIL", "SKIP"]
    detail: str


class LoginData(_Closed):
    """``sasvi auth login``: where the token was cached and for which tenant."""

    status: Literal["ok"]
    path: str
    base_url: str
    expires_at: float
    verify_ssl: bool | str


class RemovedFileData(_Closed):
    """``sasvi auth logout``: whether the cached login was removed."""

    status: Literal["ok"]
    removed: bool
    path: str


class CachedTokenInfo(_Closed):
    """The cached login ``sasvi auth status`` reports. It never carries the token."""

    base_url: str
    client_id: str
    expires_at: float
    expires_at_iso: str
    expired: bool
    usable_for_base_url: bool
    verify_ssl: bool | str


class AuthStatusEnv(_Closed):
    """The credential settings, with secret values replaced by ``<set>``."""

    SASVI_BASE_URL: str | None
    SASVI_ACCESS_TOKEN: Literal["<set>"] | None
    SASVI_USERNAME: str | None
    SASVI_PASSWORD: Literal["<set>"] | None
    SASVI_CLIENT_ID: str | None
    SASVI_CLIENT_SECRET: Literal["<set>"] | None


class AuthStatusData(_Closed):
    """``sasvi auth status``: which credential the next command uses, and why."""

    effective_mode: Literal[
        "env: SASVI_ACCESS_TOKEN",
        "cached login",
        "env: SASVI_CLIENT_ID + SASVI_CLIENT_SECRET",
        "env: SASVI_USERNAME + SASVI_PASSWORD",
        "unconfigured",
    ]
    cached_token: CachedTokenInfo | None
    env: AuthStatusEnv
    env_file: str | None
    profile: str | None
    profile_auth: Literal["login", "client-credentials", "password", "token"] | None
    token_file: str | None
    base_url_source: str | None
    cache_note: str | None
    warnings: list[str]


class ProfileRecord(_Closed):
    """One profile, as ``sasvi profile list`` and ``show`` print it."""

    name: str
    default: bool
    base_url: str | None
    verify_ssl: bool | str | None
    client_id: str | None
    auth: Literal["login", "client-credentials", "password", "token"] | None


class ProfileSetData(_Closed):
    """``sasvi profile set``: the profile as stored."""

    status: Literal["ok"]
    path: str
    profile: ProfileRecord


class ProfileUseData(_Closed):
    """``sasvi profile use``: the new default, or ``null`` after ``--clear``."""

    status: Literal["ok"]
    default: str | None
    path: str


class ProfileDeleteData(_Closed):
    """``sasvi profile delete``: what was removed."""

    status: Literal["ok"]
    removed: bool
    login_removed: bool
    path: str


# --- tenant commands -------------------------------------------------------------


class ConfigExportData(_Open):
    """``sasvi config export``: the file written, plus the archive or bundle summary."""

    status: Literal["ok"]
    path: str


class ConfigInspectData(_Open):
    """``sasvi config inspect``: a transport archive or SDK bundle summary."""

    path: str


class DryRunData(_Open):
    """A ``--dry-run``: the plan, and nothing sent."""

    status: Literal["dry-run"]
    plan: Any


class StatusPathData(_Closed):
    """A file the command wrote."""

    status: Literal["ok"]
    path: str


class ShapeUploadEntry(_Closed):
    """One stored shape."""

    id: str | None
    name: str


class ShapeUploadFailure(_Closed):
    """One shape the tenant refused."""

    name: str
    error: str


class ShapeUploadData(_Closed):
    """``sasvi shape upload``: the shapes stored and the ones refused."""

    status: Literal["ok", "failed"]
    created: list[ShapeUploadEntry]
    failed: list[ShapeUploadFailure]


class UnlockData(_Closed):
    """``sasvi doc unlock``: whether a lock was released."""

    released: bool


class WorkflowActionData(_Closed):
    """A workflow action on one or more ids."""

    status: Literal["ok"]
    action: str
    ids: list[str]


class TaskClaimData(WorkflowActionData):
    """``sasvi workflow tasks claim``."""

    assignee: str


class TaskReleaseData(WorkflowActionData):
    """``sasvi workflow tasks release``."""

    administrator: bool


class RawItemsData(_Closed):
    """``sasvi raw`` when the body is a JSON array."""

    items: list[Any]


class RawBodyData(_Closed):
    """``sasvi raw`` when the body is not JSON."""

    status_code: int
    body: Any


class RawHeadersData(_Closed):
    """``sasvi raw --show-headers``: the status line, headers and body."""

    method: str
    path: str
    status_code: int
    headers: dict[str, Any]
    body: Any


class ErrorData(_Closed):
    """The ``error`` member of the stderr document."""

    message: str
    hint: str | None = Field(default=None, description="Left out when there is none.")
    status: int | None
    exit_code: int | None = Field(default=None, description="Left out when unknown.")


#: Command path to the type of its ``data`` member.
DATA_TYPES: dict[str, Any] = {
    "search": Records,
    "version": VersionData,
    "doctor": list[DoctorCheck],
    "whoami": Record,
    "auth login": LoginData,
    "auth logout": RemovedFileData,
    "auth status": AuthStatusData,
    "profile list": list[ProfileRecord],
    "profile show": ProfileRecord,
    "profile set": ProfileSetData,
    "profile use": ProfileUseData,
    "profile delete": ProfileDeleteData,
    "config export": ConfigExportData,
    "config inspect": ConfigInspectData,
    "config import": Record,
    "index start": DryRunData | Record,
    "index ensure": Record | Records,
    "index make-searchable": Record,
    "index refresh-config": Record,
    "index name": Record,
    "index version": Record,
    "refs list": Records,
    "refs show": Record,
    "refs items": Records,
    "refs validate": Record,
    "refs export": StatusPathData,
    "refs create": DryRunData | Record,
    "shape list": Records,
    "shape upload": DryRunData | ShapeUploadData,
    "entity list": Records,
    "entity show": Record,
    "entity fields": Records,
    "relationship between": Records,
    "doc get": Record,
    "doc unlock": UnlockData,
    "workflow definitions list": Records,
    "workflow definitions get": Record,
    "workflow definitions revisions": Records,
    "workflow processes list": Records,
    "workflow processes get": Record,
    "workflow processes start": Record,
    "workflow processes suspend": WorkflowActionData,
    "workflow processes resume": WorkflowActionData,
    "workflow processes cancel": WorkflowActionData,
    "workflow tasks list": Records,
    "workflow tasks claim": TaskClaimData,
    "workflow tasks release": TaskReleaseData,
    "alert list": Records,
    "alert get": Record,
    "alert history": Records,
    "alert versions": Records,
    "alert scorecard": Record,
    "alert events": Records,
    "raw request": RawHeadersData | RawItemsData | RawBodyData | Record,
    "raw get": RawHeadersData | RawItemsData | RawBodyData | Record,
}


def _model_name(command: str) -> str:
    parts = command.replace("-", " ").split()
    return "".join(part.capitalize() for part in parts)


@cache
def envelope_model(command: str) -> type[BaseModel]:
    """Return the pydantic model of one command's whole JSON document.

    Args:
        command: The command path after ``sasvi``, or ``"error"``.

    Returns:
        A closed model with ``schema`` (a constant) and ``data`` (or ``error``).

    Raises:
        KeyError: When the command has no registered payload type.
    """
    name = schema_name(command)
    # A Literal built from a runtime string is valid for pydantic, but mypy 2
    # types the expression as a bare special form that create_model's stubs reject.
    schema_type = cast("Any", Literal[name])
    if command == ERROR_COMMAND:
        return create_model(
            "ErrorEnvelope",
            __config__=ConfigDict(extra="forbid", title=name),
            schema_=(schema_type, Field(alias="schema")),
            error=(ErrorData, ...),
        )
    data_type = DATA_TYPES[command]
    return create_model(
        f"{_model_name(command)}Envelope",
        __config__=ConfigDict(extra="forbid", title=name),
        schema_=(schema_type, Field(alias="schema")),
        data=(data_type, ...),
    )


@cache
def envelope_adapter(command: str) -> TypeAdapter[Any]:
    """Return a ``TypeAdapter`` that validates one command's JSON document.

    Args:
        command: The command path after ``sasvi``, or ``"error"``.

    Returns:
        The adapter.
    """
    return TypeAdapter(envelope_model(command))


def json_schema(command: str) -> dict[str, Any]:
    """Return the JSON Schema of one command's document, as shipped.

    Args:
        command: The command path after ``sasvi``, or ``"error"``.

    Returns:
        The schema, with ``$schema`` and ``$id`` set.
    """
    schema = envelope_model(command).model_json_schema(by_alias=True)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": schema_name(command),
        **schema,
    }


def registered_commands() -> list[str]:
    """Return every command with a schema, ``"error"`` included.

    Returns:
        The command paths, in registry order.
    """
    return list(SCHEMA_VERSIONS)


__all__ = [
    "DATA_TYPES",
    "Record",
    "Records",
    "envelope_adapter",
    "envelope_model",
    "json_schema",
    "registered_commands",
]

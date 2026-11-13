# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi profile`: manage the named connection profiles in ``profiles.toml``.

A profile holds a tenant's base URL, its TLS setting, an OAuth client id and
the credential it expects. It never holds a secret. Select one per command with
``sasvi --profile NAME``, per shell with ``SASVI_PROFILE``, or for every command
with ``sasvi profile use NAME``.
"""

from __future__ import annotations

from typing import Any, cast

import typer

from sasvi.config import verify_ssl_from_env
from sasvi.errors import SVIConfigurationError
from sasvi.profiles import (
    AUTH_MODES,
    AuthMode,
    Profile,
    delete_profile,
    get_profile,
    load_profiles,
    set_default_profile,
    set_profile,
    validate_profile_name,
)

from .. import client as client_mod
from .. import token_store
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary
from ..output import Column, info, render_dict, render_records, success

app = typer.Typer(
    no_args_is_help=True,
    help="Manage named connection profiles (base URL, TLS, client id; never secrets).",
)

_COLUMNS = (
    Column("NAME", "name"),
    Column("DEFAULT", "default"),
    Column("BASE URL", "base_url"),
    Column("VERIFY SSL", "verify_ssl"),
    Column("CLIENT ID", "client_id"),
    Column("AUTH", "auth"),
)


@app.command("list")
def list_cmd(ctx: typer.Context) -> None:
    """List the defined profiles and mark the default."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_list_impl, lambda: cli_ctx)(cli_ctx)


@app.command("show")
def show_cmd(
    ctx: typer.Context,
    name: str | None = typer.Argument(None, help="Profile name. Defaults to the selected profile."),
) -> None:
    """Show one profile."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_show_impl, lambda: cli_ctx)(cli_ctx, name=name)


@app.command("set")
def set_cmd(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="Profile name: letters, digits, '_', '.' or '-'."),
    base_url: str | None = typer.Option(None, "--base-url", help="Tenant base URL."),
    verify_ssl: str | None = typer.Option(
        None,
        "--verify-ssl",
        help="true, false, or the path of a CA bundle file or certificate directory.",
    ),
    client_id: str | None = typer.Option(None, "--client-id", help="OAuth client id."),
    auth: str | None = typer.Option(
        None, "--auth", help=f"The credential the profile expects: {', '.join(AUTH_MODES)}."
    ),
    unset: list[str] | None = typer.Option(
        None,
        "--unset",
        help="Remove a field (base_url, verify_ssl, client_id, auth). Repeatable.",
    ),
) -> None:
    """Create a profile, or change the fields given on an existing one."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_set_impl, lambda: cli_ctx)(
        cli_ctx,
        name=name,
        fields={
            "base_url": base_url,
            "verify_ssl": verify_ssl,
            "client_id": client_id,
            "auth": auth,
        },
        unset=list(unset or ()),
    )


@app.command("use")
def use_cmd(
    ctx: typer.Context,
    name: str | None = typer.Argument(None, help="Profile to make the default."),
    clear: bool = typer.Option(False, "--clear", help="Clear the default profile."),
) -> None:
    """Make a profile the default for every command, or clear the default."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_use_impl, lambda: cli_ctx)(cli_ctx, name=name, clear=clear)


@app.command("delete")
def delete_cmd(
    ctx: typer.Context,
    name: str = typer.Argument(..., help="Profile to delete."),
) -> None:
    """Delete a profile and the login cached for it."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_delete_impl, lambda: cli_ctx)(cli_ctx, name=name)


# --- implementations ---------------------------------------------------------


def _record(profile: Profile, default: str | None) -> dict[str, Any]:
    return {
        "name": profile.name,
        "default": profile.name == default,
        "base_url": profile.base_url,
        "verify_ssl": profile.verify_ssl,
        "client_id": profile.client_id,
        "auth": profile.auth,
    }


def _list_impl(ctx: CLIContext) -> None:
    loaded = load_profiles()
    records = [_record(loaded.profiles[name], loaded.default) for name in sorted(loaded.profiles)]
    render_records(records, _COLUMNS, ctx, empty_message=f"(no profiles in {loaded.path})")


def _show_impl(ctx: CLIContext, *, name: str | None) -> None:
    target = name or client_mod.selected_profile(ctx)
    if target is None:
        raise CLIAbort(
            "No profile is selected.",
            exit_code=2,
            hint="Name one, pass --profile, set SASVI_PROFILE, or run `sasvi profile use NAME`.",
        )
    loaded = load_profiles()
    profile = get_profile(target, loaded.path)
    render_dict(_record(profile, loaded.default), ctx, title=f"profile {target}")


def _parse_verify_ssl(value: str) -> bool | str:
    # Parsed as SASVI_VERIFY_SSL is, so the profile cannot hold a value
    # from_env would refuse later.
    try:
        return verify_ssl_from_env("SASVI_VERIFY_SSL", True, environ={"SASVI_VERIFY_SSL": value})
    except SVIConfigurationError as exc:
        raise CLIAbort(
            f"--verify-ssl {value!r} is not true, false or an existing CA bundle path.",
            exit_code=2,
        ) from exc


def _set_impl(
    ctx: CLIContext, *, name: str, fields: dict[str, str | None], unset: list[str]
) -> None:
    validate_profile_name(name)
    unknown = sorted(set(unset) - set(fields))
    if unknown:
        raise CLIAbort(f"--unset takes {', '.join(fields)}; got {', '.join(unknown)}.", exit_code=2)
    clashing = sorted(key for key in unset if fields.get(key) is not None)
    if clashing:
        raise CLIAbort(f"{', '.join(clashing)} given and unset at once.", exit_code=2)
    if fields["auth"] is not None and fields["auth"] not in AUTH_MODES:
        raise CLIAbort(
            f"--auth must be one of {', '.join(AUTH_MODES)}; got {fields['auth']!r}.",
            exit_code=2,
        )
    loaded = load_profiles()
    current = loaded.profiles.get(name, Profile(name=name))
    values: dict[str, Any] = {
        "base_url": current.base_url,
        "verify_ssl": current.verify_ssl,
        "client_id": current.client_id,
        "auth": current.auth,
    }
    for key, value in fields.items():
        if value is not None:
            values[key] = _parse_verify_ssl(value) if key == "verify_ssl" else value
    for key in unset:
        values[key] = None
    profile = Profile(
        name=name,
        base_url=values["base_url"],
        verify_ssl=values["verify_ssl"],
        client_id=values["client_id"],
        auth=cast("AuthMode | None", values["auth"]),
    )
    path = set_profile(profile, path=loaded.path)
    stored = get_profile(name, path)
    success(f"Saved profile {name!r} to {path}.", ctx)
    if ctx.is_json:
        render_dict(
            {"status": "ok", "path": str(path), "profile": _record(stored, loaded.default)}, ctx
        )


def _use_impl(ctx: CLIContext, *, name: str | None, clear: bool) -> None:
    if (name is None) == (not clear):
        raise CLIAbort("Name a profile, or pass --clear.", exit_code=2)
    path = set_default_profile(None if clear else name)
    if clear:
        success(f"Cleared the default profile in {path}.", ctx)
    else:
        success(f"Profile {name!r} is now the default.", ctx)
    if ctx.is_json:
        render_dict({"status": "ok", "default": None if clear else name, "path": str(path)}, ctx)


def _delete_impl(ctx: CLIContext, *, name: str) -> None:
    validate_profile_name(name)
    loaded = load_profiles()
    removed = delete_profile(name, path=loaded.path)
    login_path = token_store.token_path_for(name)
    login_removed = token_store.delete(login_path)
    if removed:
        success(f"Deleted profile {name!r} from {loaded.path}.", ctx)
    else:
        info(f"No profile {name!r} in {loaded.path}.", ctx)
    if login_removed:
        info(f"Removed the cached login at {login_path}.", ctx)
    if ctx.is_json:
        render_dict(
            {
                "status": "ok",
                "removed": removed,
                "login_removed": login_removed,
                "path": str(loaded.path),
            },
            ctx,
        )

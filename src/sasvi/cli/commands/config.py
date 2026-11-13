# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi config` commands for exporting, inspecting, and importing tenant configuration ZIPs.

Two ZIP formats are supported:

- **full** (default): the SAS transport archive from ``svi-transport``, holding
  the complete solution configuration. Wraps
  :meth:`sasvi.admin.ConfigService.export_archive` / ``import_archive`` and
  :class:`sasvi.admin.TransportArchive`.
- **bundle**: the SDK-owned SAND/alerts bundle. Wraps
  :meth:`sasvi.admin.ConfigService.export_bundle` / ``import_bundle`` and
  :class:`sasvi.admin.service.ConfigurationBundle`.

``inspect`` and ``import`` detect the format from the ZIP contents.
"""

from __future__ import annotations

import zipfile
from enum import StrEnum
from pathlib import Path
from typing import Any

import typer

from sasvi.admin import (
    ConfigurationBundle,
    ConfigurationImportResult,
    TransportArchive,
    TransportImportResult,
)
from sasvi.errors import (
    AdminOperationError,
    ConfigurationImportError,
    MalformedResponseError,
    NetworkError,
)

from .. import client as client_mod
from .._fsutil import SymlinkRefused, write_private_bytes
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, check_timeout, install_error_boundary, usage_error
from ..output import confirm_or_abort, render_dict, success

_REFUSAL = "This import will mutate the tenant configuration."

app = typer.Typer(
    no_args_is_help=True,
    help="Export, inspect, and import tenant configuration ZIPs (full transport or SDK bundle).",
)

_FULL = "full"
_BUNDLE = "bundle"
_FORMATS = (_FULL, _BUNDLE)

# The largest ZIP `inspect` and `import` open; the same 256 MiB the SDK
# loaders default to (tests/cli/test_config.py pins the two together).
_INSPECT_MAX_SOURCE_BYTES = 256 * 1024 * 1024


# A free-text `--include bogus` was rejected by the SDK with exit 1 and
# an HTTP-trace hint although nothing was sent. A choice fails with exit 2.
class BundleComponent(StrEnum):
    """A component of the SDK configuration bundle."""

    SAND = "sand"
    ALERTS = "alerts"


@app.command("export")
def export_cmd(
    ctx: typer.Context,
    path: Path = typer.Argument(..., help="Output ZIP path."),
    format_: str = typer.Option(
        _FULL,
        "--format",
        help="'full' for the complete SAS transport archive, or 'bundle' for the SDK "
        "SAND/alerts bundle.",
    ),
    include: list[BundleComponent] | None = typer.Option(
        None,
        "--include",
        help="Bundle component to export; repeatable. Only valid with --format bundle.",
    ),
    timeout: float | None = typer.Option(
        None,
        "--timeout",
        help="Seconds to wait for the full export (default 300). Only valid with --format full.",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Overwrite ``path`` if it already exists.",
    ),
) -> None:
    """Export tenant configuration to a ZIP (full transport archive by default)."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_export_impl, lambda: cli_ctx)(
        cli_ctx,
        path=path,
        format_=format_,
        include=[component.value for component in include or []],
        timeout=timeout,
        overwrite=overwrite,
    )


@app.command("inspect")
def inspect_cmd(
    ctx: typer.Context,
    path: Path = typer.Argument(..., help="Configuration ZIP path to inspect."),
) -> None:
    """Summarize a transport archive or SDK bundle ZIP.

    Makes no network calls; the command parses the ZIP locally.
    """
    cli_ctx = cli_context(ctx)
    install_error_boundary(_inspect_impl, lambda: cli_ctx)(cli_ctx, path=path)


@app.command("import")
def import_cmd(
    ctx: typer.Context,
    path: Path = typer.Argument(..., help="Configuration ZIP path to import."),
    validate_only: bool = typer.Option(
        False,
        "--validate-only",
        help="Bundles only: validate the SAND configuration without persisting it "
        "(alerts are skipped).",
    ),
    wait_for_refresh: bool = typer.Option(
        False,
        "--wait-for-refresh",
        help="Bundles only: wait for the SAND index to refresh before returning.",
    ),
    no_wait: bool = typer.Option(
        False,
        "--no-wait",
        help="Full archives only: if the server queues the import as a job, print the job "
        "URL and return instead of waiting for it.",
    ),
    timeout: float | None = typer.Option(
        None,
        "--timeout",
        help="Seconds for the upload and any job wait (default 600). For a bundle, the "
        "timeout of each component's import request.",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip the confirmation prompt (required for non-interactive runs).",
    ),
) -> None:
    """Import a transport archive or SDK bundle ZIP into the configured Viya tenant.

    Anything other than a bundle ``--validate-only`` run mutates the tenant, so
    the command prompts for confirmation unless ``--yes`` is passed.
    """
    cli_ctx = cli_context(ctx)
    install_error_boundary(_import_impl, lambda: cli_ctx)(
        cli_ctx,
        path=path,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
        no_wait=no_wait,
        timeout=timeout,
        yes=yes,
    )


# --- implementations ---------------------------------------------------------


def _write_export(path: Path, content: bytes, *, overwrite: bool) -> None:
    """Write export bytes owner-only, refusing symlinks (see ``write_private_bytes``)."""
    try:
        write_private_bytes(path, content, overwrite=overwrite)
    except FileExistsError as exc:
        raise usage_error(
            f"{path} already exists.", hint="Pass --overwrite to replace it."
        ) from exc
    except SymlinkRefused as exc:
        # The writer's refusal carried no errno, so the `errno.ELOOP`
        # branch here was unreachable and the refusal exited 70.
        raise usage_error(
            f"Refusing to write through a symbolic link: {path}",
            hint="Pass a regular file path.",
        ) from exc


def _require_file(path: Path) -> None:
    if not path.is_file():
        raise usage_error(
            f"Configuration file does not exist: {path}",
            hint="Pass the path to a transport archive or configuration bundle ZIP file.",
        )


def _load_archive(path: Path) -> TransportArchive | ConfigurationBundle:
    """Detect the ZIP format from its contents and load it."""
    # The sniff opened the ZIP before any size check, so a file whose
    # end-of-central-directory record declares a multi-hundred-MiB central
    # directory was read into memory just to be refused as "Not a ZIP file".
    # The loaders stat first; the sniff now does too.
    size = path.stat().st_size
    if size > _INSPECT_MAX_SOURCE_BYTES:
        raise usage_error(
            f"{path} is {size} bytes, above the {_INSPECT_MAX_SOURCE_BYTES}-byte limit.",
            hint="Load it with the SDK (client.admin.config.load_archive) if it is a real export.",
        )
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile as exc:
        raise usage_error(f"Not a ZIP file: {path}") from exc
    try:
        if "manifest.properties" in names:
            return TransportArchive.from_zip(path)
        if "manifest.json" in names:
            return ConfigurationBundle.from_zip(path)
    except AdminOperationError as exc:
        # A corrupt or hostile archive is a usage error (exit 2), not an
        # internal one.
        raise usage_error(f"Cannot read {path}: {exc}") from exc
    raise usage_error(
        f"Unrecognized configuration ZIP: {path}",
        hint="Expected a SAS transport archive (manifest.properties) or an SDK "
        "configuration bundle (manifest.json).",
    )


def _export_impl(
    ctx: CLIContext,
    *,
    path: Path,
    format_: str,
    include: list[str],
    timeout: float | None,
    overwrite: bool,
) -> None:
    fmt = format_.strip().lower()
    if fmt not in _FORMATS:
        raise usage_error(f"Unknown --format {format_!r}; expected 'full' or 'bundle'.")
    if fmt == _FULL and include:
        raise usage_error("--include only applies to --format bundle.")
    if fmt == _BUNDLE and timeout is not None:
        raise usage_error("--timeout only applies to --format full.")
    check_timeout(timeout)
    if path.is_symlink():
        raise usage_error(
            f"Refusing to write through a symbolic link: {path}", hint="Pass a regular file path."
        )
    if path.exists() and not overwrite:
        raise usage_error(f"{path} already exists.", hint="Pass --overwrite to replace it.")

    if fmt == _FULL:
        _export_full(ctx, path=path, timeout=timeout, overwrite=overwrite)
    else:
        _export_bundle(ctx, path=path, include=include, overwrite=overwrite)


def _export_full(ctx: CLIContext, *, path: Path, timeout: float | None, overwrite: bool) -> None:
    # The archive was buffered by the SDK, copied by `raw_bytes()` and
    # written by the CLI, holding it twice. `to_path` streams it to disk in
    # chunks through the same private writer; the summary is read back from
    # the file.
    options: dict[str, Any] = {"to_path": path, "overwrite": overwrite}
    if timeout is not None:
        options["timeout"] = timeout
    try:
        with client_mod.build_client(ctx=ctx) as client:
            client.admin.config.export_archive(**options)
    except FileExistsError as exc:
        raise usage_error(
            f"{path} already exists.", hint="Pass --overwrite to replace it."
        ) from exc
    except SymlinkRefused as exc:
        raise usage_error(
            f"Refusing to write through a symbolic link: {path}",
            hint="Pass a regular file path.",
        ) from exc
    archive = TransportArchive.from_zip(path)
    success(
        f"Exported full configuration ({archive.entry_count} entries, "
        f"VI {archive.system_version or 'unknown'}) → {path} ({archive.byte_size} bytes).",
        ctx,
    )
    if ctx.is_json:
        render_dict({"status": "ok", "path": str(path), **archive.to_dict()}, ctx)


def _export_bundle(ctx: CLIContext, *, path: Path, include: list[str], overwrite: bool) -> None:
    with client_mod.build_client(ctx=ctx) as client:
        if include:
            bundle = client.admin.config.export_bundle(include=include)
        else:
            bundle = client.admin.config.export_bundle()
    content = bundle.to_zip_bytes()
    components = list(bundle.components)
    _write_export(path, content, overwrite=overwrite)
    size = len(content)
    success(
        f"Exported {len(components)} component(s) "
        f"({', '.join(components)}) → {path} ({size} bytes).",
        ctx,
    )
    if ctx.is_json:
        render_dict(
            {
                "status": "ok",
                "path": str(path),
                "format": "bundle",
                "components": components,
                "size_bytes": size,
            },
            ctx,
        )


def _inspect_impl(ctx: CLIContext, *, path: Path) -> None:
    _require_file(path)
    loaded = _load_archive(path)
    if isinstance(loaded, TransportArchive):
        payload = {
            "path": str(path),
            **loaded.to_dict(),
            "folders": loaded.summary(),
        }
        render_dict(payload, ctx, title=f"transport archive: {path.name}")
        return
    render_dict(
        {
            "path": str(path),
            "format": "bundle",
            "components": list(loaded.components),
            "manifest": loaded.manifest,
        },
        ctx,
        title=f"bundle: {path.name}",
    )


def _import_impl(
    ctx: CLIContext,
    *,
    path: Path,
    validate_only: bool,
    wait_for_refresh: bool,
    no_wait: bool,
    timeout: float | None,
    yes: bool,
) -> None:
    check_timeout(timeout)
    _require_file(path)
    loaded = _load_archive(path)
    if isinstance(loaded, TransportArchive):
        _import_full(
            ctx,
            path=path,
            archive=loaded,
            validate_only=validate_only,
            wait_for_refresh=wait_for_refresh,
            no_wait=no_wait,
            timeout=timeout,
            yes=yes,
        )
    else:
        _import_bundle(
            ctx,
            path=path,
            bundle=loaded,
            validate_only=validate_only,
            wait_for_refresh=wait_for_refresh,
            no_wait=no_wait,
            timeout=timeout,
            yes=yes,
        )


def _import_full(
    ctx: CLIContext,
    *,
    path: Path,
    archive: TransportArchive,
    validate_only: bool,
    wait_for_refresh: bool,
    no_wait: bool,
    timeout: float | None,
    yes: bool,
) -> None:
    if validate_only:
        raise usage_error(
            "Transport archives have no validation-only import.",
            hint="Use --format bundle exports for a SAND dry run, or import into a "
            "non-production tenant first.",
        )
    if wait_for_refresh:
        raise usage_error("--wait-for-refresh only applies to configuration bundles.")
    confirm_or_abort(
        ctx,
        summary=(
            f"Import the full configuration archive ({archive.entry_count} entries, "
            f"VI {archive.system_version or 'unknown'}) into the configured Viya tenant? "
            "Matching objects are replaced and new ones added; there is no dry run. "
            "Export the target first (`sasvi config export`) if you may need to roll back."
        ),
        yes=yes,
        refusal=_REFUSAL,
    )
    try:
        with client_mod.build_client(ctx=ctx) as client:
            config = client.admin.config
            if timeout is None:
                result = config.import_archive(archive, wait=not no_wait)
            else:
                result = config.import_archive(archive, wait=not no_wait, timeout=timeout)
    except ConfigurationImportError as exc:
        raise _import_failure(ctx, path, exc) from exc
    render_dict(result.to_dict(), ctx, title=f"import: {path.name}")
    if result.pending:
        if not (ctx.is_json or ctx.is_quiet):
            success(f"Import queued as a server job: {result.job_url}", ctx)
        return
    if not (ctx.is_json or ctx.is_quiet):
        success(f"Imported {archive.entry_count} configuration entries.", ctx)


def _import_bundle(
    ctx: CLIContext,
    *,
    path: Path,
    bundle: ConfigurationBundle,
    validate_only: bool,
    wait_for_refresh: bool,
    no_wait: bool,
    timeout: float | None,
    yes: bool,
) -> None:
    if no_wait:
        raise usage_error("--no-wait only applies to full transport archives.")
    if not validate_only:
        component_list = ", ".join(bundle.components) or "(none)"
        confirm_or_abort(
            ctx,
            summary=f"Import {component_list} into the configured Viya tenant?",
            yes=yes,
            refusal=_REFUSAL,
        )

    try:
        with client_mod.build_client(ctx=ctx) as client:
            # A bundle import outlives the client-wide default timeout.
            options: dict[str, Any] = {} if timeout is None else {"timeout": timeout}
            result = client.admin.config.import_bundle(
                bundle,
                validate_only=validate_only,
                wait_for_refresh=wait_for_refresh,
                **options,
            )
    except ConfigurationImportError as exc:
        raise _import_failure(ctx, path, exc) from exc
    except (NetworkError, MalformedResponseError) as exc:
        # These now arrive as themselves, so the error boundary reports
        # them with the right exit code. Print what was imported before the
        # failure first, or the user cannot tell which components went through.
        if isinstance(exc.result, ConfigurationImportResult):
            render_dict(exc.result.to_dict(), ctx, title=f"import: {path.name}")
        raise
    render_dict(result.to_dict(), ctx, title=f"import: {path.name}")
    failed = [
        item for item in result.components if not (item.success or item.skipped or item.pending)
    ]
    if result.pending and not failed:
        # A queued component is not a failure, and it is not "Imported"
        # either. Saying so keeps a script from reading exit 0 as "applied".
        if not (ctx.is_json or ctx.is_quiet):
            queued = ", ".join(item.component for item in result.components if item.pending)
            success(
                f"Import queued on the server for: {queued}. It has not been confirmed as "
                "applied; check the tenant before relying on it.",
                ctx,
            )
        return
    if not result.success:
        raise CLIAbort(
            "One or more components failed to import.",
            exit_code=1,
            hint="Re-run with `--verbose` for the underlying error details.",
        )
    if not (ctx.is_json or ctx.is_quiet):
        verb = "Validated" if validate_only else "Imported"
        success(f"{verb} {len(result.components)} component(s).", ctx)


def _import_failure(ctx: CLIContext, path: Path, exc: ConfigurationImportError) -> CLIAbort:
    """Print the partial result and every detail, then abort with exit 1.

    The generic error boundary would print only the summary line and exit 4,
    hiding which providers or components failed.
    """
    partial = exc.result
    if isinstance(partial, TransportImportResult | ConfigurationImportResult):
        render_dict(partial.to_dict(), ctx, title=f"import: {path.name}")
    hint = "\n".join(f"- {detail}" for detail in exc.details) or None
    return CLIAbort(str(exc), exit_code=1, hint=hint)

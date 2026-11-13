# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Root Typer application and global behavior.

A guarded import keeps ``import sasvi.cli`` safe even when the optional ``[cli]``
extras are not installed. A bare invocation of the ``sasvi`` entry point then
prints an install hint instead of an opaque traceback.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NoReturn, cast

try:
    import typer
except ImportError:  # pragma: no cover - exercised only when extras missing
    typer = None  # type: ignore[assignment]


_INSTALL_HINT = (
    "The 'sasvi' CLI requires the [cli] extras. Install with:\n"
    "  pip install 'sasvi[cli]'\n"
    "or, for editable installs:\n"
    "  pip install -e '.[cli]'"
)


def _missing_deps_app() -> Any:
    def _app(*_args: Any, **_kwargs: Any) -> int:
        print(_INSTALL_HINT, file=sys.stderr)
        raise SystemExit(2)

    return _app


if typer is None:
    app = _missing_deps_app()
else:
    import importlib

    import click
    from typer.core import TyperCommand, TyperGroup

    from . import _click_compat
    from . import errors as cli_errors

    # mypy accepts a tuple variable in `except`, not a starred one.
    _ABORT_OR_INTERRUPT: tuple[type[BaseException], ...] = (
        *_click_compat.ABORT,
        KeyboardInterrupt,
    )
    from .context import CLIContext, OutputMode, cli_context

    # This module imported all eleven command modules, and they import the
    # SDK, so `sasvi --help`, `sasvi version` and every shell completion paid for the
    # whole client before printing a line. The root group now knows each command
    # by name, target and help text, and imports a command module when that
    # command is resolved. The order is the order `sasvi --help` lists them in.
    # `tests/cli/test_lazy_commands.py` fails when a help text here drifts from
    # the one its command declares.
    _LAZY_COMMANDS: dict[str, tuple[str, str]] = {
        "search": (
            "sasvi.cli.commands.search:search_cmd",
            "Run a full-text search restricted to one entity type.",
        ),
        "version": ("sasvi.cli.commands.version:version_cmd", "Show the installed SDK version."),
        "doctor": ("sasvi.cli.app:_doctor_cmd", "Run environment diagnostics."),
        "whoami": (
            "sasvi.cli.app:_whoami_cmd",
            "Show the current user / token identity against the configured tenant.",
        ),
        "auth": ("sasvi.cli.commands.auth:app", "Authenticate against a Viya tenant."),
        "profile": (
            "sasvi.cli.commands.profile:app",
            "Manage named connection profiles (base URL, TLS, client id; never secrets).",
        ),
        "config": (
            "sasvi.cli.commands.config:app",
            "Export, inspect, and import tenant configuration ZIPs (full transport or SDK bundle).",
        ),
        "index": (
            "sasvi.cli.commands.index:app",
            "Start search indexing jobs and manage SAND indices.",
        ),
        "refs": ("sasvi.cli.commands.refs:app", "Inspect and validate reference lists."),
        "shape": ("sasvi.cli.commands.shape:app", "List and upload stored GeoJSON shapes."),
        "entity": ("sasvi.cli.commands.entity:app", "Discover entity-type metadata."),
        "relationship": (
            "sasvi.cli.commands.entity:relationship_app",
            "Discover relationship-type metadata.",
        ),
        "doc": ("sasvi.cli.commands.doc:app", "Read documents and release stale locks."),
        "workflow": (
            "sasvi.cli.commands.workflow:app",
            "Inspect and control workflow definitions, processes, and tasks.",
        ),
        "alert": (
            "sasvi.cli.commands.alert:app",
            "Inspect alerts, their history, versions, scorecards, and alerting events.",
        ),
        "raw": ("sasvi.cli.commands.raw:app", "Make raw authenticated HTTP calls."),
    }

    # Typer up to 0.26 runs on the `click` package; 0.27 and later bundle their
    # own copy, whose Command, Context and HelpFormatter are different classes.
    # The extra allows both ranges, so the group below annotates them as Any:
    # either set of classes then type-checks, and nothing changes at runtime.
    _Command = Any
    _Context = Any

    def _load_lazy_command(name: str) -> _Command:
        """Import the target of one lazy command and build its Click command.

        Args:
            name: A key of ``_LAZY_COMMANDS``.

        Returns:
            The command, built the way ``add_typer`` or ``command`` builds it.
        """
        target, _help_text = _LAZY_COMMANDS[name]
        module_name, _, attribute = target.partition(":")
        loaded = getattr(importlib.import_module(module_name), attribute)
        holder = typer.Typer(rich_markup_mode="rich")
        if isinstance(loaded, typer.Typer):
            # The module's own `Typer(help=...)` is the help; passing the
            # table's text here hid any drift between the two from the test.
            holder.add_typer(loaded, name=name)
        else:
            holder.command(name)(loaded)
        return typer.main.get_group(holder).commands[name]

    class LazyGroup(TyperGroup):
        """Root group that imports a command module when its command is resolved.

        Help and top-level completion only list the commands, so they get a
        stub carrying the name and help text and import nothing.
        """

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            """Build the group with no lazy command loaded."""
            self._eager: dict[str, _Command] = {}
            self._loaded: dict[str, _Command] = {}
            self._listing = False
            super().__init__(*args, **kwargs)

        @property  # type: ignore[override]
        def commands(self) -> dict[str, _Command]:
            """Every command, loaded. Code that walks the tree reads this."""
            return {name: self._resolve(name) for name in self._names()}

        @commands.setter
        def commands(self, value: dict[str, _Command]) -> None:
            self._eager = dict(value)

        def add_command(self, cmd: _Command, name: str | None = None) -> None:
            """Register an eager command without loading the lazy ones.

            Args:
                cmd: The command.
                name: Name to register it under. Defaults to ``cmd.name``.

            Raises:
                TypeError: When the command has no name.
            """
            key = name or cmd.name
            if key is None:
                raise TypeError("Command has no name.")
            self._eager[key] = cmd

        def _names(self) -> list[str]:
            return [*_LAZY_COMMANDS, *(name for name in self._eager if name not in _LAZY_COMMANDS)]

        def _resolve(self, name: str) -> _Command:
            if name not in _LAZY_COMMANDS:
                return self._eager[name]
            command = self._loaded.get(name)
            if command is None:
                command = self._loaded[name] = _load_lazy_command(name)
            return command

        def list_commands(self, ctx: _Context) -> list[str]:
            """List command names without importing a command module.

            Args:
                ctx: The Click context.

            Returns:
                The names, in the order help shows them.
            """
            return self._names()

        def get_command(self, ctx: _Context, cmd_name: str) -> _Command | None:
            """Return one command, or a stub of it while help or completion lists.

            Args:
                ctx: The Click context.
                cmd_name: The command name.

            Returns:
                The command, or ``None`` when there is no such name.
            """
            if cmd_name not in _LAZY_COMMANDS and cmd_name not in self._eager:
                return None
            if self._listing and cmd_name in _LAZY_COMMANDS and cmd_name not in self._loaded:
                return TyperCommand(name=cmd_name, help=_LAZY_COMMANDS[cmd_name][1])
            return self._resolve(cmd_name)

        def format_help(self, ctx: _Context, formatter: Any) -> None:
            """Render help from the stubs.

            Args:
                ctx: The Click context.
                formatter: The Click help formatter.
            """
            self._listing = True
            try:
                super().format_help(ctx, formatter)
            finally:
                self._listing = False

        def shell_complete(self, ctx: _Context, incomplete: str) -> list[Any]:
            """Complete top-level command names from the stubs.

            Args:
                ctx: The Click context.
                incomplete: The word being completed.

            Returns:
                The completion items.
            """
            self._listing = True
            try:
                return super().shell_complete(ctx, incomplete)
            finally:
                self._listing = False

    app = typer.Typer(
        name="sasvi",
        cls=LazyGroup,
        no_args_is_help=True,
        add_completion=True,
        rich_markup_mode="rich",
        help=(
            "[bold]sasvi[/bold]: the operational CLI for SAS Visual Investigator.\n\n"
            "Use [cyan]sasvi doctor[/cyan] to verify your environment, "
            "[cyan]sasvi auth login[/cyan] to authenticate interactively, "
            "and [cyan]sasvi --help[/cyan] to discover commands."
        ),
    )

    def _version_callback(value: bool) -> None:
        if value:
            from sasvi import __version__

            typer.echo(f"sasvi {__version__}")
            raise typer.Exit()

    @app.callback()
    def _root(
        ctx: typer.Context,
        version: bool = typer.Option(
            False,
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show the installed SDK version and exit.",
        ),
        json_output: bool = typer.Option(
            False,
            "--json",
            help="Emit machine-readable JSON instead of human-friendly tables.",
        ),
        quiet: bool = typer.Option(
            False,
            "--quiet",
            "-q",
            help="Suppress status lines; print only results and errors.",
        ),
        verbose: bool = typer.Option(
            False,
            "--verbose",
            "-v",
            help="Print the SDK's HTTP request/response trace on stderr (credentials redacted).",
        ),
        debug: bool = typer.Option(
            False,
            "--debug",
            help="Show Python tracebacks for any error.",
        ),
        env_file: Path | None = typer.Option(
            None,
            "--env-file",
            help="Load environment variables from this .env file (default: ./.env).",
            # A mistyped path was ignored without a word, and the command
            # ran against whatever the shell, ./.env or the login cache named.
            exists=True,
            readable=True,
            dir_okay=False,
        ),
        profile: str | None = typer.Option(
            None,
            "--profile",
            help=(
                "Named profile from profiles.toml (default: SASVI_PROFILE, else the one "
                "`sasvi profile use` selected). See `sasvi profile --help`."
            ),
        ),
    ) -> None:
        """Configure shared CLI state and stash it on ``ctx.obj``."""
        if json_output and quiet:
            raise typer.BadParameter("--json and --quiet cannot be combined.")
        if profile is not None:
            from sasvi.errors import SVIConfigurationError
            from sasvi.profiles import validate_profile_name

            try:
                validate_profile_name(profile)
            except SVIConfigurationError as exc:
                raise typer.BadParameter(str(exc), param_hint="--profile") from exc
        mode = OutputMode.HUMAN
        if json_output:
            mode = OutputMode.JSON
        elif quiet:
            mode = OutputMode.QUIET
        if verbose:
            from .client import install_verbose_logging

            install_verbose_logging()
        ctx.obj = CLIContext(
            output_mode=mode,
            verbose=verbose,
            debug=debug,
            env_file=env_file,
            profile=profile,
        )


# Top-level diagnostic commands read `sasvi doctor` / `sasvi whoami` rather than
# `sasvi diag ...`. They are lazy commands of the root group, so the doctor module
# and the SDK it imports load when one of them runs.
def _doctor_cmd(ctx: typer.Context) -> None:
    """Run environment diagnostics."""
    from .commands import doctor as doctor_cmd

    cli_ctx = cli_context(ctx)
    cli_errors.install_error_boundary(doctor_cmd.run_doctor, lambda: cli_ctx)(cli_ctx)


def _whoami_cmd(ctx: typer.Context) -> None:
    """Show the current user / token identity against the configured tenant."""
    from .commands import doctor as doctor_cmd

    cli_ctx = cli_context(ctx)
    cli_errors.install_error_boundary(doctor_cmd.run_whoami, lambda: cli_ctx)(cli_ctx)


_HOISTED_FLAGS = frozenset({"--json", "--quiet", "--verbose", "--debug"})


def hoist_global_flags(argv: Sequence[str]) -> list[str]:
    """Move the global output flags in front of the subcommand.

    Click only accepts a group's options before the subcommand name, so
    ``sasvi refs list --json`` was a usage error. The four long flags are moved
    to the front. Short forms stay put, and so does everything after a bare
    ``--``. A guard test asserts that no command below the root declares one
    of these names, so hoisting cannot take an option away from a command.

    Args:
        argv: Arguments without the program name.

    Returns:
        The reordered arguments.
    """
    args = list(argv)
    end = args.index("--") if "--" in args else len(args)
    hoisted = [arg for arg in args[:end] if arg in _HOISTED_FLAGS]
    rest = [arg for arg in args[:end] if arg not in _HOISTED_FLAGS]
    return [*hoisted, *rest, *args[end:]]


def main(argv: Sequence[str] | None = None) -> NoReturn:
    """Run the ``sasvi`` command line and exit with its status.

    This is the console-script entry point. It runs the Typer app with
    ``standalone_mode=False`` so that the exit status is decided here.

    Args:
        argv: Arguments without the program name. Defaults to ``sys.argv[1:]``.

    Raises:
        SystemExit: Always. 0 on success, 130 when the user declines a prompt
            or interrupts, 141 when stdout is a closed pipe, and otherwise the
            code of the usage error or of the command's error boundary.
    """
    if typer is None:  # pragma: no cover - exercised only when extras missing
        app()

    # `sasvi refs list --json` failed with "No such option", because the
    # global flags were only accepted before the subcommand.
    args = hoist_global_flags(sys.argv[1:] if argv is None else argv)
    try:
        result = app(args=args, prog_name="sasvi", standalone_mode=False)
        sys.stdout.flush()
    # Answering "n" to a destructive prompt, Ctrl-C, or end of input at
    # a prompt is the user's decision. It exited 70 "unexpected internal error".
    # Typer 0.27 raises its vendored click's exceptions, which the
    # `click` package's classes do not match, so a usage error and a declined
    # prompt ended in a traceback. `_click_compat` names both copies.
    except _ABORT_OR_INTERRUPT:
        print("Aborted.", file=sys.stderr)
        raise SystemExit(cli_errors.EXIT_ABORTED) from None
    except _click_compat.CLICK_ERROR as exc:
        _show_click_error(exc)
        raise SystemExit(cast("click.ClickException", exc).exit_code) from None
    # `sasvi --json ... | head -1` closes the pipe while the CLI still
    # writes. That is how a pipeline ends, and it exited 70 with a traceback.
    # SIGPIPE stays ignored (the interpreter default): with SIG_DFL a tenant
    # that resets the connection mid-write would kill the CLI with no message.
    except BrokenPipeError:
        cli_errors.silence_stdout()
        raise SystemExit(cli_errors.EXIT_BROKEN_PIPE) from None
    except SystemExit:
        # Click answers EPIPE itself, in either mode: it wraps stdout in
        # PacifyFlushWrapper and exits 1. The wrapper is the only trace left.
        # Matched by name: Click 8.3 renamed the class and deprecates the old one.
        if type(sys.stdout).__name__.lstrip("_") == "PacifyFlushWrapper":
            raise SystemExit(cli_errors.EXIT_BROKEN_PIPE) from None
        raise
    raise SystemExit(result if isinstance(result, int) else 0)


def _show_click_error(exc: Any) -> None:
    """Render a usage error the way Typer's standalone mode renders it."""
    try:
        from typer import rich_utils
    except ImportError:  # pragma: no cover - rich ships with the [cli] extras
        exc.show()
        return
    rich_utils.rich_format_error(exc)

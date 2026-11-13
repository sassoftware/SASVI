# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``sasvi`` entry point: aborts, exits and closed pipes.

Answering "n" to a destructive prompt and piping output into ``head`` both
exited 70 "unexpected internal error". ``main()`` now maps a user abort to 130
and a closed pipe to 141, and the error boundary lets click's control-flow
exceptions through.
"""

from __future__ import annotations

import importlib
import io
import json
import signal
import subprocess
import sys
from typing import Any

import click
import pytest
import typer

from sasvi.cli import _click_compat
from sasvi.cli.context import CLIContext
from sasvi.cli.errors import install_error_boundary

# `sasvi.cli` re-exports the Typer object as `app`, which shadows the submodule.
app_mod = importlib.import_module("sasvi.cli.app")


class _FakeTTY(io.StringIO):
    def isatty(self) -> bool:
        return True


def _run_main(argv: list[str]) -> int:
    with pytest.raises(SystemExit) as excinfo:
        app_mod.main(argv)
    code = excinfo.value.code
    return 0 if code is None else int(code)


@pytest.mark.parametrize(
    "control_flow",
    [click.Abort(), typer.Abort(), click.exceptions.Exit(3), typer.Exit(3)],
    ids=["click-abort", "typer-abort", "click-exit", "typer-exit"],
)
def test_error_boundary_passes_click_control_flow_through(control_flow: Exception) -> None:
    def _command() -> None:
        raise control_flow

    with pytest.raises(type(control_flow)) as excinfo:
        install_error_boundary(_command, CLIContext)()

    assert excinfo.value is control_flow


# Typer 0.27 raises its vendored click's exceptions. On the locked typer
# every tuple holds one class and these tests repeat the ones above; on typer
# 0.27 they also cover the vendored classes, which nothing caught.
@pytest.mark.parametrize(
    "control_flow",
    [cls() for cls in _click_compat.ABORT] + [cls(3) for cls in _click_compat.EXIT],
    ids=lambda exc: f"{type(exc).__module__}.{type(exc).__name__}",
)
def test_error_boundary_passes_every_compat_control_flow_class_through(
    control_flow: BaseException,
) -> None:
    def _command() -> None:
        raise control_flow

    with pytest.raises(type(control_flow)) as excinfo:
        install_error_boundary(_command, CLIContext)()

    assert excinfo.value is control_flow


@pytest.mark.parametrize(
    "error_class",
    list(_click_compat.CLICK_ERROR),
    ids=lambda cls: f"{cls.__module__}.{cls.__name__}",
)
def test_main_renders_every_compat_usage_error_class_and_exits_its_code(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], error_class: type
) -> None:
    def _raise(*_args: Any, **_kwargs: Any) -> None:
        raise error_class("the usage message")

    monkeypatch.setattr(app_mod, "app", _raise)

    assert _run_main(["version"]) == 1
    err = capsys.readouterr().err
    assert "the usage message" in err
    assert "Traceback" not in err


@pytest.mark.parametrize(
    "abort_class", list(_click_compat.ABORT), ids=lambda cls: f"{cls.__module__}.{cls.__name__}"
)
def test_main_maps_every_compat_abort_class_to_130(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], abort_class: type
) -> None:
    def _raise(*_args: Any, **_kwargs: Any) -> None:
        raise abort_class()

    monkeypatch.setattr(app_mod, "app", _raise)

    assert _run_main(["version"]) == 130
    assert "Aborted." in capsys.readouterr().err


def test_error_boundary_maps_a_broken_pipe_to_141(capsys: pytest.CaptureFixture[str]) -> None:
    def _command() -> None:
        raise BrokenPipeError(32, "Broken pipe")

    with pytest.raises(SystemExit) as excinfo:
        install_error_boundary(_command, CLIContext)()

    assert excinfo.value.code == 141
    assert capsys.readouterr().err == ""


def test_declining_a_destructive_prompt_exits_130(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_transport: Any
) -> None:
    monkeypatch.setattr(sys, "stdin", _FakeTTY("n\n"))

    code = _run_main(["index", "start", "--full"])

    captured = capsys.readouterr()
    assert code == 130
    assert "Aborted." in captured.err
    assert "internal error" not in captured.err
    assert "Traceback" not in captured.err
    # Declining sent nothing to the tenant.
    assert cli_transport.calls == []


def test_end_of_input_at_a_prompt_exits_130(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cli_transport: Any
) -> None:
    monkeypatch.setattr(sys, "stdin", _FakeTTY(""))

    assert _run_main(["index", "start", "--full"]) == 130
    assert "Aborted." in capsys.readouterr().err


def test_main_exits_zero_on_success(capsys: pytest.CaptureFixture[str]) -> None:
    assert _run_main(["--json", "version"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["version"]


def test_main_shows_a_usage_error_and_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert _run_main(["no-such-command"]) == 2
    assert "No such command" in capsys.readouterr().err


def test_main_keeps_the_exit_code_of_typer_exit(capsys: pytest.CaptureFixture[str]) -> None:
    assert _run_main(["--version"]) == 0
    assert capsys.readouterr().out.startswith("sasvi ")


def test_main_keeps_the_exit_code_of_the_error_boundary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # No base URL and no credentials: the boundary exits 2, main() passes it on.
    assert _run_main(["--json", "refs", "list"]) == 2
    assert json.loads(capsys.readouterr().err)["error"]["message"]


def test_main_maps_a_broken_pipe_to_141(monkeypatch: pytest.MonkeyPatch) -> None:
    class _ClosedPipe(io.StringIO):
        def write(self, _text: str) -> int:
            raise BrokenPipeError(32, "Broken pipe")

    monkeypatch.setattr(sys, "stdout", _ClosedPipe())

    assert _run_main(["--json", "version"]) == 141


def test_main_maps_a_broken_pipe_outside_a_command_to_141(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _ClosedPipe(io.StringIO):
        def write(self, _text: str) -> int:
            raise BrokenPipeError(32, "Broken pipe")

    monkeypatch.setattr(sys, "stdout", _ClosedPipe())

    # `--version` prints from an eager option callback, outside any boundary.
    assert _run_main(["--version"]) == 141


def test_main_leaves_sigpipe_ignored() -> None:
    if not hasattr(signal, "SIGPIPE"):
        pytest.skip("platform has no SIGPIPE")
    before = signal.getsignal(signal.SIGPIPE)

    _run_main(["--json", "version"])

    # SIG_DFL would let a connection reset during a request kill the CLI silently.
    assert signal.getsignal(signal.SIGPIPE) is before


@pytest.mark.parametrize("module", ["sasvi", "sasvi.cli"])
def test_closed_stdout_pipe_is_not_an_internal_error(module: str) -> None:
    process = subprocess.Popen(  # noqa: S603 - fixed argv, our own interpreter
        [sys.executable, "-m", module, "--json", "version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    # Close the read end before the CLI has finished importing, as `| head -0`
    # does. The write then hits a closed pipe.
    process.stdout.close()
    assert process.stderr is not None
    stderr = process.stderr.read().decode()
    process.stderr.close()
    returncode = process.wait(timeout=60)

    assert returncode == 141, stderr
    assert "internal error" not in stderr
    assert "Traceback" not in stderr
    assert "Exception ignored" not in stderr


@pytest.mark.parametrize("module", ["sasvi", "sasvi.cli"])
def test_python_dash_m_runs_the_cli(module: str) -> None:
    completed = subprocess.run(  # noqa: S603 - fixed argv, our own interpreter
        [sys.executable, "-m", module, "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.startswith("sasvi ")


def test_console_script_points_at_main() -> None:
    from importlib.metadata import entry_points

    (script,) = [ep for ep in entry_points(group="console_scripts") if ep.name == "sasvi"]
    assert script.value == "sasvi.cli.app:main"
